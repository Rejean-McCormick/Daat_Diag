from __future__ import annotations
import re
from pathlib import Path
from .daat_common import checked_path, text, ReadError

NECESSARY = ('__init__.py','cli.py','contracts.py','mapping.py','source.py','registry.py',
 'pipeline.py','review.py','verification.py','kristal_chain.py','owner_inventory.py',
 'candidates.py','chain_audit.py','konfid_port.py','external.py')

def run(cfg,report):
    root=Path(cfg['_target_root'])
    missing=[rel for rel in NECESSARY if not (root/'src'/'daat'/rel).is_file()]
    report.add('daat.code.present','BLOCKED' if missing else 'PASS','daat',
               'Source modules for legacy Daat local tools (separate from information bridge).' if not missing else 'Legacy source modules are absent.',
               evidence={'missing':missing,'present':len(NECESSARY)-len(missing)})
    if missing:return
    try:
        version=text(root,'src/daat/__init__.py',limit=20000)
        match=re.search(r'__version__\s*=\s*[\'\"]([^\'\"]+)',version)
        actual=match.group(1) if match else 'unknown'
        expected=cfg.get('daat',{}).get('expected_version','0.5.1')
        verdict='PASS' if actual==expected else 'WARN'
        report.add('daat.code.version',verdict,'daat',f'Daat source version is {actual}; expected reference {expected}.',
                   recommendation='Review the intended version and update diagnostics pins before asserting a newer release.' if verdict=='WARN' else None)
    except ReadError as e:
        report.add('daat.code.version','BLOCKED','daat',str(e))
    for area, rel in [('proposal_schema','contracts/daat/kristal-review-handoff.prototype.schema.json'),
                       ('review_tests','tests/test_kristal_chain.py'),('owner_schemas','contracts/owners/ik/SHA256SUMS.json')]:
        isfile=(root/rel).is_file()
        report.add(f'daat.code.{area}', 'PASS' if isfile else 'BLOCKED','daat',
                   f'{rel}: {"present" if isfile else "missing"} (presence does not certify behavior).')
    report.add('daat.code.production','WARN','scope','Information bridge is noncanonical; legacy Kit/IK/Konfid integrations are outside this bridge scope.')
