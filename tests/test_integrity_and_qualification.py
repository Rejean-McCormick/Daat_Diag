"""Security and report regression tests. No external provider/network required."""
from __future__ import annotations
import hashlib
import json
import tempfile
import unittest
from pathlib import Path
from levelupdiag_core.chain_stages import chain_stages
from levelupdiag_core.integrity import create_run_integrity, verify_run, IntegrityError
from levelupdiag_core.qualification import canonical_bytes, evaluate, GATES
from levelupdiag_core.shadow import copy_target, snapshot_tree, ShadowError
from levelupdiag_core.util import write_json
from levelupdiag_core.verdicts import campaign_verdict

ROOT = Path(__file__).resolve().parents[1]

class IntegrityTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.addCleanup(self.tmp.cleanup)
        self.base=Path(self.tmp.name)
        self.run=self.base/'runs'/'fake-01';self.run.mkdir(parents=True)
        self.levels=[]
        for lid,verdict in [('N00','PASS'),('D13','BLOCKED')]:
            row={'schema':'levelupdiag.report.v2','standard':'Daat_Diag','standard_version':'1.1.0',
                 'run_id':'fake-01','level_id':lid,'level_name':lid,'verdict':verdict,
                 'findings':[{'id':lid+'.case','verdict':verdict,'category':'fixture','message':'Synthetic test'}],
                 'artifacts':[],'metrics':{}}
            path=self.run/'levels'/lid/'result.json';write_json(path,row)
            self.levels.append(row)
        summary={'schema':'levelupdiag.campaign-summary.v2','standard':'Daat_Diag','standard_version':'1.1.0',
                 'run_id':'fake-01','selection':'fake','verdict':'BLOCKED',
                 'expected_levels':['N00','D13'],'required_levels':['N00','D13'],
                 'levels':[{'id':x['level_id'],'name':x['level_name'],'verdict':x['verdict'],
                            'result':f'levels/{x["level_id"]}/result.json'} for x in self.levels],
                 'counts':{'PASS':1,'BLOCKED':1},'target_protection':None,'chain_stages':chain_stages(self.levels)}
        write_json(self.run/'summary.json',summary)
        create_run_integrity(self.run,ROOT,summary)

    def test_valid_evidence_and_recomputed_verdict(self):
        result=verify_run(self.run/'summary.json')
        self.assertTrue(result['valid']);self.assertEqual(result['verdict'],'BLOCKED')

    def test_summary_mutation_rejected(self):
        path=self.run/'summary.json';doc=json.loads(path.read_text());doc['verdict']='PASS';write_json(path,doc)
        with self.assertRaises(IntegrityError):verify_run(path)

    def test_level_mutation_rejected(self):
        path=self.run/'levels'/'D13'/'result.json';doc=json.loads(path.read_text())
        doc['findings'][0]['verdict']='PASS';write_json(path,doc)
        with self.assertRaises(IntegrityError):verify_run(self.run/'summary.json')

    def test_manifest_rehash_does_not_override_semantic_consistency(self):
        path=self.run/'summary.json';doc=json.loads(path.read_text());doc['verdict']='PASS';write_json(path,doc)
        envelope=json.loads((self.run/'integrity.json').read_text())
        envelope['files']['summary.json']=hashlib.sha256(path.read_bytes()).hexdigest()
        write_json(self.run/'integrity.json',envelope)
        with self.assertRaises(IntegrityError):verify_run(path)

class ShadowTests(unittest.TestCase):
    def test_copy_limited_and_source_unmodified(self):
        with tempfile.TemporaryDirectory() as temp:
            base=Path(temp);src=base/'source';src.mkdir();(src/'a.txt').write_text('original')
            before=snapshot_tree(src)
            dest=base/'target';copy_target(src,dest)
            (dest/'a.txt').write_text('changed')
            self.assertEqual(before,snapshot_tree(src))
            (src/'untracked.txt').write_text('unexpected')
            self.assertNotEqual(before,snapshot_tree(src))

    def test_linked_source_rejected(self):
        with tempfile.TemporaryDirectory() as temp:
            base=Path(temp);src=base/'source';src.mkdir();dest=base/'target'
            (base/'actual.txt').write_text('hello')
            try:(src/'link.txt').symlink_to(base/'actual.txt')
            except (OSError,NotImplementedError):self.skipTest('filesystem symlinks unavailable')
            with self.assertRaises(ShadowError):copy_target(src,dest)

class QualificationTests(unittest.TestCase):
    def test_no_keys_never_qualify(self):
        cfg={'_tool_root':str(ROOT)}
        result=evaluate(cfg)
        self.assertEqual(set(result),set(GATES))
        self.assertTrue(all(v[0]=='BLOCKED' for v in result.values()))

    def test_unsigned_json_claim_cannot_grant_authority(self):
        with tempfile.TemporaryDirectory() as d:
            b=Path(d)
            write_json(b/'trusted-keys.json',{'schema':'daat-diag.trusted-keys/1','keys':{}})
            write_json(b/'claims.json',{'schema':'daat-diag.qualification-claims/1',
                                       'claims':[{'schema':'daat-diag.owner-claim/1','gate':'kit_receiver',
                                                  'status':'qualified','signatures':[]}]})
            cfg={'_tool_root':str(ROOT),'_workspace_root':str(b),
                 'qualification':{'private_directory':str(b)}}
            result=evaluate(cfg)
            self.assertNotEqual(result['kit_receiver'][0],'PASS')

    def test_deterministic_signed_payload(self):
        self.assertEqual(canonical_bytes({'z':1,'a':2}),b'{"a":2,"z":1}')

if __name__=='__main__':unittest.main()

class SignedProofTests(unittest.TestCase):
    def test_two_owner_signed_claim_only_after_pins_and_fixtures(self):
        from unittest.mock import patch
        import base64
        try:
            from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
            from cryptography.hazmat.primitives import serialization
        except ImportError:
            self.skipTest('cryptography optional dependency unavailable')
        with tempfile.TemporaryDirectory() as d:
            b=Path(d);reva='a'*40;revb='b'*40
            private={}; trust={};signatures=[]
            for index,owner in enumerate(('Interaction-Kernel','Daat')):
                key=Ed25519PrivateKey.generate()
                pub=key.public_key().public_bytes(encoding=serialization.Encoding.Raw,
                                                  format=serialization.PublicFormat.Raw)
                kid=f'owner-{index}';private[kid]=key
                trust[kid]={'owner':owner,'public_key_base64':base64.b64encode(pub).decode('ascii'),
                            'sha256':hashlib.sha256(pub).hexdigest()}
            entries=[]
            for kind in ('positive','negative'):
                f=b/f'{kind}.json'
                write_json(f,{'status':'PASS','gate':'ik_generic_ingress',
                              'producer_revision':reva,'consumer_revision':revb})
                entries.append({'path':f.name,'kind':kind,'sha256':hashlib.sha256(f.read_bytes()).hexdigest()})
            claim={'schema':'daat-diag.owner-claim/1','gate':'ik_generic_ingress',
                   'status':'qualified','scope':'diagnostic-evidence-only','contract_id':'owner-approved-profile-1',
                   'issued_at':'2026-01-01T00:00:00Z','expires_at':'2030-01-01T00:00:00Z',
                   'owner_revisions':{'Interaction-Kernel':reva,'Daat':revb},'evidence':entries}
            for kid,key in private.items():
                signatures.append({'key_id':kid,'signature_base64':base64.b64encode(key.sign(canonical_bytes(claim))).decode('ascii')})
            write_json(b/'trusted-keys.json',{'schema':'daat-diag.trusted-keys/1','keys':trust})
            write_json(b/'claims.json',{'schema':'daat-diag.qualification-claims/1','claims':[{**claim,'signatures':signatures}]})
            cfg={'_tool_root':str(ROOT),'_workspace_root':str(b),
                 'qualification':{'private_directory':str(b)}}
            with patch('levelupdiag_core.qualification._git_revisions',return_value={'ik':reva,'daat':revb}):
                self.assertEqual(evaluate(cfg)['ik_generic_ingress'][0],'PASS')
                # Signed claim remains the same, but the exact local negative fixture bytes change.
                (b/'negative.json').write_text('{"status":"FAIL"}',encoding='utf-8')
                self.assertEqual(evaluate(cfg)['ik_generic_ingress'][0],'FAIL')
