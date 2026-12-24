import json
import tempfile
import unittest
from pathlib import Path

from levels.n00_diagnostic_integrity import run
from levelupdiag_core.report import Report

ROOT = Path(__file__).resolve().parents[1]


def copy_release(root):
    manifest = ROOT / "MANIFEST.sha256.json"
    files = list(json.loads(manifest.read_text(encoding="utf-8"))["files"])
    for rel in files + ["MANIFEST.sha256.json"]:
        dest = root / rel
        dest.parent.mkdir(parents=True, exist_ok=True)
        dest.write_bytes((ROOT / rel).read_bytes())


def inspect(root):
    report = Report("N00", "Integrity", "", str(root), "test")
    run({"_tool_root": str(root)}, report)
    return next(f for f in report.findings
                if f["id"] == "diagnostics.distribution_manifest")


class DistributionTests(unittest.TestCase):
    def test_release_bytes(self):
        self.assertEqual(inspect(ROOT)["verdict"], "PASS")

    def test_modified_and_missing_files_fail(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            root = root / "tool"
            copy_release(root)
            (root / "ZmartZnap.pyw").write_bytes(b"modified")
            (root / "Daat_Diag.pyw").unlink()
            finding = inspect(root)
            self.assertEqual(finding["verdict"], "FAIL")
            self.assertIn("ZmartZnap.pyw", finding["evidence"]["changed"])
            self.assertIn("Daat_Diag.pyw", finding["evidence"]["changed"])

    def test_nonportable_path_fails(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            root = root / "tool"
            copy_release(root)
            manifest = root / "MANIFEST.sha256.json"
            data = json.loads(manifest.read_text(encoding="utf-8"))
            data["files"]["../outside"] = "0" * 64
            data["files"]["C:/outside"] = "0" * 64
            manifest.write_text(json.dumps(data), encoding="utf-8")
            finding = inspect(root)
            self.assertEqual(finding["verdict"], "FAIL")
            self.assertIn("../outside", finding["evidence"]["changed"])
            self.assertIn("C:/outside", finding["evidence"]["changed"])

    def test_missing_test_dependencies_not_a_target_failure(self):
        from unittest.mock import patch
        from levels.daat_tests import run as run_tests
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp) / "source"
            root.mkdir()
            cfg = {"_target_root": str(root)}
            report = Report("D14", "Tests", "", str(root), "test")
            outcome = {"exit_code": 0, "timed_out": False, "duration_seconds": 0,
                       "stdout_tail": "", "stderr_tail": ""}
            with patch("levels.daat_tests.missing_test_dependencies", return_value=["pytest"]), \
                 patch("levels.daat_tests.run_command", return_value=outcome) as cmd:
                run_tests(cfg, report)
            result = {f["id"]: f["verdict"] for f in report.findings}
            self.assertEqual(result["daat.tests.daat-pytest"], "BLOCKED")
            self.assertEqual(result["daat.tests.daat-contracts"], "PASS")
            self.assertEqual(cmd.call_count, 1)
