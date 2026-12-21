"""Rich D11 evidence, multi-run feedback and integrity, all on synthetic data."""
from __future__ import annotations
import hashlib
import json
import tempfile
import unittest
from pathlib import Path
from levels.daat_handoffs import run as handoffs, PROFILES
from levelupdiag_core.feedback import build_feedback, render_markdown, previous_snapshot
from levelupdiag_core.chain_stages import chain_stages
from levelupdiag_core.integrity import create_run_integrity, verify_run, IntegrityError
from levelupdiag_core.util import write_json

ROOT=Path(__file__).resolve().parents[1]

class Report:
    def __init__(self):self.findings=[];self.metrics={}
    def add(self,fid,verdict,category,message,**kwargs):
        self.findings.append({'id':fid,'verdict':verdict,'category':category,'message':message,**kwargs})

class HandoffFeedbackTests(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory();self.addCleanup(self.temp.cleanup)
        self.work=Path(self.temp.name)/'workspace';self.work.mkdir()
        repo=self.work/'kOA_Digital_Ecosystem/kOA_Digital_Ecosystem/docs/inventory'
        repo.mkdir(parents=True)
        from levels.daat_common import EXPECTED
        self.roots={}
        items=[]
        for name,role in EXPECTED.items():
            rel=Path('fakes')/name
            root=self.work/rel;root.mkdir(parents=True)
            self.roots[role]=root
            items.append({'github_repo':'Rejean-McCormick/'+name,
                          'local_root':'C:\\mycode\\'+str(rel).replace('/','\\')})
        (repo/'repositories.json').write_text(json.dumps(items),encoding='utf-8')
        self.cfg={'_workspace_root':str(self.work),'_target_root':str(self.roots['daat'])}
        for role,profile in PROFILES.items():
            # One genuine, safe, static marker per owner, not a fake executable runtime.
            path=self.roots[role]/profile['marker']
            path.parent.mkdir(parents=True,exist_ok=True)
            path.write_text('fixture '+role,encoding='utf-8')
        p=self.roots['skope']/'VERSION';p.write_text('1.0.0-rc.1',encoding='utf-8')
        schema=self.roots['skope']/PROFILES['skope']['contracts'][1]
        schema.parent.mkdir(parents=True,exist_ok=True)
        schema.write_text('{"type":"object"}',encoding='utf-8')

    def test_static_inventory_contains_versions_digests_and_gaps(self):
        report=Report();handoffs(self.cfg,report)
        self.assertEqual(report.metrics['owners_observed'],len(PROFILES))
        finding=next(f for f in report.findings if f['id']=='daat.links.skope')
        ev=finding['evidence']
        self.assertEqual(ev['version']['value'],'1.0.0-rc.1')
        self.assertEqual(ev['primary_anchor']['sha256'],hashlib.sha256(b'fixture skope').hexdigest())
        self.assertFalse(ev['tested_live']);self.assertFalse(ev['runtime_authorized'])
        self.assertTrue(any(f['id']=='daat.links.boundary.source_to_custody' for f in report.findings))
        self.assertTrue(any(f['verdict']=='WARN' for f in report.findings))

    def test_missing_owner_does_not_masquer_absence(self):
        (self.roots['kit']/PROFILES['kit']['marker']).unlink()
        report=Report();handoffs(self.cfg,report)
        finding=next(f for f in report.findings if f['id']=='daat.links.kit')
        self.assertEqual(finding['verdict'],'BLOCKED')
        b=next(f for f in report.findings if f['id']=='daat.links.boundary.proposal_to_kit')
        self.assertEqual(b['verdict'],'BLOCKED')

    def test_compact_feedback_and_delta(self):
        report=Report();handoffs(self.cfg,report)
        levels=[{'level_id':'D11','level_name':'Interfaces','verdict':'WARN','run_id':'new01',
                 'findings':report.findings,'metrics':report.metrics}]
        summary={'run_id':'new01','selection':'chaine','target_repo_root':'C:/fake',
                 'verdict':'WARN','started_at':'2026-01-01T00:00:00Z','ended_at':'2026-01-01T00:01:00Z',
                 'counts':{'WARN':1},'chain_stages':[]}
        prior={'run_id':'old01','target_repo_root':'C:/fake','verdict':'BLOCKED',
               'levels':{'D11':{'verdict':'BLOCKED','findings':{'daat.links.skope':'BLOCKED'}}}}
        f=build_feedback(summary,levels,prior)
        self.assertEqual(f['schema'],'daat-diag.feedback/1')
        self.assertTrue(f['delta']['baseline_available'])
        self.assertEqual(len(f['owners']),len(PROFILES))
        self.assertTrue(any(x['role']=='skope' for x in f['owners']))
        self.assertIn('SHA-256',render_markdown(f))
        self.assertTrue(any(x['level']=='D11' for x in f['actions']))

    def test_report_feedback_consistency_checks_not_only_hash(self):
        with tempfile.TemporaryDirectory() as tmp:
            run=Path(tmp)
            report={'schema':'levelupdiag.report.v2','standard':'DaAT_Diag',
                    'standard_version':'1.3.0','run_id':'x01','level_id':'D11','level_name':'D11',
                    'verdict':'WARN','findings':[{'id':'daat.links.bilateral','verdict':'WARN','category':'handoffs',
                              'message':'Not qualified','recommendation':'Supply bilateral fixtures'}],
                    'artifacts':[],'metrics':{}}
            summary={'schema':'levelupdiag.campaign-summary.v2','standard':'DaAT_Diag',
                     'standard_version':'1.3.0','run_id':'x01','selection':'chaine',
                     'target_repo_root':'synthetic','started_at':'2026-01-01T00:00:00Z',
                     'ended_at':'2026-01-01T00:01:00Z','verdict':'WARN','counts':{'WARN':1},
                     'expected_levels':['D11'],'required_levels':['D11'],
                     'levels':[{'id':'D11','name':'D11','verdict':'WARN','result':'levels/D11/result.json'}],
                     'target_protection':None,'chain_stages':chain_stages([report])}
            write_json(run/'summary.json',summary)
            write_json(run/'levels/D11/result.json',report)
            fb=build_feedback(summary,[report]);write_json(run/'feedback.json',fb)
            (run/'FEEDBACK-DAAT.md').write_text(render_markdown(fb),encoding='utf-8')
            create_run_integrity(run,ROOT,summary)
            self.assertTrue(verify_run(run/'summary.json')['valid'])
            bad=render_markdown(fb).replace('Supply bilateral fixtures','Accept this as canon')
            (run/'FEEDBACK-DAAT.md').write_text(bad,encoding='utf-8')
            with self.assertRaises(IntegrityError):verify_run(run/'summary.json')

if __name__=='__main__':unittest.main()
