from __future__ import annotations
from pathlib import Path
from .daat_common import inventory,CORE,DEPENDENCIES,EXPECTED,ReadError

def run(cfg,report):
    try: inv=inventory(cfg)
    except (OSError,ValueError) as exc:
        report.add('daat.c0.inventory','BLOCKED','inventory',
                   'Cannot read/validate the exact C0 repository inventory.',
                   evidence=type(exc).__name__,recommendation='Use the real kOA checkout under C:\\mycode; inspect inventory path.');return
    paths=inv['paths']; expected_target=Path(cfg['_target_root']).resolve()
    report.add('daat.c0.inventory','PASS','inventory',f'{inv["declared_count"]} registered DaAT-chain paths read from C0 inventory.',
               evidence={'sha256':inv['sha256'],'path':inv['relative_path'], 'meaning':'location_hints_only'})
    mismatched='daat' not in paths or paths['daat'].resolve()!=expected_target
    report.add('daat.c0.target_identity','BLOCKED' if mismatched else 'PASS','inventory',
               'Selected DaAT checkout matches exact C0 declared location.' if not mismatched else
               'Selected checkout differs from official C0 DaAT path.',
               evidence={'declared':str(paths.get('daat')),'selected':str(expected_target)})
    for role in CORE+DEPENDENCIES+('mediatheque_blank','manager'):
        path=paths.get(role)
        missing=path is None or not path.is_dir()
        required=role in CORE
        report.add(f'daat.c0.repo.{role}',('BLOCKED' if required else 'WARN') if missing else 'PASS',
                   'inventory',f'{role}: '+('missing/undeclared' if missing else 'checkout directory present'),
                   evidence={'declared':str(path) if path else None,'verified_role':False,'authority_granted':False})
    report.metrics.update({'declared_repositories':len(paths),'observed_repositories':sum(p.is_dir() for p in paths.values())})
