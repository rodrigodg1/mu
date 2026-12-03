#!/usr/bin/env python3
"""MU LAN command line entry point."""
from __future__ import annotations
import argparse
import json
import platform
import subprocess
import sys
from common import ROOT, config_path, private_dir, read_config, run, state_home
import server


def main():
    parser=argparse.ArgumentParser(description='MU LAN: independent Docker host and macOS player.')
    sections=parser.add_subparsers(dest='section',required=True)
    host=sections.add_parser('server').add_subparsers(dest='action',required=True)
    for name in ('init','configure'):
        p=host.add_parser(name)
        p.add_argument('--address')
        p.add_argument('--project')
        p.add_argument('--admin-port',type=int)
        p.add_argument('--mode',choices=('local','lan'))
    for name in ('start','stop','down','status','info','doctor','backup','credentials','logs','admin'):
        host.add_parser(name)
    p=host.add_parser('erase');p.add_argument('--confirm-project',required=True)
    p=host.add_parser('restore');p.add_argument('backup');p.add_argument('--replace-world',action='store_true',required=True)
    p=host.add_parser('verify-backup');p.add_argument('backup')
    player=sections.add_parser('client').add_subparsers(dest='action',required=True)
    p=player.add_parser('install');p.add_argument('--build',action='store_true');p.add_argument('--jobs',type=int)
    player.add_parser('package')
    p=player.add_parser('play');p.add_argument('--server')
    sections.add_parser('build-host')
    args=parser.parse_args()
    if args.section=='build-host':
        import client
        client.build_host();return
    if args.section=='client':
        import client
        if args.action=='install': client.install(args.build,args.jobs)
        elif args.action=='package': client.package()
        elif args.action=='play': client.play(args.server)
        return
    action=args.action
    if action=='init': server.initialize(args.address,args.project,args.admin_port,args.mode)
    elif action=='configure':
        server.configure(args.address,args.project,args.admin_port,args.mode)
        print('Configuration saved outside Git. Restart the world to apply network changes.')
    elif action=='start': server.start()
    elif action=='stop': server.stop()
    elif action=='down': server.down()
    elif action=='erase': server.down(True,args.confirm_project)
    elif action=='restore': server.restore(args.backup)
    elif action=='verify-backup': server.verify_backup(args.backup)
    elif action=='doctor': server.doctor()
    elif action=='backup': server.backup()
    elif action=='info': print(json.dumps(server.info()))
    elif action=='status':
        try:
            server.docker_ready()
            active='world' in server.running()
        except (ValueError,subprocess.CalledProcessError): active=False
        print('running' if active else 'stopped')
    elif action=='credentials':
        config=read_config()
        print('Host-only panel: http://127.0.0.1:'+config['ADMIN_PORT']+'/')
        print('Panel user: admin\nPanel password: '+config['ADMIN_PASSWORD'])
        print('Do not share this panel password with players. Create their game accounts in Accounts.')
    elif action=='logs':
        path=private_dir(state_home()/'server/logs')/'server.log'
        path.write_text(server.compose('logs','--no-color','--tail','400',capture=True).stdout)
        path.chmod(0o600)
        print(path)
        if platform.system()=='Darwin': run(['open','-a','TextEdit',path])
    elif action=='admin':
        server.start()
        if platform.system()=='Darwin': run(['open','http://127.0.0.1:'+read_config()['ADMIN_PORT']+'/accounts'])
        else: print(server.info_text())


if __name__=='__main__':
    try:
        main()
    except (ValueError,FileNotFoundError,subprocess.CalledProcessError,OSError) as error:
        # Never dump config dictionaries or subprocess environments into logs.
        print('Error: '+str(error),file=sys.stderr)
        sys.exit(1)
