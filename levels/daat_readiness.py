"""Dynamic, owner-signed, exact-input qualification checks (not release authorization)."""
from __future__ import annotations
from levelupdiag_core.qualification import evaluate, GATES

def run(cfg, report):
    results = evaluate(cfg)
    passes = 0
    for gate, spec in GATES.items():
        state, message, detail = results[gate]
        if state == 'PASS': passes += 1
        report.add('daat.acceptance.' + gate, state, 'owner-qualification',
                   spec['purpose'] + ': ' + message,
                   evidence=detail,
                   recommendation='Obtain signed bilateral owner evidence for the exact versions and both test directions.' if state != 'PASS' else None)
    report.metrics['qualification_evidence_verified'] = passes
    report.metrics['qualification_gates_total'] = len(GATES)
    status = 'PASS' if passes == len(GATES) else ('FAIL' if any(x[0]=='FAIL' for x in results.values()) else 'BLOCKED')
    report.add('daat.acceptance.status', status, 'owner-qualification',
               'All signed gate evidence verified (does NOT itself authorize publication).' if status == 'PASS'
               else 'Owner-qualified chain is not proven. Static checks never override these gates.')
