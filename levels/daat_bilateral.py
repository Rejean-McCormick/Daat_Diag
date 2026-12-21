"""Check declared producer/consumer source anchors and give actionable test gaps."""
from __future__ import annotations
from pathlib import Path
from .daat_common import inventory, checked_path, ReadError

HOPS = (
    ('Skope / EncyK → Médiathèque', 'skope', 'encyk/00_system/contracts/source-evidence-handoff/2.0.0/schema.json',
     'mediatheque', 'tests/python/test_encyk_handoff_service.py'),
    ('DaAT → Interaction Kernel', 'daat', 'src/daat/resources/contracts/owners/ik/kristal.lock.json',
     'ik', 'contracts/profiles/index.json'),
    ('DaAT → Kristal Authoring Kit', 'daat','contracts/daat/kristal-review-handoff.prototype.schema.json',
     'kit','tools/kristal.py'),
    ('diK → Kit reviewed crosswalk', 'dik','spec/diK-1.0/AGENTS.md',
     'kit','tools/kristal.py'),
)

def run(cfg,report):
    try: paths=inventory(cfg)['paths']
    except (ReadError,OSError,ValueError):
        report.add('daat.bilateral.inventory','BLOCKED','bilateral','C0 owner inventory unavailable.');return
    from levelupdiag_core.qualification import evaluate
    proof=evaluate(cfg)
    gate_names=('custody_authorization','ik_generic_ingress','kit_receiver','framework_dik_draft')
    for idx,(label,prod,pfile,cons,cfile) in enumerate(HOPS,1):
        roots=(paths.get(prod),paths.get(cons))
        usable=True;observed=[]
        for root,rel in zip(roots,(pfile,cfile)):
            try:
                if root is None:raise ReadError('repo not mapped')
                checked_path(root,rel,limit=5_000_000)
                observed.append(rel)
            except (ReadError,OSError):usable=False
        report.add(f'daat.bilateral.hop_{idx:02d}.markers', 'PASS' if usable else 'BLOCKED', 'bilateral',
                   f'{label}: source anchors '+('present' if usable else 'missing')+' (not protocol conformance).',
                   evidence={'paths':observed})
        signed=proof.get(gate_names[idx-1],('BLOCKED',))[0]=='PASS'
        report.add(f'daat.bilateral.hop_{idx:02d}.actual', 'PASS' if signed else 'BLOCKED', 'bilateral',
                   f'{label}: '+('exact owner-signed positive and negative fixtures verified, not executed by the diagnostic.'
                                  if signed else 'no qualified real producer/consumer positive AND negative fixture evidence.'),
                   recommendation='Have owners supply exact bilateral fixture artifacts and signed qualification record.' if not signed else None)
