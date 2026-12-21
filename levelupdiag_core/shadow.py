"""Constrained disposable COPY of the target for voluntary active diagnostics.

Isolation of FILE WRITES from the source tree only. This is not a network,
CPU, memory or hostile-code sandbox; use only with trusted repository code.
"""
from __future__ import annotations
import os
import shutil
import stat
from pathlib import Path

SKIP={'.git','.hg','.svn','__pycache__','.pytest_cache','.mypy_cache','.tox','.venv','venv',
      'node_modules','dist','build','.daat_diag','coverage','.coverage','tmp','.cache'}
class ShadowError(ValueError):pass


def copy_target(root: Path, destination: Path, *, max_files=16000, max_bytes=250_000_000):
    root=Path(root).resolve(strict=True)
    destination=Path(destination).resolve()
    if destination.is_relative_to(root) or root.is_relative_to(destination):
        raise ShadowError('disposable workspace must be outside source tree')
    total=0;count=0
    destination.mkdir(parents=True, exist_ok=False)
    for parent, dirs, files in os.walk(root, topdown=True, followlinks=False):
        current=Path(parent)
        for d in list(dirs):
            p=current/d
            if d in SKIP:
                dirs.remove(d)
            elif p.is_symlink():
                raise ShadowError('refusing linked repository directory: '+d)
        relative=current.relative_to(root)
        dest=destination/relative
        dest.mkdir(parents=True,exist_ok=True)
        for name in files:
            item=current/name
            if item.is_symlink() or not item.is_file():
                raise ShadowError('linked/special repository source refused: '+name)
            info=item.stat()
            count+=1;total+=info.st_size
            if count>max_files or total>max_bytes or info.st_size>30_000_000:
                raise ShadowError('source clone exceeds bounded copy limits')
            shutil.copyfile(item,dest/name)
            # Do not carry filesystem authorization to a disposable copy.
            try:(dest/name).chmod(stat.S_IREAD|stat.S_IWRITE)
            except OSError:pass
    return {'files':count,'bytes':total,'source_unchanged_by_copy':True}

def snapshot_tree(root:Path, *, max_files=16000, max_bytes=250_000_000):
    """Small-repository integrity guard including UNTRACKED files.
    A changed file is flagged, never automatically restored or deleted.
    """
    import hashlib
    root=Path(root).resolve()
    snapshot={}; count=0; total=0
    for parent,dirs,files in os.walk(root,topdown=True,followlinks=False):
        here=Path(parent)
        for name in list(dirs):
            p=here/name
            if name in SKIP:dirs.remove(name)
            elif p.is_symlink():raise ShadowError('linked target directory invalidates write guard')
        for name in files:
            path=here/name
            rel=path.relative_to(root).as_posix()
            if path.is_symlink() or not path.is_file():raise ShadowError('linked/special target file: '+rel)
            count+=1;size=path.stat().st_size;total+=size
            if count>max_files or total>max_bytes:
                raise ShadowError('target exceeds write-guard bounds')
            h=hashlib.sha256()
            with path.open('rb') as f:
                for block in iter(lambda:f.read(65536),b''):h.update(block)
            snapshot[rel]=h.hexdigest()
    return snapshot
