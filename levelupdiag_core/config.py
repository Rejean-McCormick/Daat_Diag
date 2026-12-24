"""Standalone Daat_Diag configuration. No Orgo DB, network or target mutation."""
from __future__ import annotations
import copy
import os
from pathlib import Path
from .util import read_json

class ConfigError(RuntimeError):
    pass

def _merge(a,b):
    result=copy.deepcopy(a)
    for key,val in b.items():
        if isinstance(val,dict) and isinstance(result.get(key),dict):
            result[key]=_merge(result[key],val)
        else:result[key]=copy.deepcopy(val)
    return result

def load_config(tool_root:Path,target_override=None):
    tool=Path(tool_root).resolve()
    path=tool/'levelupdiag.config.json'
    if not path.is_file():raise ConfigError('Missing Daat_Diag configuration')
    cfg=read_json(path)
    if cfg.get('schema')!='levelupdiag.config.v2':raise ConfigError('Unsupported config schema')
    local=tool/'levelupdiag.config.local.json'
    if local.exists():cfg=_merge(cfg,read_json(local))
    target_value=target_override or os.environ.get('DAAT_DIAG_TARGET') or cfg.get('target_repo_root')
    if not target_value:raise ConfigError('Daat checkout path is required')
    target=Path(target_value).expanduser()
    if not target.is_absolute():target=(Path.cwd() if target_override else tool)/target
    target=target.resolve()
    if not target.is_dir():raise ConfigError(f'Daat target does not exist: {target}')
    if target.is_relative_to(tool) or tool.is_relative_to(target):
        raise ConfigError('Daat_Diag must be separate from the target checkout')
    # Defaults to a real Windows C:\mycode layout; tests may use an explicit workspace override.
    work_value=os.environ.get('DAAT_DIAG_WORKSPACE') or cfg.get('workspace_root') or str(target.parent.parent)
    workspace=Path(work_value).expanduser().resolve()
    if not workspace.is_dir():raise ConfigError(f'Workspace directory does not exist: {workspace}')
    if not target.is_relative_to(workspace):raise ConfigError('Daat checkout must be contained in workspace_root')
    control=Path(cfg.get('control_dir','.daat_diag'))
    if control.is_absolute() or any(x in ('.','..') for x in control.parts):
        raise ConfigError('control_dir must be a safe relative path')
    cr=(tool/control).resolve()
    if not cr.is_relative_to(tool) or cr==tool:raise ConfigError('control_dir escapes tool root')
    cfg['_tool_root']=str(tool);cfg['_target_root']=str(target)
    cfg['_workspace_root']=str(workspace);cfg['_control_root']=str(cr)
    return cfg
