"""Regression coverage for the 2026-12-24 user feedback, using synthetic copies."""
from __future__ import annotations

import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from levels.n00_diagnostic_integrity import run
from levelupdiag_core.feedback import build_feedback, render_markdown
from levelupdiag_core.manifest import load_manifest

ROOT = Path(__file__).resolve().parents[1]


class Report:
    def __init__(self):
        self.findings = {}
    def add(self, key, verdict, category, message, **kwargs):
        self.findings[key] = {'verdict': verdict, 'message': message, **kwargs}


class FeedbackRecovery(unittest.TestCase):
    def test_legacy_owner_labels_remain_reproducible(self):
        summary = {'run_id':'old', 'standard':'DaAT_Diag','standard_version':'1.4.0','verdict':'FAIL'}
        records = [{'level_id':lid,'verdict':'FAIL','findings':[{'id':'synthetic','verdict':'FAIL'}]}
                   for lid in ('N00','B20','D14')]
        old = build_feedback(summary, records)
        self.assertEqual([x['findings'][0]['owner'] for x in old['levels']],
                         ['DaAT diagnostic','DaaT / catalogue sources','Daat'])
        self.assertTrue(render_markdown(old).startswith('# DaAT_Diag'))
        new = build_feedback({**summary,'standard':'Daat_Diag','standard_version':'1.4.2'}, records)
        self.assertEqual([x['findings'][0]['owner'] for x in new['levels']],
                         ['Daat diagnostic','Daat / catalogue sources','Daat'])

    def _copy(self, base):
        tool=base/'diag'
        shutil.copytree(ROOT, tool,ignore=shutil.ignore_patterns('__pycache__','.daat_diag','.git','.pytest_cache','tmp*'))
        return tool

    def test_auxiliary_byte_drift_warns_without_trusting_helper(self):
        with tempfile.TemporaryDirectory() as directory:
            tool=self._copy(Path(directory))
            (tool/'ZmartZnap.pyw').write_text('raise RuntimeError("not a diagnostic module")\n',encoding='utf-8')
            report=Report()
            run({'_tool_root':str(tool)},report)
            self.assertEqual(report.findings['diagnostics.distribution_manifest']['verdict'],'PASS')
            self.assertEqual(report.findings['diagnostics.auxiliary_manifest']['verdict'],'WARN')
            change=report.findings['diagnostics.auxiliary_manifest']['evidence']['changes'][0]
            self.assertEqual(change['path'],'ZmartZnap.pyw')
            self.assertNotEqual(change['observed_sha256'],change['expected_sha256'])
            (tool/'README.md').write_text('core release change\n',encoding='utf-8')
            report=Report()
            run({'_tool_root':str(tool)},report)
            self.assertEqual(report.findings['diagnostics.distribution_manifest']['verdict'],'FAIL')

    def test_blocked_descendants_keep_direct_dependency_evidence(self):
        with tempfile.TemporaryDirectory() as directory:
            base=Path(directory)
            tool=self._copy(base)
            target=base/'target';target.mkdir()
            (tool/'README.md').write_text('tampered core file\n',encoding='utf-8')
            env={**os.environ,'DAAT_DIAG_WORKSPACE':str(base),'PYTHONDONTWRITEBYTECODE':'1','TMPDIR':str(base)}
            result=subprocess.run([sys.executable,str(tool/'daat_diag.py'),'--target',str(target),'run','local'],
                                  cwd=base,env=env,capture_output=True,text=True,timeout=35)
            self.assertEqual(result.returncode,10,result.stdout+result.stderr)
            latest=tool/'.daat_diag'/'latest'
            summary=json.loads((latest/'summary.json').read_text(encoding='utf-8'))
            self.assertEqual(summary['verdict'],'FAIL')
            manifest={l['id']:l for l in load_manifest(tool)['levels']}
            for entry in summary['levels']:
                if entry['id']=='N00':
                    self.assertEqual(entry['verdict'],'FAIL')
                    continue
                self.assertEqual(entry['verdict'],'BLOCKED')
                rec=json.loads((latest/entry['result']).read_text(encoding='utf-8'))
                deps=rec['findings'][0]['evidence']['dependencies']
                self.assertTrue(deps)
                self.assertTrue(set(deps)<=set(manifest[entry['id']]['depends_on']),deps)
                self.assertNotIn('scheduler',deps)
