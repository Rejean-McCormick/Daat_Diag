from __future__ import annotations
import hashlib
from pathlib import Path
from .daat_common import inventory, text,checked_path,parse_json,sha_file,ReadError

PIN_PROFILE='kristal-integration-framework-pin/v11.0-draft.4'

def run(cfg,report):
    try: paths=inventory(cfg)['paths']
    except (OSError,ValueError) as exc:
        report.add('daat.contracts.locations','BLOCKED','contracts',f'Cannot access registered owners: {type(exc).__name__}');return
    fw,kit,dik=[paths.get(x) for x in ('framework','kit','dik')]
    if not fw or not kit or not fw.is_dir() or not kit.is_dir():
        report.add('daat.contracts.owner_paths','BLOCKED','contracts','Framework and Kit checkouts are required.');return
    try:
        framework_version=text(fw,'VERSION',limit=256).strip()
        kit_version=text(kit,'VERSION',limit=256).strip()
        profile=parse_json(kit,'contracts/v11-framework-pin.json')
        files=profile.get('files',{})
        if (framework_version!=cfg.get('daat',{}).get('require_framework_version') or
            kit_version!=cfg.get('daat',{}).get('require_kit_pin_version') or
            profile.get('profile')!=PIN_PROFILE or profile.get('version')!=framework_version or
            not isinstance(files,dict) or len(files)<13):
            report.add('daat.contracts.framework_kit','BLOCKED','contracts',
                       'Framework/Kit declared versions or pin profile are not the qualified baseline.',
                       evidence={'framework':framework_version,'kit':kit_version,'pin_profile':profile.get('profile')});return
        required={'VERSION','schemas/v11/kristal-semantic-graph.schema.json','schemas/v11/kristal-identity-registry.schema.json',
                  'schemas/v11/kristal-external-crosswalk.schema.json','schemas/v11/kristal-dictionary-catalog.schema.json'}
        if not required.issubset(files):raise ReadError('Critical Framework semantic schemas missing from Kit pin')
        drift=[]
        for rel,sha in sorted(files.items()):
            if not isinstance(sha,str) or len(sha)!=64 or any(x not in '0123456789abcdef' for x in sha):
                raise ReadError('Invalid SHA-256 entry in Kit pin')
            try: observed=sha_file(checked_path(fw,rel,limit=4_000_000))
            except (OSError,ReadError):observed=None
            if observed!=sha:drift.append(rel)
        report.add('daat.contracts.framework_kit','FAIL' if drift else 'PASS','contracts',
                   'Kit pin comparison: '+('file mismatches detected' if drift else 'exact local byte agreement'),
                   evidence={'framework':framework_version,'kit':kit_version,'files_checked':len(files),'drift':drift},
                   recommendation='Do not weaken Kit pins; use the exact owner revision.' if drift else None)
    except (ValueError,OSError,KeyError,TypeError) as exc:
        report.add('daat.contracts.framework_kit','BLOCKED','contracts',
                   'Framework/Kit contract pin unreadable or invalid.',evidence=type(exc).__name__);return
    if not dik or not dik.is_dir():
        report.add('daat.contracts.dik','BLOCKED','contracts','diK checkout missing');return
    try:
        left=fw/'schemas'/'v11';right=dik/'src'/'dik'/'_framework'/'schemas'/'v11'
        # Validate directories before enumerating, preventing symlink traversal.
        if left.is_symlink() or right.is_symlink():raise ReadError('schema dir symlink')
        originals={p.name for p in left.glob('*.schema.json') if p.is_file() and not p.is_symlink()}
        mirrors={p.name for p in right.glob('*.schema.json') if p.is_file() and not p.is_symlink()}
        if originals!=mirrors or len(originals)!=11:raise ReadError('11-schema set differs')
        drift=[]
        for n in sorted(originals):
            if sha_file(checked_path(fw,'schemas/v11/'+n))!=sha_file(checked_path(dik,'src/dik/_framework/schemas/v11/'+n)):
                drift.append(n)
        report.add('daat.contracts.dik','FAIL' if drift else 'PASS','contracts',
                   'diK vendored schema parity checked (byte equality, not functional qualification).',
                   evidence={'schemas_checked':len(originals),'drift':drift,'draft_compatibility':'UNQUALIFIED'})
    except (ValueError,OSError) as exc:
        report.add('daat.contracts.dik','BLOCKED','contracts','Unable to verify 11 diK Framework v11 schemas.',
                   evidence=type(exc).__name__)
    report.add('daat.contracts.semantic_authority','WARN','contracts',
               'Even exact digest agreement never grants KQ/KP/KA/KS minting, review or publication authority.')
