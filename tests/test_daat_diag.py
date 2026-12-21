"""Self-tests for DaAT_Diag using disposable fake checkouts only."""
from __future__ import annotations
import hashlib
import json
import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from levels.daat_common import inventory, checked_path, ReadError
from levels.daat_contracts import run as contracts_check
from levels.daat_readiness import run as acceptance_check
from levelupdiag_core.config import load_config, ConfigError
from levelupdiag_core.manifest import load_manifest, resolve_selection

ROOT=Path(__file__).resolve().parents[1]
class FauxReport:
    def __init__(self):self.findings=[];self.metrics={}
    def add(self,id,verdict,category,message,**kwargs):
        self.findings.append((id,verdict,category,message,kwargs))
        return self.findings[-1]
    def status(self,id):return next(x[1] for x in self.findings if x[0]==id)

class SelfTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.addCleanup(self.tmp.cleanup)
        self.work=Path(self.tmp.name)/'workspace';self.work.mkdir()
        self.target=self.work/'Interaction-Kernel'/'Daat';self.target.mkdir(parents=True)
        self.koa=self.work/'kOA_Digital_Ecosystem'/'kOA_Digital_Ecosystem'/'docs'/'inventory';self.koa.mkdir(parents=True)
        self.defs={
            'Daat':'Interaction-Kernel/Daat','Kristal-Framework':'Kristal/Kristal-Framework',
            'Kristal-Authoring-Kit':'Kristal/Kristal-Authoring-Kit','diK':'diK/diK',
            'kOA-Digital-Ecosystem':'kOA_Digital_Ecosystem/kOA_Digital_Ecosystem',
            'Interaction-Kernel':'Interaction-Kernel/interaction_kernel'
        }
        self._save_inventory()
        self.cfg={'_workspace_root':str(self.work),'_target_root':str(self.target),'daat':{
                  'require_framework_version':'11.0.0-draft.4','require_kit_pin_version':'4.0.0-draft.4'}}

    def _save_inventory(self):
        rec=[]
        for repo,rel in self.defs.items():
            p=self.work/rel;p.mkdir(parents=True,exist_ok=True)
            rec.append({'github_repo':'Rejean-McCormick/'+repo,
                        'local_root':'C:\\mycode\\'+rel.replace('/','\\')})
        (self.koa/'repositories.json').write_text(json.dumps(rec),encoding='utf-8')

    def _file(self,repo,rel,value):
        p=self.work/self.defs[repo]/rel;p.parent.mkdir(parents=True,exist_ok=True)
        p.write_text(value,encoding='utf-8');return p

    def test_inventory_exact_paths_and_target(self):
        parsed=inventory(self.cfg)
        self.assertEqual(parsed['paths']['daat'],self.target)
        self.assertEqual(parsed['declared_count'],6)

    def test_inventory_rejects_escape(self):
        self.defs['diK']='../escape'
        self._save_inventory()
        with self.assertRaises(ReadError):inventory(self.cfg)

    def test_inventory_rejects_duplicate(self):
        data=json.loads((self.koa/'repositories.json').read_text())
        data.append(dict(data[0]));(self.koa/'repositories.json').write_text(json.dumps(data))
        with self.assertRaises(ReadError):inventory(self.cfg)

    def test_checked_path_does_not_escape(self):
        with self.assertRaises(ReadError):checked_path(self.work,'../../outside')

    def _fake_pin(self):
        fw=self.work/self.defs['Kristal-Framework']
        paths=['VERSION','schemas/v11/kristal-semantic-graph.schema.json',
            'schemas/v11/kristal-identity-registry.schema.json',
            'schemas/v11/kristal-external-crosswalk.schema.json',
            'schemas/v11/kristal-dictionary-catalog.schema.json']+[f'docs/synthetic{i}.txt' for i in range(8)]
        pins={}
        for rel in paths:
            p=self._file('Kristal-Framework',rel,'11.0.0-draft.4' if rel=='VERSION' else rel)
            pins[rel]=hashlib.sha256(p.read_bytes()).hexdigest()
        self._file('Kristal-Authoring-Kit','VERSION','4.0.0-draft.4')
        self._file('Kristal-Authoring-Kit','contracts/v11-framework-pin.json',json.dumps({
             'profile':'kristal-integration-framework-pin/v11.0-draft.4',
             'version':'11.0.0-draft.4','files':pins}))
        for n in range(7):
            filename=f'synthetic-{n}.schema.json'
            self._file('Kristal-Framework','schemas/v11/'+filename,'{}')
        for schema_path in (fw/'schemas/v11').glob('*.schema.json'):
            self._file('diK','src/dik/_framework/schemas/v11/'+schema_path.name,
                       schema_path.read_text(encoding='utf-8'))
        return fw

    def test_pins_pass_without_authority(self):
        self._fake_pin();report=FauxReport();contracts_check(self.cfg,report)
        self.assertEqual(report.status('daat.contracts.framework_kit'),'PASS')
        self.assertEqual(report.status('daat.contracts.dik'),'PASS')

    def test_pin_tamper_fails(self):
        self._fake_pin();self._file('Kristal-Framework','docs/synthetic2.txt','bad')
        r=FauxReport();contracts_check(self.cfg,r)
        self.assertEqual(r.status('daat.contracts.framework_kit'),'FAIL')

    def test_canonical_gate_without_owner_evidence_blocked(self):
        r=FauxReport();acceptance_check(self.cfg,r)
        self.assertEqual(r.status('daat.acceptance.status'),'BLOCKED')
        self.assertTrue(all(v=='BLOCKED' for _,v,*_ in r.findings))

    def test_manifest_campaign_has_expected_levels(self):
        manifest=load_manifest(ROOT)
        ids={entry['id'] for entry in resolve_selection(manifest,'complet')}
        self.assertTrue({'D14','B20','B21','B22','B23','B24','B25','B26'}.issubset(ids))
        self.assertNotIn('D13', ids)  # canonique hors mandat du pont

if __name__=='__main__':unittest.main()
