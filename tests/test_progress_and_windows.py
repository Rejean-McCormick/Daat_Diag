"""Progress protocol and no-window invocation regressions; no Tk display required."""
from __future__ import annotations
import json
import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from levelupdiag_core.progress import PREFIX, decode_event, format_event
from levelupdiag_core import cli
from levelupdiag_core.manifest import load_manifest, resolve_selection
from levelupdiag_core.commands import run_command

ROOT=Path(__file__).resolve().parents[1]

class ProgressTests(unittest.TestCase):
    def test_progress_round_trip(self):
        event={"event":"level","id":"D12","name":"Provenance","verdict":"WARN", "completed":5,"total":19}
        self.assertEqual(decode_event(format_event(event)),event)
        self.assertIsNone(decode_event('DaAT_Diag complet: BLOCKED'))

    def test_malformed_framed_event_rejected(self):
        for line in (PREFIX+'null',PREFIX+'{}',PREFIX+'{"event":"level","id":"../../bad","total":19,"completed":1}',
                     PREFIX+'{"event":"start","total":19,"completed":21}'):
            with self.subTest(line=line):
                with self.assertRaises((ValueError,TypeError)):
                    decode_event(line)

    def test_cli_has_progress_flag(self):
        p=cli.parser()
        cmd=p.parse_args(['run','complet','--progress-json'])
        self.assertTrue(cmd.progress_json)

    def test_total_levels_for_complete_campaign(self):
        levels=resolve_selection(load_manifest(ROOT),'complet')
        self.assertEqual(len(levels),14)

    def test_hidden_windows_launcher_present(self):
        path=ROOT/'LANCER_DAAT_DIAG.vbs'
        text=path.read_text(encoding='utf-8-sig')
        self.assertIn('pythonw.exe',text)
        self.assertIn('sh.Run',text)
        self.assertIn(', 0, False',text)

    def test_python_commands_do_not_change_target(self):
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp)
            result=run_command([os.sys.executable,'-c','print(123)'],cwd=p,timeout_seconds=20)
            self.assertEqual(result['exit_code'],0)
            self.assertIn('123',result['stdout_tail'])
            self.assertEqual(list(p.iterdir()),[])

if __name__=='__main__':unittest.main()
