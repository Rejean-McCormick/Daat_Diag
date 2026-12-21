"""Regression tests for Arketype metadata and inert fixture classification."""
from __future__ import annotations
import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from levels import daat_semantics, n06_security_hygiene

class Report:
    def __init__(self):self.items={};self.metrics={}
    def add(self,ident,verdict,category,message,**extra):
        self.items[ident]=(verdict,extra)

class FixTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.addCleanup(self.tmp.cleanup)
        self.base=Path(self.tmp.name);self.target=self.base/'Daat';self.target.mkdir()
        (self.target/'tests').mkdir()
        self.ark=self.base/'Arketype';(self.ark/'archetypes').mkdir(parents=True)
        (self.target/'contracts/daat').mkdir(parents=True)
        (self.target/'contracts/daat/kristal-review-handoff.prototype.schema.json').write_text('{}')
        self.cfg={'_target_root':str(self.target),'scan':{'max_security_files':100}}

    def test_n06_treats_only_exact_synthetic_literal_as_fixture(self):
        path=self.target/'tests/test_onramp_git.py'
        path.write_text('def x():\n    value = repo / "secrets.txt"\n    value.write_text("-----BEGIN PRIVATE KEY-----\\nFAKE\\n")\n',encoding='utf-8')
        r=Report();n06_security_hygiene.run(self.cfg,r)
        self.assertEqual(r.items['security.secret_patterns.review'][0],'PASS')
        self.assertEqual(r.metrics['synthetic_fixture_hits'],1)
        path.write_text(path.read_text(encoding='utf-8')+'\n"-----BEGIN PRIVATE KEY-----\nREAL\n"',encoding='utf-8')
        r=Report();n06_security_hygiene.run(self.cfg,r)
        self.assertEqual(r.items['security.secret_patterns.review'][0],'WARN')

    def test_d17_reads_json_descriptors_and_rejects_duplicate(self):
        for i in range(1,20):
            p=self.ark/'archetypes'/f'arch-{i:02}.json'
            p.write_text(json.dumps({'id':f'ARK-{i:02}','slug':f'arch-{i:02}',
                                     'kind':'open_archetype_not_standard',
                                     'canonical_claims_in_template':False,
                                     'contract_status':'not_defined'}))
        with patch.object(daat_semantics,'inventory',return_value={'paths':{'arketype':self.ark}}), \
             patch('levelupdiag_core.qualification.evaluate',return_value={}):
            r=Report();daat_semantics.run(self.cfg,r)
            self.assertEqual(r.items['daat.semantic.arketype_design'][0],'PASS')
            p=self.ark/'archetypes/arch-19.json'
            item=json.loads(p.read_text());item['id']='ARK-01';p.write_text(json.dumps(item))
            r=Report();daat_semantics.run(self.cfg,r)
            self.assertEqual(r.items['daat.semantic.arketype_design'][0],'WARN')

if __name__=='__main__':unittest.main()
