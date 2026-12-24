"""Daat 0.5 information bridge diagnostics; synthetic, offline, noncanonical.

Real target code is executed only from a disposable copy. No live provider
login, data extraction, Kristal build, publication or ChatGPT submission.
"""
from __future__ import annotations
import copy
import hashlib
import json
import sys
import tempfile
from collections import Counter
from pathlib import Path
from typing import Callable

from levelupdiag_core.commands import run_command
from levelupdiag_core.shadow import copy_target, ShadowError
from .daat_common import daat_env

MODULE = 'daat.information_bridge.cli'
EXAMPLE = Path('examples/information-bridge/example-job.json')
REGISTRY = Path('src/daat/resources/data/platform-access-registry.v1.json')
REQUIRED_FILES = ('context-bundle.json','context.md','prompt-chatgpt.md','disclosure-report.json',
                  'sources.csv','integrity.json','feedback.json','FEEDBACK-DAAT.md')


def emit(report, key, verdict, message, evidence=None, recommendation=None):
    report.add('daat.bridge.'+key, verdict, 'information-bridge', message,
               evidence=evidence, recommendation=recommendation)


def base(cfg) -> Path:
    return Path(cfg['_target_root'])


def jread(path:Path):
    if path.stat().st_size>6_000_000: raise ValueError('JSON over diagnostic limit')
    return json.loads(path.read_text(encoding='utf-8'))


def cmd(root:Path, args:list[str], *, timeout=60):
    env=daat_env(root)
    # Explicit import path; never use provider credentials or inherited custom PYTHONPATH.
    for k in tuple(env):
        if any(token in k.lower() for token in ('token','secret','password','apikey','api_key')):
            env.pop(k,None)
    return run_command([sys.executable,'-B','-m',MODULE,*args],cwd=root,timeout_seconds=timeout,
                       env=env,capture_limit_kb=24,redact_output=True)


def successful(out):
    return out['exit_code']==0 and not out['timed_out']


def status(report,label,out,expected=True,details=None):
    good=successful(out)==expected and not out['timed_out']
    emit(report,label,'PASS' if good else 'FAIL',
         ('Successful '+label if expected else 'Expected rejection '+label)+(' verified.' if good else ' missing.'),
         evidence={'exit_code':out['exit_code'],'duration_seconds':out['duration_seconds'],
                   'stderr_tail':out['stderr_tail'][-600:], **(details or {})})
    return good


def with_shadow(cfg,report,check:Callable[[Path,Path],None]):
    source=base(cfg)
    if not (source/'src/daat/information_bridge/cli.py').is_file():
        emit(report,'target','BLOCKED','Daat 0.5 information bridge code absent.');return
    with tempfile.TemporaryDirectory(prefix='daat-diag-bridge-') as location:
        sandbox=Path(location)
        target=sandbox/'checkout'
        try:
            meta=copy_target(source,target)
        except (OSError,ValueError,ShadowError) as exc:
            emit(report,'isolated_copy','INFRA_ERROR','Cannot copy trusted target for active tests.',
                 evidence={'error_type':type(exc).__name__});return
        emit(report,'isolated_copy','PASS','Active tests use disposable source copy; no target writes.',evidence=meta)
        try:
            check(target,sandbox)
        except (OSError,ValueError,KeyError,TypeError,IndexError,RuntimeError) as exc:
            emit(report,'case_exception','FAIL','Diagnostic scenario failed before a complete decision.',
                 evidence={'error_type':type(exc).__name__,'reason':str(exc)[:350]})


def checked_example(root:Path):
    job=jread(root/EXAMPLE)
    if not isinstance(job,dict) or len(job.get('sources',[]))!=3:
        raise ValueError('Expected exactly three synthetic example sources')
    ids={s.get('platform_id') for s in job['sources']}
    if ids!={'philpapers','medium','zotero'}:
        raise ValueError('Example missing medium/philpapers/blocked reference')
    return job


def build(root:Path, tmp:Path, report, *, name='bundle'):
    job=checked_example(root)
    dest=tmp/name
    run=cmd(root,['build','--job',str(root/EXAMPLE),'--root',str(root/EXAMPLE.parent),'--out',str(dest)])
    if not status(report,'synthetic_build',run):return None
    verify=cmd(root,['verify','--dir',str(dest)])
    if not status(report,'synthetic_integrity',verify):return None
    verification=json.loads(verify['stdout_tail'])
    bundle=jread(dest/'context-bundle.json')
    missing=[name for name in REQUIRED_FILES if not (dest/name).is_file()]
    refs={s.get('platform_profile_id') for s in bundle.get('sources',[])}
    approved=set(bundle.get('disclosure',{}).get('permitted_fragment_ids',[]))
    frags=bundle.get('fragments',[])
    expected=(len(bundle.get('sources',[]))==2 and refs=={'medium','philpapers'} and
              len(frags)>=2 and {f['fragment_id'] for f in frags}==approved and
              all(f.get('share_allowed') is True for f in frags) and
              len(bundle['disclosure']['excluded_reasons'])>=1 and
              bundle['disclosure']['status']=='prepared_not_sent' and
              verification.get('valid') is True and
              verification.get('authenticity')=='not_authenticated_unsigned' and not missing)
    emit(report,'synthetic_disclosure','PASS' if expected else 'FAIL',
         'Medium and PhilPapers fictional sources included; unknown-rights Zotero reference excluded.',
         evidence={'included_profiles':sorted(refs),'fragments':len(frags),
                   'exclusions':len(bundle['disclosure']['excluded_reasons']),
                   'missing_exports':missing,'verification':verification},
         recommendation='Inspect export filters and permissions; do not send source material to ChatGPT.' if not expected else None)
    return (dest,bundle) if expected else None


def check_catalog(cfg,report):
    root=base(cfg)
    try:
        source=(root/REGISTRY)
        if source.is_symlink() or not source.is_file() or source.stat().st_size>4_000_000:
            raise ValueError('Registry missing, linked or oversized')
        data=jread(source)
        profiles=data.get('platforms',[]);families=data.get('families',[])
        ids=[x.get('id') for x in profiles];fids=[str(x.get('id')) for x in families]
        good=(data.get('schema')=='koa.daat.platform-access-registry.v1' and
              len(ids)==len(set(ids))==89 and len(fids)==len(set(fids))==36 and
              all(set(p.get('family_ids',[]))<=set(fids) and p.get('access_paths') for p in profiles))
        methods=Counter(a['mode'] for p in profiles for a in p.get('access_paths',[]))
        states=Counter(p.get('daat_connector_status','unknown') for p in profiles)
        confirmed=sum(a.get('doc_status')=='official_docs_checked' for p in profiles for a in p.get('access_paths',[]))
        emit(report,'catalog','PASS' if good else 'FAIL','89 platform profiles / 36 source families and access routes.',
             evidence={'profiles':len(profiles),'families':len(families),'methods':dict(sorted(methods.items())),
                       'connector_states':dict(states),'official_documented_routes':confirmed,
                       'sha256':hashlib.sha256(source.read_bytes()).hexdigest()})
        expected=('__init__.py','cli.py','registry.py','network.py','office.py','sync.py','batching.py',
                  'context.py','model.py','ingest.py','ai_review.py','diagnostic.py')
        missing=[x for x in expected if not (root/'src/daat/information_bridge'/x).is_file()]
        emit(report,'modules','PASS' if not missing else 'BLOCKED','Information bridge implementation modules.',
             evidence={'modules_expected':len(expected),'missing':missing})
        emit(report,'registry_is_not_connectors','WARN','Registry profiles and official documentation do not certify any live provider adapter.',
             recommendation='Execute explicit per-provider authorized integration tests before claiming a live source.')
    except (OSError,ValueError,TypeError,KeyError) as exc:
        emit(report,'catalog','FAIL','Cannot parse and validate platform access catalog.',
             evidence={'error_type':type(exc).__name__,'detail':str(exc)[:160]})


def readiness_matches(data, expected_version):
    # Exact distinction between a dated owner declaration and unobserved connectivity.
    return (isinstance(data,dict) and data.get('schema')=='daat.information-bridge-readiness/1.0-local'
            and data.get('product_name')=='Daat' and data.get('product_version')==expected_version
            and data.get('result')=='NOT_PRODUCTION_QUALIFIED'
            and data.get('deployment_declaration')=={
                'as_of':'2026-12-12','source':'maintainer_declaration',
                'active_connections_declared':0,'observed':False,'scope':'local_offline_manual'}
            and data.get('connection_observation')=={
                'method':'none','active_connections':None,'live_connectivity_verified':False,
                'catalog_entries_are_connections':False}
            and isinstance(data.get('registry'),dict) and data['registry'].get('profiles')==89
            and data.get('registry',{}).get('families')==36
            and isinstance(data.get('components'),dict) and data['components'].get('manual_chatgpt')=='implemented_no_api_transfer'
            and data.get('components',{}).get('kristal_authoring')=='out_of_scope')


def check_routes(cfg,report):
    def checks(root,tmp):
        out=cmd(root,['diagnose','--summary'])
        if status(report,'readiness_command',out):
            data=json.loads(out['stdout_tail'])
            expected=cfg.get('daat',{}).get('expected_version','0.5.1')
            good=readiness_matches(data,expected)
            emit(report,'readiness_alignment','PASS' if good else 'FAIL',
                 'Readiness declaration, target version and local scope agree; no live connection measured.'
                 if good else 'Readiness report differs from the pinned local scope.',
                 evidence={'expected_version':expected,'product_version':data.get('product_version'),
                           'deployment_declaration':data.get('deployment_declaration'),
                           'connection_observation':data.get('connection_observation')})

        for platform in ('medium','philpapers'):
            out=cmd(root,['plan','--platform',platform,'--desired','full_text_authorized'])
            if not status(report,'route_'+platform,out):continue
            result=json.loads(out['stdout_tail'])
            good=(result.get('result')=='blocked' and result.get('selected_method') is None and
                  result.get('canonical_authority') is False and
                  all(x.get('status')=='blocked' for x in result['methods_considered']))
            emit(report,'route_default_denies_'+platform,'PASS' if good else 'FAIL',
                 'No grants: '+platform+' route is blocked by default.',
                 evidence={'methods':result.get('methods_considered',[])})
        out=cmd(root,['plan','--platform','platform-does-not-exist'])
        status(report,'route_unknown_platform_rejected',out,expected=False)
    with_shadow(cfg,report,checks)


def check_context(cfg,report):
    def checks(root,tmp):
        x=build(root,tmp,report)
        if not x:return
        dest,data=x
        readable=(dest/'prompt-chatgpt.md').read_text(encoding='utf-8')
        good=('PhilPapers' in readable or 'philpapers' in readable) and 'medium' in readable.lower() 
        good=good and 'synthetic:zotero:private-unknown' not in readable and 'SYNTHETIC' in readable.upper()
        emit(report,'prompt_scope','PASS' if good else 'FAIL',
             'ChatGPT prompt includes only permitted fragments; synthetic example clearly labelled.',
             evidence={'prompt_characters':len(readable),'included_sources':len(data['sources'])})
        (dest/'context.md').write_text('MUTATED BY SYNTHETIC DIAGNOSTIC ONLY',encoding='utf-8')
        status(report,'tamper_rejection',cmd(root,['verify','--dir',str(dest)]),expected=False)
    with_shadow(cfg,report,checks)


def check_rights(cfg,report):
    def checks(root,tmp):
        original=checked_example(root)
        one=copy.deepcopy(original['sources'][0]);one['text']='A small fictional user-supplied article.'
        one.pop('path',None)
        for kind in ('unknown','denied','unverified','expired','revoked'):
            s=copy.deepcopy(one)
            if kind in ('unknown','denied'):
                s['rights']['ai_disclosure']=kind
            elif kind=='unverified':
                s['rights']['attestation']='unverified'
            elif kind=='expired':
                s['rights']['expires_at']='2020-01-01T00:00:00Z'
            else:s['rights']['revoked']=True
            p=tmp/('job_'+kind+'.json')
            p.write_text(json.dumps({'question':'synthetic?', 'sources':[s]}),encoding='utf-8')
            out=cmd(root,['build','--job',str(p),'--root',str(tmp),'--out',str(tmp/('out_'+kind))])
            status(report,'rights_'+kind+'_rejection',out,expected=False)
        s=copy.deepcopy(one)
        s.pop('text',None);s['path']='../../etc/passwd'
        p=tmp/'job_escape.json';p.write_text(json.dumps({'question':'synthetic?','sources':[s]}),encoding='utf-8')
        status(report,'path_escape_rejection',cmd(root,['build','--job',str(p),'--root',str(tmp),'--out',str(tmp/'out_escape')]),expected=False)
    with_shadow(cfg,report,checks)


def check_ai(cfg,report):
    def checks(root,tmp):
        x=build(root,tmp,report)
        if not x:return
        dest,bundle=x
        f=next(f for f in bundle['fragments'] if f['content_kind']=='full_text_authorized')
        snippet=f['text'][0:35]
        answer={'schema':'daat.ai-reading-response/1.0-local-proposed',
                'bundle_id':bundle['manifest']['bundle_id'],
                'items':[{'id':'reading-1','kind':'observation','statement':'An observation attributed to a fictional article.',
                          'citations':[{'fragment_id':f['fragment_id'],'exact_quote':snippet}],
                          'uncertainties':['Test-only statement; not a verified truth.']}],
                'open_questions':[]}
        file=tmp/'response.json';file.write_text(json.dumps(answer),encoding='utf-8')
        out=cmd(root,['review-response','--dir',str(dest),'--response',str(file)])
        status(report,'chatgpt_citation_valid',out,expected=True)
        for kind in ('invented_quote','unknown_fragment','injected_authority'):
            altered=copy.deepcopy(answer)
            if kind=='invented_quote':altered['items'][0]['citations'][0]['exact_quote']='an invented quote never found in the article'
            elif kind=='unknown_fragment':altered['items'][0]['citations'][0]['fragment_id']='frag-not-a-real-id'
            else:altered['items'][0]['canonical']=True
            file.write_text(json.dumps(altered),encoding='utf-8')
            out=cmd(root,['review-response','--dir',str(dest),'--response',str(file)])
            status(report,'chatgpt_'+kind+'_rejected',out,expected=False)
        t=cmd(root,['response-template','--dir',str(dest)])
        status(report,'chatgpt_template',t)
    with_shadow(cfg,report,checks)


def check_batches(cfg,report):
    def checks(root,tmp):
        original=checked_example(root)
        ref=copy.deepcopy(original['sources'][0]);ref.pop('path',None)
        ref['text']=('Synthetic commentary: two contradictory fictional interpretations. ' * 12)
        sources=[]
        for i in range(5):
            s=copy.deepcopy(ref);s['external_id']=f'synthetic:batch:{i}';sources.append(s)
        job={'question':'What does the supplied fiction say?','language':'fr',
             'max_context_chars':4800,'sources':sources}
        p=tmp/'batch_job.json';p.write_text(json.dumps(job),encoding='utf-8')
        out=cmd(root,['build-batch','--job',str(p),'--root',str(tmp),'--out',str(tmp/'shards')],timeout=90)
        if not status(report,'batch_build',out):return
        index=jread(tmp/'shards/index.json')
        parts=index.get('parts',[])
        seen=[];verified=[]
        for rec in parts:
            location=tmp/'shards'/rec['relative_directory']
            v=cmd(root,['verify','--dir',str(location)])
            verified.append(successful(v))
            b=jread(location/'context-bundle.json')
            seen.extend(f['fragment_id'] for f in b['fragments'])
        good=(len(parts)>1 and len(seen)>=5 and len(seen)==len(set(seen)) and all(verified)
              and index.get('authority')=='noncanonical_unsigned' and index.get('disclosed') is False)
        emit(report,'batch_integrity','PASS' if good else 'FAIL',
             'Multi-part batch retains all unique source fragments with individually verifiable exports.',
             evidence={'parts':len(parts),'fragments':len(seen),'individual_verified':sum(verified)},
             recommendation='Investigate fragmentation, quota and lost/duplicated fragments.' if not good else None)
    with_shadow(cfg,report,checks)


def check_network(cfg,report):
    # Tests of guardrails, no socket or provider connection.
    def checks(root,tmp):
        code='''from daat.information_bridge.network import RemotePolicy, check_url, BridgeError
p=RemotePolicy(allow_hosts=('medium.com',),explicit_network_consent=False)
for url in ('https://medium.com/article','http://medium.com/article','https://127.0.0.1/test','https://medium.com@localhost/test'):
    try: check_url(url,p)
    except BridgeError: pass
    else: raise RuntimeError('Network accepted without consent')
p=RemotePolicy(allow_hosts=('medium.com',),explicit_network_consent=True)
assert check_url('https://medium.com/example',p)[0]=='medium.com'
for url in ('https://127.0.0.1/private','https://medium.com/?token=secret','https://evil.example/test','http://medium.com/insecure'):
    try: check_url(url,p)
    except BridgeError: pass
    else: raise RuntimeError('Unauthorized URL accepted')
print('NETWORK_GUARDS_TESTED_WITHOUT_CONNECTING')'''
        env=daat_env(root)
        out=run_command([sys.executable,'-B','-c',code],cwd=root,timeout_seconds=30,
                        env=env,capture_limit_kb=8,redact_output=True)
        status(report,'network_guards_without_io',out)
        if out['exit_code']==0 and 'NETWORK_GUARDS_TESTED' not in out['stdout_tail']:
            emit(report,'network_guard_marker','FAIL','Guard test did not produce expected completion marker.')
    with_shadow(cfg,report,checks)
    target=base(cfg)
    tests=[name for name in ('test_bridge.py','test_information_bridge.py','test_platform_access_registry.py')
           if (target/'tests'/name).is_file()]
    emit(report,'test_suites_declared','PASS' if len(tests)==3 else 'WARN',
         'Information bridge regression suites available (presence only here; D14 runs tests).',
         evidence={'found':tests})
    emit(report,'live_provider_qualification','BLOCKED',
         'No live PhilPapers/Medium/other-provider credential, policy, rights and provider integration verified in this offline campaign.',
         recommendation='Run separate explicitly authorized end-to-end tests and record signed owner/provider evidence. Do not infer 89 live connectors.')
    emit(report,'production_scope','WARN',
         'Local success does not prove a secure network sandbox, GUI on Windows, 89 direct connectors, external permissions or multiuser readiness.')
