from __future__ import annotations

import json
import os
import shutil
import subprocess
import sys
import time
import uuid
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
from pathlib import Path

from . import SUMMARY_SCHEMA, VERSION
from .config import load_config
from .manifest import load_manifest, resolve_selection
from .util import read_json, utc_now, write_json
from .verdicts import campaign_verdict, exit_code
from .vcs import git_info, snapshot_tracked_files, restore_tracked_files
from .integrity import create_run_integrity
from .shadow import snapshot_tree, ShadowError
from .chain_stages import chain_stages
from .feedback import build_feedback, render_markdown, previous_snapshot

FINAL = {"PASS","WARN","FAIL","SKIP","BLOCKED","PARTIAL","ERROR","INFRA_ERROR","CONFIG_ERROR"}
HARD_DEP_BLOCK = {"FAIL","SKIP","PARTIAL","BLOCKED","ERROR","INFRA_ERROR","CONFIG_ERROR"}


def make_run_id():
    return datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ") + "-" + uuid.uuid4().hex[:8]


def _result_for_blocked(meta, run_id, target, deps):
    now = utc_now()
    return {
        "schema":"levelupdiag.report.v2","standard":"Daat_Diag","standard_version":VERSION,
        "run_id":run_id,"level_id":meta["id"],"level_name":meta["name"],
        "purpose":meta.get("purpose", ""),"target_repo_root":str(target),
        "started_at":now,"ended_at":now,"verdict":"BLOCKED",
        "findings":[{"id":"dependencies.required.blocked","verdict":"BLOCKED","category":"dependency",
                     "message":"A required diagnostic dependency did not produce usable evidence.",
                     "evidence":{"dependencies":deps}}],
        "artifacts":[],"metrics":{}
    }


def run_campaign(tool_root: Path, selection: str, target_override=None, jobs=None, fail_fast=None, progress=None):
    manifest = load_manifest(tool_root)
    cfg = load_config(tool_root, target_override)
    levels = resolve_selection(manifest, selection)
    def notify(**event):
        if progress is not None:
            progress(event)
    total = len(levels)
    target = Path(cfg["_target_root"])
    control = Path(cfg["_control_root"])
    run_id = make_run_id()
    notify(event="start", total=total, completed=0, selection=selection, run_id=run_id,
           levels=[{"id":m["id"], "name":m["name"]} for m in levels])
    notify(event="phase", title="Préparation de l'inventaire et des protections")
    run_root = control / "runs" / run_id
    run_root.mkdir(parents=True, exist_ok=True)
    started = utc_now()
    write_json(run_root / "effective_config.json", {k:v for k,v in cfg.items() if not k.startswith("_")})

    execution = cfg.get("execution", {})
    before_vcs = git_info(target) if execution.get("protect_tracked_files", True) else None
    target_snapshot_error = None
    try:
        before_tree = snapshot_tree(target) if execution.get('protect_tracked_files',True) else None
    except (OSError,ShadowError) as exc:
        before_tree = None
        target_snapshot_error = 'Cannot establish safe pre-run write guard: '+str(exc)
    restore_paths = []  # Never modify the Daat target to restore generated files
    generated_snapshots = (snapshot_tracked_files(target, restore_paths)
                           if before_vcs and before_vcs.get("repository") else {})
    max_jobs = int(jobs or execution.get("max_parallel", 4) or 1)
    max_jobs = max(1, min(max_jobs, 16))
    ff = execution.get("fail_fast", False) if fail_fast is None else fail_fast
    worker_env = os.environ.copy()
    # Preserve the *validated* workspace location for each isolated worker.
    worker_env['DAAT_DIAG_WORKSPACE'] = cfg['_workspace_root']
    worker_env['PYTHONDONTWRITEBYTECODE'] = '1'

    by_id = {m["id"]:m for m in levels}
    pending = set(by_id)
    results = {}
    active = {}
    pool = ThreadPoolExecutor(max_workers=max_jobs)
    announced = set()
    def completed_level(lid, data):
        if lid not in announced:
            announced.add(lid)
            notify(event="level", id=lid, name=by_id[lid]["name"],
                   verdict=data.get("verdict", "ERROR"), completed=len(announced), total=total)

    def launch(meta):
        level_dir = run_root / "levels" / meta["id"]
        level_dir.mkdir(parents=True, exist_ok=True)
        out = level_dir / "result.json"
        cmd = [sys.executable, str(tool_root / "levelupdiag.py"), "_worker", "--level", meta["id"], "--run-id", run_id, "--output", str(out), "--target", str(target)]
        timeout = int(meta.get("timeout_seconds") or execution.get("default_timeout_seconds",120))
        started_mono = time.monotonic()
        try:
            cp = subprocess.run(cmd, cwd=str(target), env=worker_env, stdin=subprocess.DEVNULL,
                                creationflags=(getattr(subprocess, "CREATE_NO_WINDOW", 0) if os.name == "nt" else 0),
                                stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True,
                                encoding="utf-8", errors="replace", timeout=timeout, shell=False, check=False)
            if out.exists():
                data = read_json(out)
            else:
                verdict = "INFRA_ERROR" if cp.returncode != 0 else "ERROR"
                now = utc_now()
                data = {"schema":"levelupdiag.report.v2","standard":"Daat_Diag","standard_version":VERSION,
                        "run_id":run_id,"level_id":meta["id"],"level_name":meta["name"],"purpose":meta.get("purpose", ""),
                        "target_repo_root":str(target),"started_at":now,"ended_at":now,"verdict":verdict,
                        "findings":[{"id":"diagnostics.worker.missing_result","verdict":verdict,"category":"diagnostics",
                                     "message":"Worker did not produce a result file.",
                                     "evidence":{"return_code":cp.returncode,"stdout_tail":cp.stdout[-4000:],"stderr_tail":cp.stderr[-4000:]}}],
                        "artifacts":[],"metrics":{}}
                write_json(out, data)
            data.setdefault("metrics", {})["worker_duration_seconds"] = round(time.monotonic()-started_mono, 3)
            write_json(out, data)
            return data
        except subprocess.TimeoutExpired as e:
            now = utc_now()
            data = {"schema":"levelupdiag.report.v2","standard":"Daat_Diag","standard_version":VERSION,
                    "run_id":run_id,"level_id":meta["id"],"level_name":meta["name"],"purpose":meta.get("purpose", ""),
                    "target_repo_root":str(target),"started_at":now,"ended_at":now,"verdict":"INFRA_ERROR",
                    "findings":[{"id":"diagnostics.worker.timeout","verdict":"INFRA_ERROR","category":"diagnostics",
                                 "message":f"Level exceeded its {timeout}s timeout.",
                                 "recommendation":"Increase the timeout only if the level is expected to require more time."}],
                    "artifacts":[],"metrics":{"worker_duration_seconds":round(time.monotonic()-started_mono,3)}}
            write_json(out, data); return data

    try:
        while pending or active:
            # Collect completed work and report only *finished* levels.
            for lid, fut in list(active.items()):
                if fut.done():
                    results[lid] = fut.result()
                    del active[lid]
                    completed_level(lid, results[lid])
            if ff and any(r.get("verdict") in {"FAIL","ERROR","CONFIG_ERROR"} for r in results.values()):
                for lid in list(pending):
                    meta = by_id[lid]
                    results[lid] = _result_for_blocked(meta, run_id, target, {"fail_fast":"campaign stopped"})
                    pending.remove(lid)
                    completed_level(lid, results[lid])
                continue

            ready = []
            blocked_in_pass = False
            for lid in sorted(pending):
                meta = by_id[lid]
                deps = [d for d in meta.get("depends_on",[]) if d in by_id]
                if all(d in results for d in deps):
                    bad = {d:results[d].get("verdict") for d in deps if results[d].get("verdict") in HARD_DEP_BLOCK}
                    if bad:
                        results[lid] = _result_for_blocked(meta, run_id, target, bad)
                        pending.remove(lid)
                        blocked_in_pass = True
                        completed_level(lid, results[lid])
                    else:
                        ready.append(meta)
            ready.sort(key=lambda x:(x.get("order",0),x["id"]))

            # Non-parallel-safe work executes exclusively.
            exclusive = next((m for m in ready if not m.get("parallel_safe", True)), None)
            launched = False
            if exclusive and not active:
                active[exclusive["id"]] = pool.submit(launch, exclusive)
                pending.remove(exclusive["id"]); launched = True
                notify(event="begin", id=exclusive["id"], name=exclusive["name"])
            elif not exclusive and not any(not by_id[lid].get('parallel_safe', True) for lid in active):
                capacity = max_jobs - len(active)
                for meta in ready[:max(0, capacity)]:
                    active[meta["id"]] = pool.submit(launch, meta)
                    pending.remove(meta["id"]); launched = True
                    notify(event="begin", id=meta["id"], name=meta["name"])

            if not launched and active:
                time.sleep(0.04)
            elif not launched and pending and not active and not blocked_in_pass:
                # Defensive cycle guard; manifest validation should normally prevent this case.
                for lid in list(pending):
                    results[lid] = _result_for_blocked(by_id[lid], run_id, target, {"scheduler":"no runnable dependency state"})
                    pending.remove(lid)
                    completed_level(lid, results[lid])
    finally:
        pool.shutdown(wait=True)

    notify(event="phase", title="Finalisation des protections et du rapport")
    ordered = [results[m["id"]] for m in levels]
    # Dependency-blocked levels never launched a worker, but still need durable evidence.
    for result in ordered:
        write_json(run_root / 'levels' / result['level_id'] / 'result.json', result)
    required_map = {m["id"]:bool(m.get("required",False)) for m in levels}
    verdict = campaign_verdict(ordered, required_map)

    protection = None
    if target_snapshot_error:
        protection = {'verdict':'ERROR','message':target_snapshot_error}
        verdict = 'ERROR'
    elif before_tree is not None:
        try:
            after_tree = snapshot_tree(target)
            if before_tree != after_tree:
                added = sorted(set(after_tree) - set(before_tree))
                removed = sorted(set(before_tree) - set(after_tree))
                changed = sorted(x for x in before_tree.keys() & after_tree.keys() if before_tree[x]!=after_tree[x])
                protection={'verdict':'ERROR','message':'Source-tree bytes or paths changed during diagnostics.',
                            'added':added[:40],'removed':removed[:40],'changed':changed[:40]}
                verdict='ERROR'
        except (OSError,ShadowError) as exc:
            protection={'verdict':'ERROR','message':'Post-run source-tree verification failed: '+str(exc)}
            verdict='ERROR'
    restored_files = []
    restore_error = None
    if generated_snapshots:
        try:
            restored_files = restore_tracked_files(target, generated_snapshots)
        except Exception as error:
            restore_error = str(error)
            verdict = "ERROR"

    after_vcs = git_info(target) if before_vcs is not None else None
    if restore_error:
        protection = {"verdict":"ERROR","message":"Failed to restore expected build-generated tracked files.",
                      "restored_files":restored_files,"error":restore_error}
    elif before_vcs and before_vcs.get("repository") and after_vcs and after_vcs.get("repository"):
        if before_vcs.get("tracked_status") != after_vcs.get("tracked_status"):
            protection = {"verdict":"ERROR","message":"Tracked VCS state changed during diagnostics.",
                          "before":before_vcs.get("tracked_status"),"after":after_vcs.get("tracked_status"),
                          "restored_files":restored_files}
            verdict = "ERROR"
        elif restored_files:
            protection = {"verdict":"PASS",
                          "message":"Expected build-generated tracked files were restored to their pre-campaign contents.",
                          "restored_files":restored_files}

    counts = {v:0 for v in FINAL}
    for r in ordered: counts[r.get("verdict","ERROR")] = counts.get(r.get("verdict","ERROR"),0)+1
    summary = {
        "schema":SUMMARY_SCHEMA,"standard":"Daat_Diag","standard_version":VERSION,
        "run_id":run_id,"selection":selection,"target_repo_root":str(target),
        "started_at":started,"ended_at":utc_now(),"verdict":verdict,"counts":counts,
        "expected_levels":[m["id"] for m in levels],"required_levels":[m["id"] for m in levels if m.get("required")],
        "levels":[{"id":r["level_id"],"name":r["level_name"],"verdict":r["verdict"],
                   "result":(run_root/"levels"/r["level_id"]/"result.json").relative_to(run_root).as_posix()} for r in ordered],
        "target_protection":protection,
        "chain_stages":chain_stages(ordered),
    }
    # Capture the previous *verified* run for meaningful feedback deltas.
    prior = None
    prev_summary = control / 'latest' / 'summary.json'
    if prev_summary.is_file():
        try:
            from .integrity import verify_run
            verify_run(prev_summary)
            old = read_json(prev_summary)
            if old.get('target_repo_root') == summary.get('target_repo_root'):
                old_records = [read_json(control / 'latest' / 'levels' / row['id'] / 'result.json')
                               for row in old.get('levels', [])]
                prior = previous_snapshot(old, old_records)
        except (OSError, ValueError, KeyError, TypeError):
            prior = None  # An unverifiable baseline is never accepted for delta claims.
    if prior is not None:
        write_json(run_root / 'previous-snapshot.json', prior)
    feedback = build_feedback(summary, ordered, prior)
    write_json(run_root / 'feedback.json', feedback)
    (run_root / 'FEEDBACK-DAAT.md').write_text(render_markdown(feedback), encoding='utf-8')
    write_json(run_root / "summary.json", summary)
    txt = [f"Daat_Diag {selection} - {verdict}", f"Run: {run_id}", f"Target: {target}", ""]
    txt += [f"{r['level_id']:>3}  {r['verdict']:<12} {r['level_name']}" for r in ordered]
    if protection and protection.get("verdict") == "ERROR":
        txt += ["", "ERROR: target protection failed; inspect target_protection in summary.json."]
    elif protection and protection.get("restored_files"):
        txt += ["", "Target protection: restored " + ", ".join(protection["restored_files"])]
    (run_root / "summary.txt").write_text("\n".join(txt)+"\n", encoding="utf-8")
    create_run_integrity(run_root, tool_root, summary)
    latest = control / "latest"
    latest.mkdir(parents=True, exist_ok=True)
    write_json(latest / "summary.json", summary)
    shutil.copy2(run_root / "integrity.json", latest / "integrity.json")
    for rel in ('feedback.json', 'FEEDBACK-DAAT.md'):
        shutil.copy2(run_root / rel, latest / rel)
    if prior is not None:
        shutil.copy2(run_root / 'previous-snapshot.json', latest / 'previous-snapshot.json')
    elif (latest / 'previous-snapshot.json').exists():
        (latest / 'previous-snapshot.json').unlink()
    for r in ordered:
        src = run_root / "levels" / r["level_id"] / "result.json"
        dst = latest / r["level_id"] / "result.json"
        dst.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(src, dst)
        compatible = latest / "levels" / r["level_id"] / "result.json"
        compatible.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(src, compatible)
    # Portable offline feedback handoff. Includes only diagnostic artifacts, never
    # raw owner files. User should review reports before external sharing.
    import zipfile
    feedback_zip = run_root / 'Daat_Diag_FEEDBACK.zip'
    with zipfile.ZipFile(feedback_zip, 'w', compression=zipfile.ZIP_DEFLATED) as archive:
        for rel in ('summary.json', 'summary.txt', 'feedback.json', 'FEEDBACK-DAAT.md', 'integrity.json'):
            archive.write(run_root / rel, rel)
        if prior is not None:
            archive.write(run_root / 'previous-snapshot.json', 'previous-snapshot.json')
        for rec in ordered:
            rel = f'levels/{rec["level_id"]}/result.json'
            archive.write(run_root / rel, rel)
    shutil.copy2(feedback_zip, latest / 'Daat_Diag_FEEDBACK.zip')
    notify(event="finish", completed=total, total=total, verdict=verdict, counts=counts)
    return summary, exit_code(verdict), run_root
