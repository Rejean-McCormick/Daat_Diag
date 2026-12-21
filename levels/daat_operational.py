"""Distribution, host security, observability and real-world qualification gaps."""
from __future__ import annotations
import os
import sys
from pathlib import Path
from .daat_common import checked_path, ReadError

def run(cfg,report):
    tool=Path(cfg['_tool_root']);root=Path(cfg['_target_root'])
    report.add('daat.ops.offline','WARN','safety',
               'Diagnostic worker/test process is NOT an OS security sandbox. OS firewall/container isolation '
               'and host risk acceptance are required for untrusted code; no claim of prevented outbound network access.')
    files={'privacy':'SECURITY.md','licenses':'LICENSE-POLICY.md','third_party':'THIRD-PARTY-REFERENCES.md',
           'deploy':'README_FR.md'}
    for role,rel in files.items():
        try:checked_path(root,rel,limit=500_000);good=True
        except (OSError,ReadError):good=False
        report.add('daat.ops.docs.'+role,'PASS' if good else 'WARN','distribution',
                   f'Local DaAT documentation {rel}: '+('present' if good else 'missing'))
    report.add('daat.ops.windows_host','PASS' if os.name=='nt' else 'WARN','distribution',
               'Running on Windows.' if os.name=='nt' else 'Non-Windows host cannot prove Windows packaged launcher reliability.')
    from levelupdiag_core.qualification import evaluate
    proof=evaluate(cfg)
    distro=proof.get('software_distribution',('BLOCKED',))[0]=='PASS'
    load=proof.get('load_recovery',('BLOCKED',))[0]=='PASS'
    host=proof.get('konfid_host',('BLOCKED',))[0]=='PASS'
    report.add('daat.ops.installer','PASS' if distro else 'BLOCKED','distribution',
               'Owner-signed, version-pinned install/rollback fixture evidence verified (not executed here).' if distro else
               'No independently tested signed application installers and rollback evidence supplied.')
    report.add('daat.ops.multi_tenant_host','PASS' if host and load else 'BLOCKED','production',
               'Pinned owner-signed host and recovery fixture evidence verified (not live deployment).' if host and load else
               'Actual authenticated multi-tenant host, Konfid PEP, kOA audit and recovery not qualified.')
    report.add('daat.ops.load','PASS' if load else 'BLOCKED','production',
               'Owner-signed exact load and recovery fixtures verified (not measured by diagnostic).' if load else
               'No approved million-record, memory, interruption/retry or long-running throughput evidence supplied.')
