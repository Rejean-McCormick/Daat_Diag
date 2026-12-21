"""Run DaAT CLI round-trip using throwaway synthetic records outside any owner checkout."""
from __future__ import annotations
import json
import sys
import tempfile
from pathlib import Path
from levelupdiag_core.commands import run_command
from levelupdiag_core.shadow import copy_target, ShadowError
from .daat_common import daat_env

def run(cfg,report):
    source=Path(cfg['_target_root'])
    with tempfile.TemporaryDirectory(prefix='daat-diag-fixture-') as tmp:
        base=Path(tmp)
        target=base/'shadow-checkout'
        try: info=copy_target(source,target)
        except (OSError,ShadowError) as exc:
            report.add('daat.fixture.shadow','BLOCKED','synthetic', 'Isolated copy unavailable.',evidence=str(exc));return
        report.add('daat.fixture.shadow','PASS','synthetic','Disposable source copy ready; no source-tree writes.',evidence=info)
        env=daat_env(target)
        (base/'sample.csv').write_text('id,label,amount\nexternal-1,synthetic-only,12\n',encoding='utf-8')
        preview=base/'preview.json';review=base/'review.json';decisions=base/'decisions.json';handoff=base/'handoff.json';audit=base/'audit.json'
        common=[sys.executable,'-B','-m','daat']
        commands=[
            ('prepare',common+['prepare-local','--root',str(base),'--source','sample.csv','--kind','dataset','--family','07',
                               '--tenant','daat-diag-synthetic','--actor','diag-local','--purpose','disposable isolated fixture',
                               '--license','self-generated-fixture','--rights-acknowledged','--out',str(preview)]),
            ('preview-verify',common+['verify-local-preview',str(preview)]),
        ]
        def execute(name,argv,expect_success=True):
            try:
                o=run_command(argv,cwd=target,timeout_seconds=90,capture_limit_kb=64,env=env,redact_output=True)
                good= (o['exit_code']==0 and not o['timed_out']) if expect_success else (o['exit_code'] not in (None,0) and not o['timed_out'])
                report.add('daat.fixture.'+name,'PASS' if good else 'FAIL','synthetic',
                           'Synthetic test: '+name+(' passed.' if good else ' failed.'),
                           evidence={'exit_code':o['exit_code'],'stdout_tail':o['stdout_tail'][-800:],
                                     'stderr_tail':o['stderr_tail'][-800:]})
                return good
            except (OSError,ValueError) as exc:
                report.add('daat.fixture.'+name,'INFRA_ERROR','synthetic',
                           'Cannot execute isolated CLI fixture.',evidence=type(exc).__name__)
                return False
        for name,cmd in commands:
            if not execute(name,cmd):return
        try:
            obj=json.loads(preview.read_text(encoding='utf-8'))
            candidates=obj.get('candidates',[])
            if not candidates:
                report.add('daat.fixture.candidates','FAIL','synthetic','Synthetic fixture yielded no review candidates.');return
            decisions.write_text(json.dumps([{'candidate_id':candidates[0]['candidate_id'],
                                               'decision':'submit_to_owner','reason':'Synthetic test evidence only'}]),encoding='utf-8')
        except (OSError,ValueError,TypeError,KeyError) as exc:
            report.add('daat.fixture.candidates','FAIL','synthetic','Cannot construct fixture review.',evidence=type(exc).__name__);return
        steps=[
            ('review',common+['prepare-review',str(preview),str(decisions),
                            '--reviewer','diag-fixture','--purpose','synthetic preview','--out',str(review)]),
            ('review-verify',common+['verify-review',str(review)]),
            ('handoff',common+['kristal-prepare-handoff','--preview',str(preview),'--review',str(review),'--out',str(handoff)]),
            ('handoff-verify',common+['kristal-verify-handoff','--handoff',str(handoff),
                                      '--preview',str(preview),'--review',str(review)]),
            ('chain-audit',common+['kristal-local-chain-audit','--preview',str(preview),
                                     '--review',str(review),'--handoff',str(handoff),'--out',str(audit)]),
        ]
        for name,cmd in steps:
            if not execute(name,cmd):return
        try:
            audit_obj=json.loads(audit.read_text(encoding='utf-8'))
            if (audit_obj.get('status') != 'local_chain_verified_not_owner_approved'
                    or audit_obj.get('canonical_kristal_created') is not False
                    or audit_obj.get('owner_admission') != 'not_qualified'):
                report.add('daat.fixture.audit_scope','FAIL','synthetic','Audit improperly claims owner qualification.');return
            report.add('daat.fixture.audit_scope','PASS','synthetic',
                       'Exact local preview/review/handoff audited; no Kit build or publication.',
                       evidence={'audit_sha256':audit_obj.get('audit_sha256')})
            packet=json.loads(handoff.read_text(encoding='utf-8'))
            if packet.get('owner_contract') is not None or packet.get('publication_authorized') is not False:
                report.add('daat.fixture.authority','FAIL','synthetic','Fixture improperly claims canonical authority.');return
            tampered=dict(packet);tampered['publication_authorized']=True
            bad=base/'tampered.json';bad.write_text(json.dumps(tampered),encoding='utf-8')
        except (ValueError,OSError,TypeError):
            report.add('daat.fixture.authority','FAIL','synthetic','Cannot inspect synthetic proposal.');return
        execute('tamper-rejection',common+['kristal-verify-handoff','--handoff',str(bad)],expect_success=False)
        report.add('daat.fixture.scope','WARN','qualification',
                   'Synthetic DaAT source -> review -> proposal only. No real Kit import or Kristal construction.')
