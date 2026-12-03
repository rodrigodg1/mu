import sys
from pathlib import Path
import unittest
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'tools'))
from audit import findings


class AuditTests(unittest.TestCase):
    def test_detects_staged_secret_without_echoing_it(self):
        token='ghp_'+'a'*36
        self.assertTrue(findings('README.md',token.encode()))
        self.assertTrue(findings('.env',b'private content'))
        self.assertTrue(findings('backup.dump',b'binary'))
        self.assertTrue(findings('readme.txt',b'local-fixture-value',['local-fixture-value']))

    def test_public_placeholders_and_pins_are_allowed(self):
        self.assertFalse(findings('.env.example',b'ADMIN_PASSWORD=\nDB_PASSWORD=\n'))
        self.assertFalse(findings('versions.json',b'{"sha256":"' + b'a'*64 + b'"}'))


if __name__=='__main__': unittest.main()
