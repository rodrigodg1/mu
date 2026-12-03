"""Build the visual panel overlay from public sources, outside the checkout."""
from functools import lru_cache
import hashlib
from pathlib import Path
import shutil
import tarfile
import sys
from common import ROOT, LOCK, cache_home, download, private_dir, run

@lru_cache(maxsize=1)
def configuration():
    digest=hashlib.sha256()
    digest.update(Path(__file__).read_bytes())
    for path in sorted((ROOT/'server/editor').iterdir()):
        if path.is_file(): digest.update(path.name.encode()+path.read_bytes())
    digest.update(LOCK['server']['image'].encode())
    digest.update(LOCK['editor_source']['sha256'].encode())
    revision=digest.hexdigest()[:16]
    return {'MU_WORLD_IMAGE':'mu-lan-visual:'+revision,
            'MU_EDITOR_CONTEXT':str(cache_home()/'panel-build'/revision)}

def prepare():
    directory=Path(configuration()['MU_EDITOR_CONTEXT'])
    if (directory/'.ready').exists(): return
    source=download(LOCK['editor_source'])
    if directory.exists(): shutil.rmtree(directory)
    private_dir(directory)
    shared=directory/'Shared';shared.mkdir()
    prefix='OpenMU-'+LOCK['editor_source']['commit']+'/src/Web/Shared/'
    with tarfile.open(source) as archive:
        for member in archive:
            if member.name=='OpenMU-'+LOCK['editor_source']['commit']+'/LICENSE':
                with archive.extractfile(member) as original,(directory/'OPENMU-LICENSE.txt').open('wb') as output: shutil.copyfileobj(original,output)
            if not member.name.startswith(prefix) or not member.isfile(): continue
            relative=Path(member.name[len(prefix):])
            if relative.is_absolute() or '..' in relative.parts: raise ValueError('Invalid source member.')
            target=shared/relative;target.parent.mkdir(parents=True,exist_ok=True)
            with archive.extractfile(member) as original,target.open('wb') as output: shutil.copyfileobj(original,output)
    run([sys.executable,ROOT/'server/editor/patch.py',shared])
    shutil.copyfile(ROOT/'server/editor/Dockerfile',directory/'Dockerfile')
    shutil.copyfile(ROOT/'LICENSE',directory/'MU-LAN-LICENSE.txt')
    for name in ('Tests.csproj','PlacementTests.cs'):
        shutil.copyfile(ROOT/'server/editor'/name,directory/name)
    (directory/'.ready').write_text('1\n')
