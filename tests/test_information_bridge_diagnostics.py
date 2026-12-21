"""Regression tests for the new noncanonical source -> ChatGPT diagnostic scope."""
from __future__ import annotations
import json
import tempfile
import unittest
from pathlib import Path
from levels.bridge_checks import check_catalog, check_network
from levelupdiag_core.chain_stages import chain_stages
from levelupdiag_core.manifest import load_manifest, resolve_selection

ROOT=Path(__file__).resolve().parents[1]

class Report:
    def __init__(self):self.findings=[]
    def add(self, finding_id, verdict, category, message, **kw):
        self.findings.append({'id':finding_id,'verdict':verdict,'message':message,'evidence':kw.get('evidence')})

class InformationBridgeTests(unittest.TestCase):
    def test_bridge_scope_is_not_canonical_authoring(self):
        manifest=load_manifest(ROOT)
        complete={x['id'] for x in resolve_selection(manifest,'complet')}
        self.assertTrue({f'B{n}' for n in range(20,27)}<=complete)
        self.assertTrue({'D13','D17','D18'}.isdisjoint(complete))
        legacy={x['id'] for x in resolve_selection(manifest,'chaine')}
        self.assertIn('D13',legacy)

    def test_offline_bridge_campaign_excludes_live_qualification(self):
        manifest=load_manifest(ROOT)
        local={x['id'] for x in resolve_selection(manifest,'pont-local')}
        full={x['id'] for x in resolve_selection(manifest,'pont')}
        self.assertTrue({f'B{n}' for n in range(20,26)}<=local)
        self.assertNotIn('B26',local)
        self.assertIn('B26',full)

    def test_bridge_stage_truth_no_build_claim(self):
        records=[{'level_id':'B20','findings':[{'id':'daat.bridge.catalog','verdict':'PASS'}]},
                 {'level_id':'B21','findings':[{'id':'daat.bridge.route_default_denies_medium','verdict':'PASS'},
                                            {'id':'daat.bridge.route_default_denies_philpapers','verdict':'PASS'}]},
                 {'level_id':'B26','findings':[{'id':'daat.bridge.live_provider_qualification','verdict':'BLOCKED'}]}]
        stages=chain_stages(records)
        self.assertEqual(len(stages),6)
        self.assertEqual(stages[-1]['status'],'BLOCKED')
        self.assertTrue(all(s['published'] is False and s['activated'] is False for s in stages))
        self.assertNotIn('Construction Kristal',str(stages))

    def test_b20_rejects_wrong_catalogue_counts(self):
        with tempfile.TemporaryDirectory() as temp:
            root=Path(temp)
            path=root/'src/daat/resources/data/platform-access-registry.v1.json'
            path.parent.mkdir(parents=True)
            path.write_text(json.dumps({'schema':'koa.daat.platform-access-registry.v1',
                                         'platforms':[],'families':[]}),encoding='utf-8')
            report=Report();check_catalog({'_target_root':str(root)},report)
            status={f['id']:f['verdict'] for f in report.findings}
            self.assertEqual(status['daat.bridge.catalog'],'FAIL')
            self.assertEqual(status['daat.bridge.modules'],'BLOCKED')

    def test_live_provider_gate_never_infers_approval_from_test_files(self):
        # No provider credentials or live HTTP calls are executed in these tests.
        from levels.bridge_checks import check_network
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp)
            (root/'tests').mkdir()
            for name in ('test_bridge.py','test_information_bridge.py','test_platform_access_registry.py'):
                (root/'tests'/name).write_text('pass\n',encoding='utf-8')
            report=Report();check_network({'_target_root':str(root)},report)
            status={f['id']:f['verdict'] for f in report.findings}
            self.assertEqual(status['daat.bridge.live_provider_qualification'],'BLOCKED')
            self.assertEqual(status['daat.bridge.test_suites_declared'],'PASS')

if __name__=='__main__':unittest.main()
