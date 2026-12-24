"""Explicitly requested target tests only. Use isolated Python subprocess; never install packages."""
from __future__ import annotations
import sys
import importlib.util
import tempfile
from pathlib import Path
from levelupdiag_core.commands import run_command
from .daat_common import daat_env
from levelupdiag_core.shadow import copy_target, ShadowError

def run(cfg,report):
    source=Path(cfg['_target_root'])
    # Create disposable shadow checkout: no test writes can affect target source.
    temp=tempfile.TemporaryDirectory(prefix='daat-diag-tests-')
    try:
        root=Path(temp.name)/'checkout'
        info=copy_target(source,root)
    except (OSError,ShadowError) as exc:
        temp.cleanup()
        report.add('daat.tests.shadow','BLOCKED','target_tests','Safe disposable test checkout unavailable.',evidence=str(exc));return
    report.add('daat.tests.shadow','PASS','target_tests', 'Tests run on a disposable bounded copy, not the live repository.',evidence=info)
    env=daat_env(root)
    cmds=[
        ('daat-pytest',[sys.executable,'-B','-m','pytest','-q','-p','no:cacheprovider','tests'],480),
        ('daat-contracts',[sys.executable,'-B','-m','daat','verify-contracts'],60),
    ]
    if (root/'tools'/'check_markdown_links.py').is_file():
        cmds.append(('daat-links',[sys.executable,'-B','tools/check_markdown_links.py'],120))
    for label,argv,limit in cmds:
        if label=='daat-pytest':
            missing=[name for name in ('pytest','jsonschema','rfc3339_validator') if importlib.util.find_spec(name) is None]
            if missing:
                report.add('daat.tests.'+label,'BLOCKED','target_tests',
                           'Required local test dependencies are absent; target tests were not executed.',
                           evidence={'missing_dependencies':missing},recommendation='Install declared test dependencies in the trusted local Python environment; no auto-installation is attempted.')
                continue
        try:
            outcome=run_command(argv,cwd=root,timeout_seconds=limit,
                                capture_limit_kb=cfg.get('execution',{}).get('capture_limit_kb',128),
                                env=env,redact_output=True)
            status='INFRA_ERROR' if outcome['timed_out'] else ('PASS' if outcome['exit_code']==0 else 'FAIL')
            report.add('daat.tests.'+label,status,'target_tests',
                       label+(' passed.' if status=='PASS' else ' failed or could not complete.'),
                       evidence={'exit_code':outcome['exit_code'],'duration_seconds':outcome['duration_seconds'],
                                 'stdout_tail':outcome['stdout_tail'],'stderr_tail':outcome['stderr_tail']},
                       recommendation='Check Python dependencies and target tests; no auto-installation is attempted.' if status!='PASS' else None)
        except (OSError,ValueError) as exc:
            report.add('daat.tests.'+label,'INFRA_ERROR','target_tests',
                       'Failed to invoke the declared local command.',evidence=type(exc).__name__)
    temp.cleanup()
    report.add('daat.tests.limits','WARN','qualification',
               'Shadow-copy tests do not sandbox hostile code or block all network access; no live Kit/IK/Konfid qualification.')
