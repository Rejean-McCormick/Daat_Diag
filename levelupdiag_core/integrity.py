"""Offline report byte integrity and consistency (SHA-256, not signatures)."""
from __future__ import annotations
import hashlib
import json
import re
from pathlib import Path
from .verdicts import campaign_verdict, level_verdict
from .chain_stages import chain_stages
from .util import write_json
from .feedback import build_feedback, render_markdown

class IntegrityError(ValueError):
    pass


def digest(path:Path):
    h=hashlib.sha256()
    with path.open('rb') as f:
        for chunk in iter(lambda:f.read(65536),b''):
            h.update(chunk)
    return h.hexdigest()


def create_run_integrity(run_root:Path, tool_root:Path, summary:dict):
    """Bind all result bytes, summary and code manifest into a local integrity envelope."""
    files=['summary.json']+[f'levels/{item["id"]}/result.json' for item in summary['levels']]
    fb=(run_root/'feedback.json').is_file()
    md=(run_root/'FEEDBACK-DAAT.md').is_file()
    if fb != md:raise IntegrityError('feedback JSON and Markdown must be paired')
    if fb:files.extend(['feedback.json','FEEDBACK-DAAT.md'])
    if (run_root/'previous-snapshot.json').is_file():files.append('previous-snapshot.json')
    hashes={rel:digest(run_root/rel) for rel in files}
    p=tool_root/'MANIFEST.sha256.json'
    envelope={'schema':'daat-diag.run-integrity/1','run_id':summary['run_id'],
              'files':hashes,'tool_manifest_sha256':digest(p) if p.is_file() else None,
              'meaning':'SHA-256 local consistency only; no independent signature or owner authorization'}
    write_json(run_root/'integrity.json',envelope)
    return envelope


def _read(path:Path,root:Path):
    if path.is_symlink() or not path.resolve().is_relative_to(root.resolve()) or not path.is_file():
        raise IntegrityError('invalid linked/escaping run artifact')
    if path.stat().st_size > 4_000_000:
        raise IntegrityError('run artifact too large')
    return json.loads(path.read_text(encoding='utf-8'))


def verify_run(summary_path:Path):
    """Never trust a forged summary, altered level, changed verdict or missing evidence."""
    summary_path=Path(summary_path)
    root=summary_path.parent.resolve()
    if summary_path.name != 'summary.json' or not (root/'integrity.json').is_file():
        raise IntegrityError('supply original runs/<run_id>/summary.json with integrity.json')
    summary=_read(summary_path,root)
    envelope=_read(root/'integrity.json',root)
    if envelope.get('schema')!='daat-diag.run-integrity/1' or envelope.get('run_id')!=summary.get('run_id'):
        raise IntegrityError('run integrity envelope mismatch')
    if not isinstance(summary.get('levels'),list) or not summary['levels'] or len(summary['levels'])>100:
        raise IntegrityError('invalid level list')
    if summary.get('schema')!='levelupdiag.campaign-summary.v2':
        raise IntegrityError('unsupported campaign summary version')
    ids=[x.get('id') for x in summary['levels']]
    if len(ids)!=len(set(ids)) or ids!=summary.get('expected_levels'):
        raise IntegrityError('missing, duplicate or reordered levels')
    expected={'summary.json'}|{'levels/'+lid+'/result.json' for lid in ids if isinstance(lid,str) and re.fullmatch(r'[A-Z][0-9]{2}',lid)}
    if 'feedback.json' in envelope.get('files', {}):
        expected.update({'feedback.json','FEEDBACK-DAAT.md'})
    if 'previous-snapshot.json' in envelope.get('files', {}):
        expected.add('previous-snapshot.json')
    if set(envelope.get('files',{}))!=expected:
        raise IntegrityError('integrity inventory incomplete or unexpected')
    records=[]
    for rel in sorted(expected):
        p=root/rel
        recorded=envelope['files'][rel]
        if not isinstance(recorded,str) or not re.fullmatch(r'[0-9a-f]{64}',recorded) or digest(p)!=recorded:
            raise IntegrityError('run artifact hash mismatch: '+rel)
    for entry in summary['levels']:
        lid=entry['id']; expected_rel=f'levels/{lid}/result.json'
        if entry.get('result')!=expected_rel:
            raise IntegrityError('level result traversal or mismatched path')
        report=_read(root/expected_rel,root)
        if (report.get('schema')!='levelupdiag.report.v2' or report.get('level_id')!=lid or
            report.get('run_id')!=summary['run_id'] or report.get('verdict')!=entry.get('verdict') or
            report.get('level_name')!=entry.get('name')):
            raise IntegrityError('level report inconsistent with campaign')
        findings=report.get('findings')
        if not isinstance(findings,list):raise IntegrityError('invalid findings')
        # Blocked dependency reports are synthetic; their explicit blocker remains decisive.
        if report['verdict'] != level_verdict(findings):
            raise IntegrityError('level verdict disagrees with findings: '+lid)
        records.append(report)
    if 'feedback.json' in expected:
        prev = _read(root/'previous-snapshot.json',root) if 'previous-snapshot.json' in expected else None
        expected_feedback=build_feedback(summary,records,prev)
        if _read(root/'feedback.json',root)!=expected_feedback:
            raise IntegrityError('feedback actions/evidence disagree with owner level reports')
        p=root/'FEEDBACK-DAAT.md'
        if p.is_symlink() or not p.resolve().is_relative_to(root) or p.stat().st_size>4_000_000:
            raise IntegrityError('feedback markdown missing, linked or too large')
        if p.read_text(encoding='utf-8') != render_markdown(expected_feedback):
            raise IntegrityError('feedback markdown is not reproducible')
    if summary.get('chain_stages') != chain_stages(records):
        raise IntegrityError('derived functional chain dashboard was modified')
    required=summary.get('required_levels')
    if not isinstance(required,list) or not set(required).issubset(ids):
        raise IntegrityError('invalid required levels')
    recomputed=campaign_verdict(records,{i:i in required for i in ids})
    if summary.get('target_protection',{} ) and summary['target_protection'].get('verdict')=='ERROR':
        recomputed='ERROR'
    if recomputed!=summary.get('verdict'):
        raise IntegrityError('campaign verdict was upgraded/downgraded')
    counts={}
    for r in records:counts[r['verdict']]=counts.get(r['verdict'],0)+1
    original=summary.get('counts')
    if not isinstance(original,dict) or any(original.get(k,0)!=v for k,v in counts.items()) or sum(original.values())!=len(records):
        raise IntegrityError('reported counts do not match actual level reports')
    return {'valid':True,'run_id':summary['run_id'],'verified_levels':len(records),
            'verdict':recomputed,'meaning':'Local bytes/structure verified; no cryptographic source authentication'}
