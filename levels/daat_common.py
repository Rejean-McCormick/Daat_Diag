"""Bounded, read-only interpretation of actual C0 source location hints.

Never treat a local path, checksum or unsigned receipt as authority. No network.
"""
from __future__ import annotations
import hashlib
import json
import os
from pathlib import Path, PureWindowsPath

EXPECTED = {
    'Daat': 'daat', 'Interaction-Kernel':'ik',
    'Kristal-Framework':'framework', 'Kristal-Authoring-Kit':'kit',
    'Kristalizer':'kristalizer','Arketype':'arketype','diK':'dik',
    'Skope':'skope','Mediatheque':'mediatheque','Mediatheque-blank':'mediatheque_blank',
    'Konfid':'konfid','Kristal-Integration-Pack':'integration_pack',
    'Kristal-Manager':'manager','kOA-Digital-Ecosystem':'koa'
}
CORE = ('daat','ik','framework','kit','kristalizer','arketype','dik','koa')
DEPENDENCIES=('skope','mediatheque','konfid','integration_pack')
C0_REL='kOA_Digital_Ecosystem/kOA_Digital_Ecosystem/docs/inventory/repositories.json'

class ReadError(ValueError):
    pass


def checked_path(root:Path,relative:str,*,limit:int=4_000_000)->Path:
    """Read exact files, refusing symlinks, traversal and oversized metadata."""
    root=root.resolve()
    rel=Path(relative)
    if not relative or rel.is_absolute() or any(x in ('..','.','') for x in rel.parts):
        raise ReadError('unsafe declared relative path')
    cursor=root
    for name in rel.parts:
        cursor=cursor/name
        if cursor.is_symlink():raise ReadError('linked owner path refused')
    if not cursor.resolve().is_relative_to(root) or not cursor.is_file():
        raise ReadError('source file missing or escapes its owner checkout')
    if cursor.stat().st_size>limit:raise ReadError('owner file exceeds byte limit')
    return cursor


def sha_file(path:Path)->str:
    h=hashlib.sha256()
    with path.open('rb') as stream:
        for blob in iter(lambda:stream.read(65536),b''):h.update(blob)
    return h.hexdigest()


def text(root:Path,rel:str,limit:int=100_000)->str:
    return checked_path(root,rel,limit=limit).read_text(encoding='utf-8-sig')


def parse_json(root:Path,rel:str,limit:int=1_000_000):
    return json.loads(text(root,rel,limit))


def inventory(cfg)->dict:
    """Resolve C0 paths under an *explicit* local workspace root; no arbitrary discovery."""
    work=Path(cfg['_workspace_root']).resolve()
    inv=checked_path(work,C0_REL,limit=1_000_000)
    contents=inv.read_bytes()
    raw=json.loads(contents.decode('utf-8-sig'))
    if not isinstance(raw,list) or len(raw)>200:raise ReadError('invalid C0 inventory shape')
    paths={}; evidence={}
    for item in raw:
        if not isinstance(item,dict):raise ReadError('C0 inventory contains non-object entry')
        repo=item.get('github_repo','')
        if not isinstance(repo,str) or not repo.startswith('Rejean-McCormick/'):continue
        name=repo.partition('/')[2]
        if name not in EXPECTED:continue
        role=EXPECTED[name]
        if role in paths:raise ReadError('duplicate C0 owner identity: '+name)
        loc=item.get('local_root')
        if not isinstance(loc,str):raise ReadError('C0 owner missing path: '+name)
        win=PureWindowsPath(loc)
        if (not win.is_absolute() or len(win.parts)<4 or
            win.parts[0].casefold()!='c:\\' or win.parts[1].casefold()!='mycode' or
            any(part in ('.','..','') for part in win.parts[2:])):
            raise ReadError('C0 owner location outside declared C:\\mycode: '+name)
        location=work/Path(*win.parts[2:])
        if not location.resolve().is_relative_to(work):raise ReadError('path escape in C0 inventory')
        cursor=work
        for part in Path(*win.parts[2:]).parts:
            cursor=cursor/part
            if cursor.is_symlink():raise ReadError('owner junction/link requires explicit review')
        paths[role]=location
        evidence[role]={'repo':repo,'declared_windows_path':loc,'exists':location.is_dir(),
                        'resolved_path':str(location),'source':'C0 path hint, not trusted admission'}
    return {'paths':paths,'evidence':evidence,'sha256':hashlib.sha256(contents).hexdigest(),
            'relative_path':C0_REL,'declared_count':len(paths)}


def roots(cfg):
    return inventory(cfg)['paths']


def daat_env(target:Path)->dict:
    env=os.environ.copy()
    env['PYTHONPATH']=str(target/'src')
    env['PYTHONDONTWRITEBYTECODE']='1'
    env['PYTHONNOUSERSITE']='1'
    env['PYTEST_DISABLE_PLUGIN_AUTOLOAD']='1'
    env['PYTEST_ADDOPTS']='-p no:cacheprovider'
    return env
