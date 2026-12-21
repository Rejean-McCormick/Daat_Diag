"""Offline IK v6 pin verification. No claim of a generic DaAT ingress grant."""
from __future__ import annotations
from pathlib import Path
from .daat_common import checked_path,parse_json,sha_file,inventory,ReadError

def run(cfg,report):
    target=Path(cfg['_target_root'])
    root=target/'contracts'/'owners'/'ik'
    try:
        meta=parse_json(root,'SHA256SUMS.json',limit=200_000)
        pins=meta.get('files')
        if not isinstance(pins,dict) or len(pins)<9:raise ReadError('Owner pins absent or truncated')
        drift=[]
        for rel,sha in sorted(pins.items()):
            if not isinstance(sha,str) or len(sha)!=64:raise ReadError('Invalid source pin')
            try:actual=sha_file(checked_path(root,rel,limit=4_000_000))
            except ReadError:actual=None
            if actual!=sha:drift.append(rel)
        report.add('daat.ik.pinned_contracts','FAIL' if drift else 'PASS','ik',
            'Bundled IK owner contract checksums verified locally.' if not drift else 'IK owner pinned file drift detected.',
            evidence={'checked':len(pins),'drift':drift,'scope':'local snapshot v6 only'})
        lock=parse_json(root,'kristal.lock.json')
        exact=(lock.get('version')=='6.0.0' and lock.get('format')=='kristal.consumer-lock/v2')
        report.add('daat.ik.v6_profile','PASS' if exact else 'BLOCKED','ik',
                   'DaaT inherited IK v6 lock remains separate from Framework v11.' if exact else 'Unknown IK lock version.',
                   evidence={'version':lock.get('version')})
        profile=parse_json(root,'profiles/kristal/kristal.build.request/2.0.0/profile.json')
        sources=profile.get('source_systems',[])
        bounded=(isinstance(sources,list) and all(isinstance(s,str) for s in sources) and
                 'daat' not in sources)
        report.add('daat.ik.external_sender','PASS' if bounded else 'WARN','ik',
                   'Existing build profile does not grant generic external sender authority.',
                   evidence={'source_systems':sources,'requires_new_approved_ik_profile':True})
    except (ValueError,OSError,TypeError,KeyError) as exc:
        report.add('daat.ik.pinned_contracts','BLOCKED','ik','Could not verify bundled IK owner contracts.',
                   evidence=type(exc).__name__)
    try:
        owner=inventory(cfg)['paths'].get('ik')
        marker='contracts/profiles/index.json'
        found=owner is not None and (owner/marker).is_file()
        report.add('daat.ik.upstream_owner','PASS' if found else 'BLOCKED','ik',
                   'Live IK owner checkout exists for independent contract adoption.' if found else 'IK owner contracts missing.',
                   evidence={'repo_root':str(owner) if owner else None,'contract_path':marker})
    except (ValueError,OSError):
        report.add('daat.ik.upstream_owner','BLOCKED','ik','IK checkout inventory could not be inspected.')
