#!/usr/bin/env python3
"""Validate a ready player app before sharing it, without echoing private data."""
import json
from pathlib import Path
import re
import sys
from common import read_config,run
from client import app_path


def main():
    app=app_path()
    run(['codesign','--verify','--deep','--strict',app])
    resources=app/'Contents/Resources'
    manifest=json.loads((resources/'client-build.json').read_text())
    if not (resources/'LICENSE').exists(): raise ValueError('MIT license missing from player package.')
    if not any((resources/'ThirdPartyLicenses').iterdir()): raise ValueError('Bundled-library notices are missing.')
    game=resources/'Runtime/Main.app/Contents'
    for binary in [game/'MacOS/Main',game/'MacOS/MUnique.Client.Library.dylib',*(game/'Frameworks').glob('*.dylib')]:
        dependencies=run(['otool','-L',binary],capture=True).stdout
        if '/opt/homebrew/' in dependencies or '/usr/local/' in dependencies:
            raise ValueError('Game still refers to external Homebrew libraries.')
    settings=(game/'MacOS/config.ini').read_text()
    if 'SavePassword=0' not in settings or 'RememberMe=0' not in settings:
        raise ValueError('The distributed initial config enables saved game credentials.')
    config=read_config(False)
    secrets=[v.encode() for key,v in config.items() if 'PASSWORD' in key and v]
    forbidden={'access.env','ACESSO-LOCAL.txt','config.env','.env','database.dump','panel-keys.tar.gz'}
    checked=0
    for path in app.rglob('*'):
        if path.is_symlink() or not path.is_file(): continue
        if path.name in forbidden or path.suffix in {'.dump','.p12','.pem','.key'}:
            raise ValueError('Private host artifact in player app: '+path.name)
        overlap=max([len(secret) for secret in secrets] or [1])-1
        previous=b''
        with path.open('rb') as stream:
            for chunk in iter(lambda:stream.read(1024*1024),b''):
                data=previous+chunk
                if any(secret in data for secret in secrets):
                    raise ValueError('A private host credential appears in the player app.')
                previous=data[-overlap:] if overlap else b''
        checked+=1
    print('PASS: player signature, bundled dependencies/notices, clean initial config and no host credentials/artifacts in '+str(checked)+' files.')
    print(json.dumps(manifest))


if __name__=='__main__': main()
