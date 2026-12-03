"""Boundary and lifecycle checks; all fixtures live outside the checkout."""
import io
import json
import os
from pathlib import Path
import socket
import sys
import tarfile
import tempfile
import unittest
from unittest.mock import patch

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'tools'))
import common
import server


class CoreTests(unittest.TestCase):
    def setUp(self):
        self.directory=tempfile.TemporaryDirectory()
        self.state=Path(self.directory.name)
        self.environment=patch.dict(os.environ,{'MU_STATE_HOME':str(self.state/'private')})
        self.environment.start()
        self.editor_prepare=patch.object(server.editor,'prepare');self.editor_prepare.start()

    def tearDown(self):
        self.environment.stop()
        self.editor_prepare.stop()
        self.directory.cleanup()

    def test_lan_address_rejects_public_loopback_and_wildcard(self):
        for address in ['127.0.0.1','0.0.0.0','8.8.8.8','::1','192.168.1.2:44406','192.168.1.2\nBAD=1']:
            with self.subTest(address=address),self.assertRaises(ValueError): common.lan_address(address)
        for address in ['10.1.2.3','172.19.1.2','192.168.1.50']:
            self.assertEqual(common.lan_address(address),address)

    def test_player_host_is_an_argument_not_a_shell_or_url(self):
        for value in ['; touch /tmp/not-used','http://host.local','host:44406','host\nname','/tmp/file','-bad']:
            with self.subTest(value=value),self.assertRaises(ValueError): common.player_host(value)
        self.assertEqual(common.player_host(' game-host.local '),'game-host.local')

    def test_secret_state_cannot_be_written_in_the_checkout(self):
        for path in [common.ROOT,common.ROOT/'private']:
            with self.assertRaises(ValueError): common.outside_checkout(path)
        link=self.state/'checkout-link';link.symlink_to(common.ROOT,target_is_directory=True)
        with self.assertRaises(ValueError): common.outside_checkout(link/'nested')

    def test_moved_helper_rejects_git_and_app_destinations(self):
        checkout=self.state/'another-checkout';checkout.mkdir()
        (checkout/'.git').write_text('gitdir: /unused/worktree\n')
        alias=self.state/'alias';alias.symlink_to(checkout,target_is_directory=True)
        relocated=self.state/'Host.app/Contents/Resources/Host'
        with patch.object(common,'ROOT',relocated):
            for path in [checkout/'private',alias/'cache',self.state/'Other.app/Contents/private']:
                with self.subTest(path=path),self.assertRaises(ValueError): common.outside_checkout(path)
            self.assertEqual(common.outside_checkout(self.state/'private'),(self.state/'private').resolve())

    def test_config_permissions_and_no_shell_evaluation(self):
        config={'ADMIN_PASSWORD':'literal-value','DB_PASSWORD':'literal-value','LAN_ADDRESS':'192.168.1.50'}
        common.write_config(config)
        self.assertEqual(common.read_config(),config)
        self.assertEqual(common.config_path().stat().st_mode&0o777,0o600)
        self.assertEqual(common.config_path().parent.stat().st_mode&0o777,0o700)
        with self.assertRaises(ValueError): common.write_config({'LAN_ADDRESS':'x\nADMIN_PASSWORD=y'})

    def test_archive_cannot_escape_or_create_devices(self):
        for name,kind,link in [('../outside',tarfile.REGTYPE,''),('inside',tarfile.SYMTYPE,'../../outside'),('device',tarfile.CHRTYPE,'')]:
            archive=self.state/'bad.tar.gz'
            with tarfile.open(archive,'w:gz') as stream:
                member=tarfile.TarInfo(name);member.type=kind;member.linkname=link
                stream.addfile(member)
            with self.assertRaises(ValueError): common.extract(archive,self.state/'extract')

    def test_archive_extracts_a_small_public_fixture(self):
        archive=self.state/'safe.tar.gz'
        with tarfile.open(archive,'w:gz') as stream:
            content=b'safe fixture';member=tarfile.TarInfo('Data/fixture.txt');member.size=len(content)
            stream.addfile(member,io.BytesIO(content))
        common.extract(archive,self.state/'extract')
        self.assertEqual((self.state/'extract/Data/fixture.txt').read_bytes(),b'safe fixture')

    def test_base_initialization_does_not_enable_lan_override(self):
        common.write_config({'COMPOSE_PROJECT_NAME':'mu-test'})
        with patch.object(server,'run') as execute:
            server.compose('up','-d')
            command=execute.call_args.args[0]
            self.assertNotIn(str(common.ROOT/'server/compose.lan.yaml'),command)
            common.atomic_private(server.marker(),'1\n')
            server.compose('up','-d')
            self.assertIn(str(common.ROOT/'server/compose.lan.yaml'),execute.call_args.args[0])

    def test_visual_editor_can_be_disabled_without_preparing_sources(self):
        common.write_config({'COMPOSE_PROJECT_NAME':'mu-test'})
        with patch.dict(os.environ,{'MU_VISUAL_EDITOR':'0'}),patch.object(server,'run') as execute:
            server.compose('up','-d',lan=False)
            self.assertNotIn(str(common.ROOT/'server/compose.visual.yaml'),execute.call_args.args[0])
            server.editor.prepare.assert_not_called()

    def test_local_mode_uses_only_loopback_game_override(self):
        common.write_config({'COMPOSE_PROJECT_NAME':'mu-test','NETWORK_MODE':'local'})
        common.atomic_private(server.marker(),'1\n')
        with patch.object(server,'run') as execute:
            server.compose('up','-d')
            command=execute.call_args.args[0]
            self.assertIn(str(common.ROOT/'server/compose.local.yaml'),command)
            self.assertNotIn(str(common.ROOT/'server/compose.lan.yaml'),command)
        local=(common.ROOT/'server/compose.local.yaml').read_text()
        self.assertIn('-resolveIP:127.0.0.1',local)
        for port in ('44406','45901-45906','45980'):
            self.assertIn('127.0.0.1:'+port+':'+port,local)

    def test_new_local_configuration_does_not_need_a_lan_address(self):
        with patch.object(server,'docker_ready'),patch.object(server,'choose_subnet',return_value='10.254.200.0/24'),patch.object(server,'detect_address',side_effect=AssertionError('LAN detection is unnecessary')):
            config=server.configure(project='mu-test',mode='local')
        self.assertEqual(config['NETWORK_MODE'],'local')
        self.assertEqual(config['LAN_ADDRESS'],'127.0.0.1')

    def test_hardening_happens_before_marker_and_lan_exposure(self):
        events=[]
        with patch.object(server,'configure'),patch.object(server,'wait_panel'),patch.object(server,'compose',side_effect=lambda *a,**k:events.append((a,k))),patch.object(server,'harden',side_effect=lambda:events.append(('harden',server.marker().exists()))):
            server.initialize()
        self.assertEqual(events[0][1]['lan'],False)
        self.assertEqual(events[1][0],('stop','--timeout','60','world'))
        self.assertEqual(events[2],('harden',False))
        self.assertTrue(server.marker().exists())

    def test_checksum_manifest_rejects_traversal(self):
        backup=self.state/'backup';backup.mkdir()
        (backup/'SHA256SUMS').write_text('0'*64+'  ../outside\n')
        with self.assertRaises(ValueError): server.verify_hashes(backup)

    def test_erase_requires_matching_project_confirmation(self):
        with patch.object(server,'docker_ready'),patch.object(server,'read_config',return_value={'COMPOSE_PROJECT_NAME':'mu-owned'}),patch.object(server,'backup') as backup,patch.object(server,'compose') as compose:
            with self.assertRaises(ValueError): server.down(True,'another-project')
            backup.assert_not_called();compose.assert_not_called()

    def test_connect_redirect_protocol_decodes_actual_endpoint(self):
        packet=bytes.fromhex('c116f403')+b'192.168.1.50'.ljust(16,b'\0')+(45902).to_bytes(2,'little')
        class Connection:
            def __init__(self): self.data=bytes.fromhex('c1040001')+packet
            def __enter__(self): return self
            def __exit__(self,*args): pass
            def settimeout(self,value): pass
            def sendall(self,value): self.request=value
            def recv(self,count): value=self.data[:min(count,2)];self.data=self.data[len(value):];return value
        with patch.object(socket,'create_connection',return_value=Connection()):
            self.assertEqual(server.advertised_endpoint('192.168.1.50'),('192.168.1.50',45902))


if __name__=='__main__': unittest.main()
