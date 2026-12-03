#!/usr/bin/env python3
"""Check public files or staged blobs without printing any discovered secrets."""
import argparse
from pathlib import Path
import re
import subprocess
import sys
from common import ROOT, read_config


def findings(name,content,known_secrets=()):
    issues=[]
    path=Path(name)
    if any(part in {'.state','.private','backups','downloads','vendor','logs'} for part in path.parts): issues.append('private/generated directory')
    if path.name.startswith('.env') and path.name!='.env.example': issues.append('environment file')
    if path.suffix.lower() in {'.dump','.pem','.p12','.pfx','.zip','.dmg','.pkg','.key'} or '.app' in ''.join(path.parts): issues.append('private or generated artifact')
    patterns=[rb'-----BEGIN (?:[A-Z0-9 ]+ )?PRIVATE KEY-----',rb'\bgh[pousr]_[A-Za-z0-9]{30,}\b',rb'\bgithub_pat_[A-Za-z0-9_]{40,}\b',rb'\bAKIA[A-Z0-9]{16}\b',rb'/' + rb'Users/[^/\s]+/',rb'(?:postgres|postgresql)://[^\s:]+:[^\s@]+@']
    if any(re.search(pattern,content) for pattern in patterns): issues.append('credential or personal-path pattern')
    if any(secret and secret.encode() in content for secret in known_secrets): issues.append('matches a local private credential')
    if len(content)>5*1024*1024: issues.append('unexpected large Git blob')
    return issues


def main():
    parser=argparse.ArgumentParser();parser.add_argument('--staged',action='store_true');args=parser.parse_args()
    commands=['git','ls-files','-z','--cached']
    if not args.staged: commands+=['--others','--exclude-standard']
    names=sorted(set(subprocess.check_output(commands,cwd=ROOT).decode().split('\0'))-{''})
    config=read_config(False)
    secrets=[config.get('DB_PASSWORD',''),config.get('ADMIN_PASSWORD','')]
    failed=False
    for name in names:
        content=subprocess.check_output(['git','show',':'+name],cwd=ROOT) if args.staged else (ROOT/name).read_bytes()
        issues=findings(name,content,secrets)
        if issues:
            failed=True
            print(name+': '+', '.join(issues),file=sys.stderr)
    if failed: return 1
    print('PASS: '+str(len(names))+' public files contain no private/generated artifacts, detected credential patterns or matching local host secrets.')
    return 0


if __name__=='__main__': sys.exit(main())
