from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from .config import ConfigError, load_config
from .manifest import ManifestError, load_manifest, level_map
from .runner import run_campaign
from .util import read_json
from .worker import run_worker
from .integrity import verify_run, IntegrityError
from .progress import format_event


def parser():
    p = argparse.ArgumentParser(prog="daat_diag", description="Daat_Diag — diagnostic non destructif du pont Daat vers ChatGPT")
    p.add_argument("--target", help="Chemin du dépôt Daat, sans toucher aux dépôts propriétaires")
    sub = p.add_subparsers(dest="cmd", required=True)
    sub.add_parser("doctor", help="Validate Daat_Diag setup and checkout resolution")
    sub.add_parser("list", help="List levels and campaigns")
    sub.add_parser("show-config", help="Print effective configuration")
    r = sub.add_parser("run", help="Run a campaign or level")
    r.add_argument("selection", nargs="?", default="pont-local")
    r.add_argument("--jobs", type=int, help="Maximum parallel level workers")
    r.add_argument("--fail-fast", action="store_true")
    r.add_argument("--progress-json", action="store_true", help="Emit machine-readable live diagnostic level progress")
    v = sub.add_parser("verify-run", help="Verify all report file hashes, findings and recomputed verdict")
    v.add_argument("summary")
    w = sub.add_parser("_worker", help=argparse.SUPPRESS)
    w.add_argument("--level", required=True); w.add_argument("--run-id", required=True)
    w.add_argument("--output", required=True); w.add_argument("--target", required=True, dest="worker_target")
    return p


def main(argv=None):
    args = parser().parse_args(argv)
    tool_root = Path(__file__).resolve().parents[1]
    try:
        if args.cmd == "_worker":
            data = run_worker(tool_root, args.level, args.run_id, Path(args.output), args.worker_target)
            return 0 if data.get("verdict") in {"PASS","WARN","SKIP","PARTIAL"} else 1
        manifest = load_manifest(tool_root)
        if args.cmd == "doctor":
            cfg = load_config(tool_root, args.target)
            print("Daat_Diag doctor: PASS")
            print(f"tool_root:   {tool_root}")
            print(f"target_root: {cfg['_target_root']}")
            print(f"control_dir: {cfg['_control_root']}")
            print(f"levels:      {len(manifest['levels'])}")
            return 0
        if args.cmd == "list":
            print("Levels:")
            for x in sorted(manifest["levels"], key=lambda y:(y.get("order",0),y["id"])):
                req = "required" if x.get("required") else "optional"
                print(f"  {x['id']}  {x['name']} [{req}]")
            print("Campaigns:")
            for name, c in manifest.get("campaigns",{}).items():
                print(f"  {name}: {', '.join(c.get('levels',[]))}")
            return 0
        if args.cmd == "show-config":
            cfg = load_config(tool_root, args.target)
            print(json.dumps({k:v for k,v in cfg.items() if not k.startswith('_')}, indent=2, ensure_ascii=False))
            return 0
        if args.cmd == "run":
            progress = (lambda event: print(format_event(event), flush=True)) if args.progress_json else None
            summary, code, run_root = run_campaign(tool_root, args.selection, args.target, args.jobs, args.fail_fast, progress=progress)
            print(f"Daat_Diag {args.selection}: {summary['verdict']}")
            for row in summary["levels"]:
                print(f"  {row['id']}  {row['verdict']:<12} {row['name']}")
            print(f"Report: {run_root / 'summary.json'}")
            return code
        if args.cmd == "verify-run":
            result=verify_run(Path(args.summary))
            print(json.dumps(result, ensure_ascii=False, indent=2))
            return 0
        return 64
    except (ConfigError, ManifestError, IntegrityError, OSError, ValueError) as e:
        print(f"Daat_Diag error: {e}", file=sys.stderr)
        return 30
