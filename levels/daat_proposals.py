"""Check native Daat proposal shapes without executing or mutating owners."""
from __future__ import annotations
from pathlib import Path
from .daat_common import parse_json,text,ReadError

def run(cfg,report):
    target=Path(cfg['_target_root'])
    try:
        schema=parse_json(target,'contracts/daat/kristal-review-handoff.prototype.schema.json')
        props=schema.get('properties',{})
        required=schema.get('required',[])
        criteria={'handoff_sha256','source','preview_sha256','review_sha256',
                  'prohibited_effects','owner_contract','owner_approval','publication_authorized'}
        good=(isinstance(props,dict) and isinstance(required,list) and criteria.issubset(props)
              and criteria.issubset(set(required)) and schema.get('additionalProperties') is False
              and props.get('publication_authorized',{}).get('const') is False
              and props.get('owner_contract',{}).get('type')=='null')
        report.add('daat.proposals.handoff_schema','PASS' if good else 'BLOCKED','proposals',
                   'Noncanonical Daat proposal schema exists with explicit authority controls.',
                   evidence={'format':'daat.kristal-review-handoff/0.1.0-prototype','required_fields_found':sorted(criteria&set(props))})
    except (ReadError,OSError,TypeError,ValueError):
        report.add('daat.proposals.handoff_schema','BLOCKED','proposals','Prototype transfer schema unreadable.')
    parts={'prep':'src/daat/verification.py','review':'src/daat/review.py',
           'handoff':'src/daat/kristal_chain.py','owner_hints':'src/daat/owner_inventory.py',
           'candidate':'src/daat/candidates.py', 'audit':'src/daat/chain_audit.py'}
    for role,rel in parts.items():
        good=(target/rel).is_file()
        report.add(f'daat.proposals.code.{role}','PASS' if good else 'BLOCKED','proposals',
                   f'{rel}: {"available for testing" if good else "missing"}.')
    report.add('daat.proposals.not_canonical','WARN','proposals',
               'Prepared reviews, digests and hashes are not cryptographic identity, owner approval, semantic truth or Kit import.')
