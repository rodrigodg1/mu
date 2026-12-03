"""Install and package an independent player app; never include host credentials."""
from __future__ import annotations
import json
import os
from pathlib import Path
import platform
import plistlib
import re
import shutil
import subprocess
import tarfile
import tempfile
import time
from common import (ROOT, LOCK, applications_home, cache_home, download, extract,
                    player_host, private_dir, read_config, run, state_home)


def app_path():
    return applications_home() / 'MU Player.app'


def require_macos():
    if platform.system() != 'Darwin':
        raise ValueError('The native player installer runs on macOS.')
    if not shutil.which('swiftc') or not shutil.which('otool'):
        raise ValueError('Install Command Line Tools first: xcode-select --install')


def assets():
    directory=cache_home()/'game-data'/LOCK['client']['data_release']
    if not (directory/'.complete').exists():
        extract(download(LOCK['client_archives'][1]),directory)
        (directory/'.complete').write_text(LOCK['client']['data_release']+'\n')
    return directory


def build_runtime(jobs=None):
    require_macos()
    for command in ['git','cmake','ninja','dotnet','brew','pkg-config']:
        if not shutil.which(command):
            raise ValueError('Source build needs '+command+'. See client/README.md for prerequisites.')
    installed=run(['dotnet','--list-sdks'],capture=True).stdout
    versions=re.findall(r'^(10\.\d+\.\d+)\s',installed,re.MULTILINE)
    if not versions:
        raise ValueError('Use a .NET 10 SDK; the documented version is 10.0.404.')
    sdk='10.0.404' if '10.0.404' in versions else max(versions,key=lambda v:tuple(map(int,v.split('.'))))
    source=cache_home()/'source'/LOCK['client']['commit']
    if not (source/'.git').exists():
        source.parent.mkdir(parents=True,exist_ok=True)
        run(['git','clone','--depth','1','--filter=blob:none','--no-checkout',
             '--branch',LOCK['client']['release'],LOCK['client']['repository']+'.git',source])
        run(['git','-C',source,'sparse-checkout','set','--no-cone','/*','!/src/bin/Data/','!/src/bin/fonts/'])
        run(['git','-C',source,'checkout',LOCK['client']['commit']])
    if run(['git','-C',source,'rev-parse','HEAD'],capture=True).stdout.strip()!=LOCK['client']['commit']:
        raise ValueError('Cached source is not at the pinned client revision.')
    (source/'global.json').write_text(json.dumps({'sdk':{'version':sdk,'rollForward':'disable'}})+'\n')
    data=assets()
    for name in ('Data','fonts'):
        target=source/'src/bin'/name
        target.parent.mkdir(parents=True,exist_ok=True)
        if not target.exists(): target.symlink_to(data/name,target_is_directory=True)
    arch=platform.machine()
    if arch not in ('arm64','x86_64'): raise ValueError('Unsupported Mac architecture.')
    major=platform.mac_ver()[0].split('.')[0]
    build=cache_home()/'build'/f'{LOCK["client"]["release"]}-{arch}-macos{major}'
    brew_prefix=run(['brew','--prefix'],capture=True).stdout.strip()
    openssl=run(['brew','--prefix','openssl@3'],capture=True).stdout.strip()
    environment=dict(os.environ)
    environment['PKG_CONFIG_PATH']=brew_prefix+'/opt/brotli/lib/pkgconfig:'+environment.get('PKG_CONFIG_PATH','')
    # NativeAOT emits unquoted NuGet archive paths on macOS. Keep its package
    # path free of spaces without moving the operator's persistent cache.
    with tempfile.TemporaryDirectory(prefix='mu-native-',dir='/tmp') as directory:
        packages=Path(directory)/'packages'
        packages.symlink_to(private_dir(cache_home()/'nuget'),target_is_directory=True)
        run(['cmake','-S',source,'-B',build,'-G','Ninja Multi-Config',
             '-DCMAKE_SYSTEM_NAME=Darwin','-DCMAKE_SYSTEM_PROCESSOR='+arch,
             '-DCMAKE_OSX_ARCHITECTURES='+arch,'-DCMAKE_OSX_DEPLOYMENT_TARGET='+major+'.0',
             '-DENABLE_EDITOR=OFF','-DENABLE_CONTROL_SOCKET=OFF','-DENABLE_IN_GAME_TESTS=OFF',
             '-DMU_COPY_RUNTIME_ASSETS=OFF','-DBUILD_TESTING=OFF',
             '-DMU_NUGET_CACHE_DIR='+str(packages),
             '-DOPENSSL_ROOT_DIR='+openssl,'-DCMAKE_PREFIX_PATH='+brew_prefix,
             '-DCMAKE_EXE_LINKER_FLAGS=-Wl,-headerpad_max_install_names'],env=environment)
        run(['cmake','--build',build,'--config','Release','--parallel',str(jobs or min(os.cpu_count() or 4,8))],env=environment)
    app=build/'src/Release/Main.app'
    if not (app/'Contents/MacOS/Main').exists(): raise ValueError('The native build did not produce Main.app.')
    return app, int(major)


def portable_libraries():
    """Fetch public ARM64 macOS-26 bottles; tokens and state are never packaged."""
    aliases={}
    notices=[]
    for entry in LOCK['client_libraries']:
        directory=cache_home()/'libraries'/entry['sha256']
        archive=download(entry)
        if not (directory/'.complete').exists():
            directory.mkdir(parents=True,exist_ok=True)
            with tarfile.open(archive) as stream:
                for member in stream.getmembers():
                    parts=Path(member.name).parts
                    if member.name.startswith('/') or '..' in parts:
                        raise ValueError('Invalid library bottle member.')
                    # Ignore package-management links/configuration; extract only code and notices.
                    wanted=('lib' in parts and member.name.endswith('.dylib')) or Path(member.name).name.upper().startswith(('LICENSE','COPYING','NOTICE'))
                    if member.isfile() and wanted:
                        target=directory/member.name
                        target.parent.mkdir(parents=True,exist_ok=True)
                        with stream.extractfile(member) as source,target.open('wb') as output:
                            shutil.copyfileobj(source,output)
            (directory/'.complete').write_text(entry['sha256'])
        libraries=list(directory.rglob('*.dylib'))
        for name,prefix in [('libcrypto.3.dylib','libcrypto.3'),('libssl.3.dylib','libssl.3'),('libturbojpeg.0.dylib','libturbojpeg.0')]:
            candidates=[p for p in libraries if p.name.startswith(prefix)]
            if candidates: aliases[name]=sorted(candidates)[0]
        notices.extend(p for p in directory.rglob('*') if p.is_file() and p.name.upper().startswith(('LICENSE','COPYING','NOTICE')))
    for required in ['libcrypto.3.dylib','libturbojpeg.0.dylib']:
        if required not in aliases: raise ValueError('Required library missing from its pinned bottle: '+required)
    return aliases,notices


def bundle_libraries(app, overrides=None):
    """Copy Homebrew dylibs and replace their absolute paths inside the game."""
    executable=app/'Contents/MacOS'
    frameworks=app/'Contents/Frameworks'
    frameworks.mkdir(exist_ok=True)
    queue=[executable/'Main',executable/'MUnique.Client.Library.dylib']
    visited=set()
    sources={}
    notices=[]
    overrides=overrides or {}
    while queue:
        binary=queue.pop(0)
        if binary in visited: continue
        visited.add(binary)
        output=run(['otool','-L',binary],capture=True).stdout
        for line in output.splitlines()[1:]:
            dependency=line.strip().split(' (',1)[0]
            if dependency.startswith(('/System/','/usr/lib/')): continue
            if dependency.startswith(('/opt/homebrew/','/usr/local/')):
                original=overrides.get(Path(dependency).name,Path(dependency)).resolve()
                if not original.is_file(): raise ValueError('Missing runtime library: '+dependency)
                target=frameworks/original.name
                if target.name in sources and sources[target.name]!=original:
                    raise ValueError('Two runtime libraries have the same file name.')
                if not target.exists():
                    shutil.copy2(original,target)
                    target.chmod(target.stat().st_mode | 0o200)
                    sources[target.name]=original
                    package=original.parent.parent
                    notices.extend(p for p in package.rglob('*') if p.is_file() and p.name.upper().startswith(('LICENSE','COPYING','NOTICE')))
                    run(['install_name_tool','-id','@executable_path/../Frameworks/'+target.name,target])
                    queue.append(target)
                run(['install_name_tool','-change',dependency,'@executable_path/../Frameworks/'+target.name,binary])
            elif dependency.startswith('@'):
                # The AOT library's own @rpath identity is not an external dependency.
                if Path(dependency).name==binary.name: continue
                if dependency.startswith('@executable_path/../Frameworks/') and (frameworks/Path(dependency).name).exists(): continue
                candidate=executable/Path(dependency).name
                if not candidate.exists(): raise ValueError('Unresolved bundled dependency: '+dependency)
            elif Path(dependency).is_absolute():
                raise ValueError('Unexpected absolute runtime dependency: '+dependency)
    for binary in visited:
        output=run(['otool','-L',binary],capture=True).stdout
        if '/opt/homebrew/' in output or '/usr/local/' in output:
            raise ValueError('Player app still depends on an external Homebrew library.')
    # Check the actual imported ABI against each replacement library.
    imports=run(['nm','-m','-u',executable/'Main'],capture=True).stdout
    for library in frameworks.iterdir():
        provider=library.name.split('.dylib')[0]
        provider_alias='libcrypto' if provider.startswith('libcrypto.') else provider
        needed={symbol for symbol,origin in re.findall(r'external (\S+) \(from ([^)]+)\)',imports)
                if origin==provider_alias or origin==provider or (origin.startswith('libturbojpeg.') and provider.startswith('libturbojpeg.'))}
        exports={line.split()[-1] for line in run(['nm','-gU',library],capture=True).stdout.splitlines() if line.split()}
        if needed-exports:
            raise ValueError('Bundled library does not supply the game\'s imported symbols: '+library.name)
    minimum=0
    for binary in visited:
        commands=run(['otool','-l',binary],capture=True).stdout
        versions=[int(v) for v in re.findall(r'\bminos\s+(\d+)\.',commands)]
        if versions: minimum=max(minimum,*versions)
    return notices,minimum


def build_launcher(app, role='player', architectures=None):
    source=ROOT/('client/MUPlayer.swift' if role=='player' else 'host/MUHost.swift')
    contents=app/'Contents'
    (contents/'MacOS').mkdir(parents=True,exist_ok=True)
    (contents/'Resources').mkdir(exist_ok=True)
    if (ROOT/'LICENSE').exists():
        shutil.copyfile(ROOT/'LICENSE',contents/'Resources/LICENSE')
    binary=contents/'MacOS'/('MUPlayer' if role=='player' else 'MUHost')
    architectures=architectures or [platform.machine()]
    temporary=private_dir(cache_home()/'launcher-build')
    parts=[]
    for arch in architectures:
        part=temporary/(role+'-'+arch)
        run(['swiftc','-parse-as-library','-O','-target',arch+'-apple-macosx14.0',
             '-file-prefix-map',str(ROOT)+'=.',source,'-o',part,
             '-framework','AppKit','-framework','WebKit','-framework','SwiftUI'])
        parts.append(part)
    if len(parts)>1: run(['lipo','-create',*parts,'-output',binary])
    else: shutil.copy2(parts[0],binary)
    plist={
        'CFBundleName':'MU Player' if role=='player' else 'MU Host',
        'CFBundleDisplayName':'MU Player' if role=='player' else 'MU Host',
        'CFBundleIdentifier':'org.mu.lan.'+role,
        'CFBundleVersion':'1','CFBundleShortVersionString':'1.0',
        'CFBundleExecutable':binary.name,'CFBundlePackageType':'APPL',
        'LSMinimumSystemVersion':'14.0','NSHighResolutionCapable':True,
        'NSLocalNetworkUsageDescription':'Conectar ao servidor de MU na sua rede local.',
        'NSAppTransportSecurity':{'NSAllowsLocalNetworking':True,'NSAllowsArbitraryLoadsInWebContent':True}}
    (contents/'Info.plist').write_bytes(plistlib.dumps(plist))
    run(['codesign','--force','--deep','--sign','-',app])
    run(['codesign','--verify','--deep','--strict',app])


def install(force_build=False,jobs=None):
    require_macos()
    architecture=platform.machine()
    major=int(platform.mac_ver()[0].split('.')[0])
    if architecture=='arm64' and major>=26 and not force_build:
        runtime=cache_home()/'runtime'/LOCK['client']['release']
        extract(download(LOCK['client_archives'][0]),runtime)
        engine=runtime/'Main.app'
        minimum=26
        overrides,notices=portable_libraries()
    else:
        engine,minimum=build_runtime(jobs)
        overrides,notices={},[]
    destination=app_path()
    staging=applications_home()/'MU Player.staging.app'
    applications_home().mkdir(parents=True,exist_ok=True)
    if staging.exists(): shutil.rmtree(staging)
    game=staging/'Contents/Resources/Runtime/Main.app'
    shutil.copytree(engine,game,symlinks=True)
    game_data=game/'Contents/Resources/GameData'
    shutil.copytree(assets()/'Data',game_data/'Data',dirs_exist_ok=True)
    shutil.copytree(assets()/'fonts',game_data/'fonts',dirs_exist_ok=True)
    for name in ('Data','fonts'):
        link=game/'Contents/MacOS'/name
        if link.is_symlink(): link.unlink()
        elif link.is_dir(): shutil.rmtree(link)
        link.symlink_to('../Resources/GameData/'+name,target_is_directory=True)
    shutil.copyfile(ROOT/'client/config.ini',game/'Contents/MacOS/config.ini')
    info=game/'Contents/Info.plist'
    metadata=plistlib.loads(info.read_bytes())
    metadata['NSLocalNetworkUsageDescription']='Conectar ao servidor de MU na sua rede local.'
    info.write_bytes(plistlib.dumps(metadata))
    extra_notices,library_minimum=bundle_libraries(game,overrides)
    minimum=max(minimum,library_minimum)
    run(['codesign','--force','--deep','--sign','-',game])
    resources=staging/'Contents/Resources'
    notice_directory=resources/'ThirdPartyLicenses'
    notice_directory.mkdir()
    unique=sorted(set(notices+extra_notices))
    for index,notice in enumerate(unique):
        shutil.copyfile(notice,notice_directory/(str(index)+'-'+notice.name))
    (resources/'client-build.json').write_text(json.dumps({
        'architecture':architecture,'minimum_macos_major':minimum,
        'runtime_release':LOCK['client']['release'],'runtime_commit':LOCK['client']['commit'],
        'data_release':LOCK['client']['data_release'],'built_from_source':bool(force_build or minimum!=26 or architecture!='arm64')},indent=2)+'\n')
    # Public attribution is included; private host configuration never enters this bundle.
    shutil.copyfile(ROOT/'THIRD_PARTY.md',resources/'THIRD_PARTY.md')
    build_launcher(staging,architectures=[architecture])
    previous=applications_home()/'MU Player.previous.app'
    if previous.exists(): shutil.rmtree(previous)
    if destination.exists(): destination.rename(previous)
    staging.rename(destination)
    print('Installed '+str(destination))
    return destination


def package():
    app=app_path()
    if not app.exists(): raise ValueError('Install the player first: ./mu client install')
    run(['codesign','--verify','--deep','--strict',app])
    manifest=json.loads((app/'Contents/Resources/client-build.json').read_text())
    output=private_dir(state_home()/'exports')/f'MU-Player-macos-{manifest["architecture"]}-{manifest["minimum_macos_major"]}plus.zip'
    run(['ditto','-c','-k','--sequesterRsrc','--keepParent',app,output])
    print('Player-only package (no server credentials): '+str(output))
    return output


def play(address=None):
    if not app_path().exists(): raise ValueError('Install the player first: ./mu client install')
    args=['open',app_path()]
    config = read_config(False)
    address=address or ('127.0.0.1' if config.get('NETWORK_MODE') == 'local' else config.get('LAN_ADDRESS'))
    if address: args=['open','-n',app_path(),'--args','--server',player_host(address)]
    run(args)


def build_host():
    require_macos()
    # Bundle only public helpers so the app can move without the checkout.
    destination=ROOT/'dist/MU Host.app'
    staging=ROOT/'dist/MU Host.staging.app'
    if staging.exists(): shutil.rmtree(staging)
    helper=staging/'Contents/Resources/Host'
    helper.mkdir(parents=True)
    for name in ('mu','versions.json','LICENSE','THIRD_PARTY.md',
                 'tools/common.py','tools/server.py','tools/mu.py','tools/client.py','tools/editor.py',
                 'scripts/control.sh','server/compose.yaml','server/compose.lan.yaml','server/compose.local.yaml',
                 'server/compose.visual.yaml','server/disable-test-accounts.sql'):
        (helper/name).parent.mkdir(parents=True,exist_ok=True)
        shutil.copy2(ROOT/name,helper/name)
    for name in ('Dockerfile','Shared.csproj','ItemCatalog.razor','CatalogChoice.cs','CatalogPlacement.cs','CatalogItemFactory.cs','CatalogOptionField.razor','QuickCharacter.razor','PanelTheme.razor','patch.py','Tests.csproj','PlacementTests.cs'):
        target=helper/'server/editor'/name;target.parent.mkdir(parents=True,exist_ok=True)
        shutil.copy2(ROOT/'server/editor'/name,target)
    build_launcher(staging,role='host',architectures=['arm64','x86_64'])
    previous=ROOT/'dist/MU Host.previous.app'
    if previous.exists(): shutil.rmtree(previous)
    if destination.exists(): destination.rename(previous)
    staging.rename(destination)
    print('Built '+str(destination)+'; this host app can be moved independently.')
