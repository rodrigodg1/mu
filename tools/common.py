"""Shared paths and subprocess helpers. No private state lives in the checkout."""
from __future__ import annotations
import hashlib
import ipaddress
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import tarfile
import urllib.request

ROOT = Path(__file__).resolve().parents[1]
LOCK = json.loads((ROOT / 'versions.json').read_text())


def outside_checkout(path):
    path = Path(path).expanduser().resolve()
    parents = (path, *path.parents)
    if path == ROOT or ROOT in path.parents or any((parent/'.git').exists() or parent.suffix.lower()=='.app' for parent in parents):
        raise ValueError('Private state and caches must be outside Git checkouts and app bundles.')
    return path


def state_home():
    return outside_checkout(os.environ.get('MU_STATE_HOME', Path.home() / 'Library/Application Support/MU LAN'))


def cache_home():
    return outside_checkout(os.environ.get('MU_CACHE_HOME', Path.home() / 'Library/Caches/MU LAN'))


def applications_home():
    return outside_checkout(os.environ.get('MU_APPLICATIONS_HOME', Path.home() / 'Applications'))


def private_dir(path):
    path.mkdir(parents=True, exist_ok=True, mode=0o700)
    path.chmod(0o700)
    return path


def run(args, capture=False, data=None, check=True, cwd=None, env=None):
    return subprocess.run([str(x) for x in args], input=data, text=True,
                          stdout=subprocess.PIPE if capture else None,
                          stderr=subprocess.PIPE if capture else None,
                          check=check, cwd=cwd, env=env)


def atomic_private(path, text):
    private_dir(path.parent)
    temporary = path.with_name(path.name + '.partial')
    descriptor = os.open(str(temporary), os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
    with os.fdopen(descriptor, 'w', encoding='utf-8') as stream:
        stream.write(text)
    temporary.chmod(0o600)
    temporary.replace(path)
    path.chmod(0o600)


def config_path():
    return state_home() / 'server/config.env'


def read_config(required=True):
    path = config_path()
    if not path.exists():
        if required:
            raise ValueError('Initialize the host first: ./mu server init --address YOUR_LAN_IP')
        return {}
    return dict(line.split('=', 1) for line in path.read_text().splitlines()
                if '=' in line and not line.startswith('#'))


def write_config(config):
    for key, value in config.items():
        if not re.fullmatch(r'[A-Z_]+', key) or any(c in str(value) for c in '\r\n\x00'):
            raise ValueError('Invalid configuration field.')
    atomic_private(config_path(), ''.join(f'{k}={v}\n' for k, v in config.items()))


def lan_address(value):
    address = ipaddress.IPv4Address(value)
    allowed = ('10.0.0.0/8', '172.16.0.0/12', '192.168.0.0/16')
    if not any(address in ipaddress.ip_network(net) for net in allowed):
        raise ValueError('Use the host Mac\'s private IPv4 address (10.x, 172.16–31.x or 192.168.x).')
    if address.is_unspecified or address.is_multicast:
        raise ValueError('Invalid LAN address.')
    return str(address)


def player_host(value):
    value = value.strip()
    if not value or len(value) > 253 or not re.fullmatch(r'[A-Za-z0-9.-]+', value):
        raise ValueError('Enter a server IPv4 address or a DNS/Bonjour host name, without a port or URL.')
    if value[0] in '.-' or value[-1] in '.-':
        raise ValueError('Invalid server host name.')
    return value


def sha256(path):
    digest = hashlib.sha256()
    with path.open('rb') as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b''):
            digest.update(chunk)
    return digest.hexdigest()


def download(entry):
    directory = private_dir(cache_home() / 'downloads')
    target = directory / entry['name']
    if not target.exists():
        print('Downloading ' + entry['name'], flush=True)
        temporary = target.with_suffix(target.suffix + '.partial')
        headers = {'User-Agent': 'MU-LAN-Installer/1'}
        if entry['url'].startswith('https://ghcr.io/v2/homebrew/core/'):
            repository = entry['url'].split('/v2/',1)[1].split('/blobs/',1)[0]
            # Public pull token, not a GitHub account credential. Never saved or logged.
            token_url='https://ghcr.io/token?service=ghcr.io&scope=repository:'+repository+':pull'
            with urllib.request.urlopen(token_url,timeout=30) as response:
                token=json.load(response)['token']
            headers['Authorization']='Bearer '+token
        request = urllib.request.Request(entry['url'], headers=headers)
        with urllib.request.urlopen(request, timeout=90) as response, temporary.open('wb') as output:
            shutil.copyfileobj(response, output, 1024 * 1024)
        if sha256(temporary) != entry['sha256']:
            temporary.unlink()
            raise ValueError('Downloaded archive checksum mismatch.')
        temporary.replace(target)
    if sha256(target) != entry['sha256']:
        raise ValueError('Cached archive checksum mismatch: ' + str(target))
    return target


def extract(archive, destination):
    """Extract release data without absolute paths, traversal or escaping links."""
    destination.mkdir(parents=True, exist_ok=True)
    base = destination.resolve()
    with tarfile.open(archive) as stream:
        for member in stream.getmembers():
            path = (base / member.name).resolve()
            if path != base and base not in path.parents:
                raise ValueError('Archive path escapes the extraction directory.')
            if member.issym() or member.islnk():
                raise ValueError('Links are not accepted in downloaded game archives.')
            elif not (member.isfile() or member.isdir()):
                raise ValueError('Unsupported archive member.')
        if hasattr(tarfile, 'data_filter'):
            stream.extractall(base, filter='data')
        else:
            stream.extractall(base)


def docker_ready():
    if not shutil.which('docker'):
        raise ValueError('Install Docker Desktop on the host, then open it.')
    if run(['docker', 'info'], capture=True, check=False).returncode:
        raise ValueError('Open Docker Desktop and wait until its engine is ready.')
