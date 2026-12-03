"""Docker host operations. Player computers never import or need server state."""
from __future__ import annotations
import ipaddress
import json
import os
from pathlib import Path
import re
import secrets
import shutil
import socket
import struct
import subprocess
import time
import urllib.request
import editor
from common import (ROOT, LOCK, atomic_private, config_path, docker_ready, lan_address,
                    private_dir, read_config, run, sha256, state_home, write_config)

COUNTS_SQL = '''SELECT json_build_object('accounts',(SELECT count(*) FROM data."Account"),'characters',(SELECT count(*) FROM data."Character"),'items',(SELECT count(*) FROM data."Item"),'attributes',(SELECT count(*) FROM data."StatAttribute"));'''
TEST_NAMES = [f'test{i}' for i in range(10)] + ['test300','test400','testgm','testgm2','testunlock','quest1','quest2','quest3','ancient','socket']


def marker():
    return state_home() / 'server/initialized'


def compose(*arguments, lan=None, capture=False, data=None, check=True):
    visual = os.environ.get('MU_VISUAL_EDITOR','1') != '0'
    if visual and arguments and arguments[0] == 'up': editor.prepare()
    config = read_config()
    args = ['docker','compose','--project-name',config['COMPOSE_PROJECT_NAME'],
            '--env-file',str(config_path()),'-f',str(ROOT/'server/compose.yaml')]
    if visual: args += ['-f',str(ROOT/'server/compose.visual.yaml')]
    use_lan = lan if lan is not None else marker().exists()
    if use_lan:
        mode = config.get('NETWORK_MODE', 'lan')
        if mode not in ('local', 'lan'): raise ValueError('Invalid network mode.')
        args += ['-f', str(ROOT/('server/compose.local.yaml' if mode == 'local' else 'server/compose.lan.yaml'))]
    environment=dict(os.environ,**(editor.configuration() if visual else {}))
    return run(args + list(arguments), capture=capture, data=data, check=check,env=environment)


def sql(query, database='openmu'):
    return compose('exec','-T','database','psql','-U','postgres','-d',database,
                   '-At','-v','ON_ERROR_STOP=1', capture=True, data=query).stdout.strip()


def detect_address():
    connection = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    try:
        # UDP connect chooses an interface; no datagram is sent.
        connection.connect(('192.0.2.1', 9))
        return lan_address(connection.getsockname()[0])
    finally:
        connection.close()


def choose_subnet():
    names = run(['docker','network','ls','-q'], capture=True).stdout.split()
    networks = json.loads(run(['docker','network','inspect',*names], capture=True).stdout) if names else []
    used = [ipaddress.ip_network(c['Subnet']) for n in networks for c in n.get('IPAM',{}).get('Config',[]) or [] if 'Subnet' in c]
    for octet in range(200, 254):
        candidate = ipaddress.ip_network(f'10.254.{octet}.0/24')
        if not any(candidate.version == old.version and candidate.overlaps(old) for old in used):
            return str(candidate)
    raise ValueError('No unused MU LAN subnet was found. Configure NETWORK_SUBNET outside the checkout.')


def configure(address=None, project=None, admin_port=None, mode=None):
    docker_ready()
    config = read_config(False)
    name = project or config.get('COMPOSE_PROJECT_NAME','mu-lan')
    if not re.fullmatch(r'[a-z][a-z0-9-]{1,35}', name):
        raise ValueError('Project names must use 2–36 lowercase letters, digits or hyphens.')
    if config and project and project != config['COMPOSE_PROJECT_NAME']:
        raise ValueError('Use a separate MU_STATE_HOME for a second project; do not rename existing volumes.')
    port = int(admin_port or config.get('ADMIN_PORT',8089))
    if not 1024 <= port <= 65535:
        raise ValueError('Choose an admin port between 1024 and 65535.')
    if mode is not None and mode not in ('local', 'lan'): raise ValueError('Invalid network mode.')
    network_mode = mode or config.get('NETWORK_MODE','lan')
    candidate = address or config.get('LAN_ADDRESS')
    if network_mode == 'local' and not candidate:
        candidate = '127.0.0.1'
    elif not candidate or (network_mode == 'lan' and candidate == '127.0.0.1'):
        candidate = detect_address()
    config.update(COMPOSE_PROJECT_NAME=name,
                  NETWORK_MODE=network_mode,
                  LAN_ADDRESS='127.0.0.1' if network_mode == 'local' and candidate == '127.0.0.1' else lan_address(candidate),
                  ADMIN_PORT=str(port),
                  NETWORK_SUBNET=config.get('NETWORK_SUBNET') or choose_subnet(),
                  DB_PASSWORD=config.get('DB_PASSWORD') or secrets.token_hex(24),
                  ADMIN_PASSWORD=config.get('ADMIN_PASSWORD') or secrets.token_hex(16))
    write_config(config)
    return config


def wait_panel():
    url = 'http://127.0.0.1:' + read_config()['ADMIN_PORT'] + '/'
    for _ in range(180):
        try:
            with urllib.request.urlopen(url, timeout=3) as response:
                if response.status == 200:
                    return
        except (OSError, urllib.error.URLError):
            pass
        time.sleep(1)
    raise ValueError('Admin panel did not become ready. Use ./mu server logs.')


def harden():
    sql((ROOT/'server/disable-test-accounts.sql').read_text())


def initialize(address=None, project=None, admin_port=None, mode=None):
    configure(address, project, admin_port, mode)
    if marker().exists():
        print('Host already initialized. Configuration is preserved.')
        return
    # The base file exposes only the authenticated panel on loopback.
    compose('up','-d','--wait','--wait-timeout','300',lan=False)
    wait_panel()
    compose('stop','--timeout','60','world',lan=False)
    harden()
    atomic_private(marker(), '1\n')
    print('Host initialized. Bundled test logins are disabled. No game ports were exposed during setup.')


def start():
    docker_ready()
    if not marker().exists():
        initialize()
    compose('up','-d','--wait','--wait-timeout','300')
    wait_panel()
    print('World ready. ' + info_text())


def info_text():
    config = read_config()
    address = '127.0.0.1' if config.get('NETWORK_MODE') == 'local' else config['LAN_ADDRESS']
    return f"Players: {address}:44406 | Host panel: http://127.0.0.1:{config['ADMIN_PORT']}/"


def info():
    config = read_config(False)
    return {'configured': bool(config), 'initialized': marker().exists(),
            'address':'127.0.0.1' if config.get('NETWORK_MODE') == 'local' else config.get('LAN_ADDRESS',''), 'admin_port':int(config.get('ADMIN_PORT',8089)),
            'project':config.get('COMPOSE_PROJECT_NAME','mu-lan'), 'state_directory':str(state_home())}


def running():
    return compose('ps','--status','running','--services',capture=True).stdout.split()


def volume(name):
    config = read_config()
    labels = ['--filter','label=com.docker.compose.project='+config['COMPOSE_PROJECT_NAME'],
              '--filter','label=com.docker.compose.volume='+name]
    values = run(['docker','volume','ls','-q',*labels],capture=True).stdout.split()
    if len(values) != 1:
        raise ValueError('Expected one project-owned volume for '+name)
    return values[0]


def backup():
    docker_ready()
    was_running = 'world' in running()
    compose('up','-d','--wait','database')
    directory = private_dir(state_home()/'server/backups')
    destination = directory / (time.strftime('world-%Y%m%dT%H%M%SZ', time.gmtime()) + '-' + secrets.token_hex(2))
    temporary = private_dir(destination.with_suffix('.partial'))
    try:
        if was_running:
            compose('stop','--timeout','60','world')
        with (temporary/'database.dump').open('wb') as output:
            config = read_config()
            command = ['docker','compose','--project-name',config['COMPOSE_PROJECT_NAME'],
                       '--env-file',str(config_path()),'-f',str(ROOT/'server/compose.yaml'),
                       'exec','-T','database','pg_dump','-U','postgres','-d','openmu','-Fc']
            subprocess.run(command,stdout=output,check=True)
        (temporary/'data-counts.json').write_text(sql(COUNTS_SQL)+'\n')
        with (temporary/'panel-keys.tar.gz').open('wb') as output:
            subprocess.run(['docker','run','--rm','--network','none','-v',volume('panel-keys')+':/keys:ro',
                            '--entrypoint','tar',LOCK['database']['image'],'-czf','-','-C','/keys','.'],stdout=output,check=True)
        shutil.copyfile(config_path(),temporary/'access.env')
        shutil.copyfile(ROOT/'versions.json',temporary/'versions.json')
        files = sorted(p for p in temporary.iterdir() if p.is_file())
        (temporary/'SHA256SUMS').write_text(''.join(sha256(p)+'  '+p.name+'\n' for p in files))
        for path in temporary.iterdir(): path.chmod(0o600)
        temporary.replace(destination)
    finally:
        if was_running:
            compose('start','world')
    print('Backup: '+str(destination))
    return destination


def verify_hashes(directory):
    directory = Path(directory).expanduser().resolve()
    if ROOT == directory or ROOT in directory.parents:
        raise ValueError('Move private backups outside this public checkout before restoring.')
    for line in (directory/'SHA256SUMS').read_text().splitlines():
        expected, name = line.split(None,1)
        name = name.lstrip('* ')
        if Path(name).name != name or not re.fullmatch(r'[0-9a-f]{64}',expected):
            raise ValueError('Invalid checksum manifest.')
        if sha256(directory/name) != expected:
            raise ValueError('Backup checksum mismatch: '+name)
    for name in ('database.dump','panel-keys.tar.gz'):
        if not (directory/name).is_file(): raise ValueError('Missing backup member: '+name)
    return directory


def verify_backup(directory):
    directory = verify_hashes(directory)
    name = 'mu_restore_check_' + secrets.token_hex(6)
    compose('exec','-T','database','createdb','-U','postgres',name)
    try:
        restore_dump(directory/'database.dump',name)
        counts = json.loads(sql(COUNTS_SQL, name))
        expected = directory/'data-counts.json'
        if expected.exists() and counts != json.loads(expected.read_text()):
            raise ValueError('Restored record counts do not match the backup.')
        print('PASS: temporary database restore and record counts. '+json.dumps(counts))
    finally:
        compose('exec','-T','database','dropdb','-U','postgres','--if-exists',name)


def restore_dump(path, database='openmu', clean=False):
    config = read_config()
    args = ['docker','compose','--project-name',config['COMPOSE_PROJECT_NAME'],'--env-file',str(config_path()),
            '-f',str(ROOT/'server/compose.yaml'),'exec','-T','database','pg_restore','-U','postgres','-d',database,'--exit-on-error']
    if clean: args += ['--clean','--if-exists']
    with Path(path).open('rb') as stream:
        subprocess.run(args,stdin=stream,check=True)


def restore(directory):
    directory = verify_hashes(directory)
    start()
    backup()
    compose('stop','--timeout','60','world')
    # Prevent the LAN override being used after an interrupted restore.
    marker().unlink(missing_ok=True)
    restore_dump(directory/'database.dump',clean=True)
    import tarfile
    with tarfile.open(directory/'panel-keys.tar.gz') as archive:
        for entry in archive.getmembers():
            if entry.name.startswith('/') or '..' in Path(entry.name).parts or not (entry.isfile() or entry.isdir()):
                raise ValueError('Invalid panel-key archive entry.')
    with (directory/'panel-keys.tar.gz').open('rb') as stream:
        subprocess.run(['docker','run','--rm','-i','--network','none','-v',volume('panel-keys')+':/keys',
                        '--entrypoint','tar',LOCK['database']['image'],'-xzf','-','-C','/keys'],stdin=stream,check=True)
    harden()
    atomic_private(marker(),'1\n')
    start()
    print('Restored. Current host credentials are preserved; bundled test logins remain disabled.')


def read_packet(connection):
    def exact(count):
        value=b''
        while len(value)<count:
            chunk=connection.recv(count-len(value))
            if not chunk: raise ValueError('Connect server closed the socket.')
            value+=chunk
        return value
    header=exact(2)
    if header[0] == 0xC1: return header + exact(header[1]-2)
    if header[0] == 0xC2:
        third=exact(1)
        return header+third+exact((header[1]*256+third[0])-3)
    raise ValueError('Unexpected connect-server packet header.')


def advertised_endpoint(address):
    with socket.create_connection((address,44406),timeout=5) as connection:
        connection.settimeout(5)
        read_packet(connection)
        connection.sendall(bytes.fromhex('c106f4030000'))
        packet=read_packet(connection)
        if packet[:4] != bytes.fromhex('c116f403'):
            raise ValueError('Unexpected server-address response: '+packet[:4].hex())
        return packet[4:20].split(b'\0')[0].decode('ascii'), struct.unpack('<H',packet[20:22])[0]


def doctor():
    docker_ready()
    config=read_config()
    address = '127.0.0.1' if config.get('NETWORK_MODE') == 'local' else config['LAN_ADDRESS']
    for port in [44406,*range(45901,45907),45980]:
        with socket.create_connection((address,port),timeout=3): pass
    endpoint=advertised_endpoint(address)
    if endpoint[0] != address or endpoint[1] not in range(45901,45907):
        raise ValueError('The connect server advertises an unexpected game endpoint: '+str(endpoint))
    with urllib.request.urlopen('http://127.0.0.1:'+config['ADMIN_PORT']+'/',timeout=5) as response:
        if '/login' not in response.url: raise ValueError('Panel does not require a login.')
    ids=compose('ps','-q',capture=True).stdout.split()
    inspected=json.loads(run(['docker','inspect',*ids],capture=True).stdout)
    for service in inspected:
        role=service['Config']['Labels']['com.docker.compose.service']
        for target,bindings in service['NetworkSettings']['Ports'].items():
            for binding in bindings or []:
                expected='127.0.0.1' if target=='8080/tcp' else address
                if role!='world' or binding['HostIp'] != expected:
                    raise ValueError('Unexpected published port binding.')
    names=','.join("'"+name+"'" for name in TEST_NAMES)
    active=int(sql('SELECT count(*) FROM data."Account" WHERE "LoginName" IN ('+names+') AND "State"<>4;'))
    if active: raise ValueError('A bundled test login is still enabled.')
    print('PASS: game ports, advertised endpoint, local admin authentication, database isolation and disabled test logins.')
    if config.get('NETWORK_MODE','lan') == 'lan': print('A second physical player Mac is still needed to verify Wi-Fi isolation, firewall permissions and multiplayer gameplay.')


def stop():
    docker_ready()
    compose('stop','--timeout','60')


def down(erase=False, confirmation=None):
    docker_ready()
    config=read_config()
    if erase:
        if confirmation != config['COMPOSE_PROJECT_NAME']:
            raise ValueError('To erase the world, pass --confirm-project '+config['COMPOSE_PROJECT_NAME'])
        backup()
    compose('down','--remove-orphans',*(['--volumes'] if erase else []))
    if erase: marker().unlink(missing_ok=True)
    print('Removed this project\'s containers and network.' + (' World volumes erased; private backups retained.' if erase else ' World volumes retained.'))
