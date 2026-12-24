from __future__ import annotations
import hashlib
import importlib.util
import json
import re
import sys
from pathlib import Path
from levelupdiag_core.manifest import load_manifest


def run(cfg,report):
    tool=Path(cfg['_tool_root'])
    report.add('diagnostics.python.version','PASS' if sys.version_info>=(3,10) else 'CONFIG_ERROR',
               'diagnostics',f'Python {sys.version.split()[0]}.')
    manifest=load_manifest(tool)
    absent=[m['module'] for m in manifest['levels'] if importlib.util.find_spec(m['module']) is None]
    report.add('diagnostics.level_modules.available','CONFIG_ERROR' if absent else 'PASS','diagnostics',
               'All named levels available.' if not absent else 'Level modules missing.',evidence={'missing':absent,'count':len(manifest['levels'])})
    schemas=[tool/'schemas'/'report.schema.json',tool/'schemas'/'campaign-summary.schema.json']
    report.add('diagnostics.schemas.present','PASS' if all(x.is_file() for x in schemas) else 'CONFIG_ERROR',
               'diagnostics','Base report schemas present.' if all(x.is_file() for x in schemas) else 'Base schemas missing.')
    file=tool/'MANIFEST.sha256.json'
    try:
        if file.is_symlink() or not file.is_file():raise ValueError('missing manifest')
        manifest_doc=json.loads(file.read_text(encoding='utf-8'))
        entries=manifest_doc['files']
        if manifest_doc.get('format')!='daat-diag-file-manifest/1.0.0' or not isinstance(entries,dict) or len(entries)<45:
            raise ValueError('invalid manifest structure')
        auxiliary=manifest_doc.get('auxiliary_files',[])
        if auxiliary not in ([],['ZmartZnap.pyw']) or any(p not in entries for p in auxiliary):
            raise ValueError('invalid auxiliary manifest declaration')
        mismatches=[]; auxiliary_changes=[]
        for rel,expected in entries.items():
            p=tool/rel
            if (not isinstance(rel,str) or not rel or Path(rel).is_absolute() or '..' in Path(rel).parts or
                not isinstance(expected,str) or not re.fullmatch(r'[a-f0-9]{64}',expected) or
                p.is_symlink() or not p.is_file() or not p.resolve().is_relative_to(tool)):
                mismatches.append(rel);continue
            h=hashlib.sha256()
            with p.open('rb') as f:
                for part in iter(lambda:f.read(65536),b''):h.update(part)
            actual=h.hexdigest()
            if actual!=expected:
                if rel in auxiliary:
                    auxiliary_changes.append({'path':rel,'expected_sha256':expected,'observed_sha256':actual})
                else:mismatches.append(rel)
        report.add('diagnostics.distribution_manifest','PASS' if not mismatches else 'FAIL','diagnostics',
                   'Core distribution files match their bundled SHA-256 list (not an independent signed release).' if not mismatches
                   else 'Core distribution files or required paths mismatch release manifest.',
                   evidence={'checked':len(entries)-len(auxiliary),'mismatch_count':len(mismatches),'changed':mismatches[:20]},
                   recommendation='Restore the reviewed release files; do not regenerate checksums to hide an unexplained mismatch.' if mismatches else None)
        if auxiliary:
            report.add('diagnostics.auxiliary_manifest','WARN' if auxiliary_changes else 'PASS','diagnostics',
                       'Independent snapshot helper changed; not verified or executed by Daat_Diag.' if auxiliary_changes
                       else 'Independent snapshot helper matches its recorded SHA-256.',
                       evidence={'checked':len(auxiliary),'changes':auxiliary_changes},
                       recommendation='Review and restore the independently updated ZmartZnap.pyw before using it. Core diagnostics do not execute it.' if auxiliary_changes else None)
    except (OSError,ValueError,TypeError,KeyError) as exc:
        report.add('diagnostics.distribution_manifest','CONFIG_ERROR','diagnostics',
                   'Cannot verify the bundled file manifest.',evidence=type(exc).__name__)
