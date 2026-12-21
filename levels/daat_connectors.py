"""Distinguish 36 discovery families from actual shipped source readers."""
from __future__ import annotations
import csv
import io
from pathlib import Path
from .daat_common import checked_path, text, ReadError

READERS=('common.py','archive.py','git.py','pdf.py','bibliography.py','acomba.py')
DOCS={
 'archives':'ZIP source bytes, zip-slip and compressed-bomb checks',
 'git':'pinned revision / explicit local checkout',
 'pdf':'pypdf optional, no OCR, untrusted parser is NOT sandboxed',
 'bibliography':'approved metadata sources only; no publisher-copyright bypass',
 'acomba':'explicit typed read-only export, no direct SDK/ODBC connection',
}

def run(cfg,report):
    root=Path(cfg['_target_root'])
    try:
        csv_text=text(root,'src/daat/resources/data/source-family-landscape-36.csv',limit=400_000)
        rows=list(csv.DictReader(io.StringIO(csv_text)))
        unique=(len(rows)==36 and all(isinstance(x.get('id'),str) and x['id'].strip() for x in rows)
                and len({x['id'].strip() for x in rows})==36)
        report.add('daat.sources.taxonomy','PASS' if unique else 'FAIL','source-coverage',
                   '36 source-family descriptors (not 36 functional connectors).',
                   evidence={'rows':len(rows),'unique_rows':unique})
    except (OSError,ReadError,ValueError) as exc:
        report.add('daat.sources.taxonomy','BLOCKED','source-coverage','Source-family catalog missing/invalid.',evidence=type(exc).__name__)
    for reader in READERS:
        try:
            content=text(root,'src/daat/connectors/'+reader,limit=100_000)
            exists=bool(content.strip())
        except (OSError,ReadError):exists=False
        report.add('daat.sources.reader.'+reader[:-3], 'PASS' if exists else 'BLOCKED','source-coverage',
                   f'Local source reader {reader}: '+('code present; runtime not exercised in this level' if exists else 'missing'))
    for key,claim in DOCS.items():
        report.add('daat.sources.limit.'+key,'WARN','source-coverage',claim)
    report.add('daat.sources.live_connectors','BLOCKED','external-sources',
               'No runtime-qualified remote PhilPapers/Acomba SDK/SQL/cloud connector evidence supplied. '
               'Availability of catalog metadata does not demonstrate a deployable connector.')
