"""Read-only, evidence-rich inventory of DaAT -> Kristal repository interfaces.

All discovered capabilities are STATIC OBSERVATIONS, never proof of an executable
handoff, an owner approval, a source-byte permission or publication authority.
No owner code is executed and no network request is made by this level.
"""
from __future__ import annotations

import re
import json
from pathlib import Path
from .daat_common import inventory, checked_path, sha_file, ReadError

# Versioned, reviewed path candidates. Missing optional files are *not*
# asserted to be bugs; they are reported for the next owner review.
PROFILES = {
    'daat': {
        'title':'DaAT — ingress/mapping boundary', 'owner':'Daat',
        'marker':'src/daat/__init__.py',
        'contracts':('contracts/daat/kristal-review-handoff.prototype.schema.json',
                     'src/daat/resources/contracts/owners/ik/kristal.lock.json'),
        'entrypoints':('src/daat/cli.py','src/daat/owner_chain.py','src/daat/bridge.py'),
        'tests':('tests/test_bridge.py','tests/test_owner_chain.py'),
        'docs':('docs/29-PROCESS-AND-HANDOFFS.md','README.md'),
        'version':('VERSION','pyproject.toml'),
        'next':'Qualify an exact receiver-owned profile; candidate bundles must remain noncanonical.'
    },
    'skope': {
        'title':'Skope / EncyK — acquisition', 'owner':'Skope / EncyK',
        'marker':'encyk/00_system/contracts/source-evidence-handoff/2.0.0/schema.json',
        'contracts':('encyk/00_system/contracts/source-evidence-handoff/2.0.0/schema.json',
                     'encyk/00_system/contracts/skope-pull/1.0.0/receipt.schema.json',
                     'contracts/scope.recipe.schema.json'),
        'entrypoints':('skope/__main__.py','skope/api.py','Start_Skope.cmd'),
        'tests':('tests/test_unesco_mt1_10_handoff.py',),
        'docs':('docs/UNIFIED_1_0_OPERATIONS.md','README.md'),
        'version':('VERSION','pyproject.toml'),
        'next':'Capture exact producer fixture, source digest, license, disclosure scope and explicit receiving-library permission.'
    },
    'mediatheque': {
        'title':'Médiathèque — preserved source custody', 'owner':'Mediatheque',
        'marker':'06_GUI/koa_mediatheque_gui/koa_mediatheque/contracts/encyk_source_handoff_2/schema.json',
        'contracts':('06_GUI/koa_mediatheque_gui/koa_mediatheque/contracts/encyk_source_handoff_2/schema.json',
                     'contracts/kristal-ik-1.1/artifact-ref.schema.json',
                     'contracts/kristal-ik-1.1/export-manifest.schema.json'),
        'entrypoints':('06_GUI/koa_mediatheque_gui/koa_mediatheque/__init__.py','Start-KoaGui.ps1'),
        'tests':('tests/python/test_encyk_handoff_service.py',),
        'docs':('docs/25_source_authority.md','docs/27_skope_encyk014_instance_import.md','README.md'),
        'version':('VERSION','pyproject.toml'),
        'next':'Require actual receiver receipt plus verified stored-byte access grant for one selected instance; unsigned receipt is not semantic approval.'
    },
    'mediatheque_blank': {
        'title':'Médiathèque blank — instance template', 'owner':'Mediatheque-blank',
        'marker':'README.md',
        'contracts':(), 'entrypoints':('Start.ps1',), 'tests':(),
        'docs':('README.md',), 'version':('VERSION','pyproject.toml'),
        'next':'Do not assume a template instance authorizes any private content or production library read.'
    },
    'dik': {
        'title':'diK — lexical and external-ID review', 'owner':'diK',
        'marker':'spec/diK-1.0/AGENTS.md',
        'contracts':('spec/diK-1.0/contracts/dik-import-job.schema.json',
                     'spec/diK-1.0/contracts/dik-review-decision.schema.json',
                     'spec/diK-1.0/contracts/dik-semantic-patch-intent.schema.json',
                     'src/dik/contracts/dik-workspace-manifest.schema.json'),
        'entrypoints':('src/dik/__main__.py','src/dik/cli.py'),
        'tests':('tests/test_unesco_mt1_10_handoff.py',),
        'docs':('IMPLEMENTATION_STATUS.md','spec/diK-1.0/START_HERE.md','README.md'),
        'version':('VERSION','pyproject.toml'),
        'next':'Prove versioned crosswalk review and KS evidence; never infer exactMatch from labels or model scores.'
    },
    'kristalizer': {
        'title':'Kristalizer — proposal/review orchestrator', 'owner':'Kristalizer',
        'marker':'kristalizer.py',
        'contracts':(),
        'entrypoints':('kristalizer.py','Kristalizer.pyw','LANCER_KRISTALIZER.cmd'),
        'tests':('tests/test_unesco_mt1_10_handoff.py','tests/test_unesco_admission_contract_v13.py'),
        'docs':('EXTERNAL_AUTHORING_KIT.md','README.md'),
        'version':('VERSION','pyproject.toml'),
        'next':'Require an exact, version-pinned local staging fixture and a reviewed decision before Kit import.'
    },
    'kit': {
        'title':'Kristal Authoring Kit — semantic owner', 'owner':'Kristal-Authoring-Kit',
        'marker':'tools/kristal.py',
        'contracts':('contracts/v11-framework-pin.json',),
        'entrypoints':('tools/kristal.py',),
        'tests':('tests/test_unesco_mt1_10_handoff.py',),
        'docs':('AGENTS.md','README.md'),
        'version':('VERSION','pyproject.toml'),
        'next':'Adopt/test a DaAT candidate receiver contract; validate local builds before any separate release authorization.'
    },
    'framework': {
        'title':'Kristal Framework — canonical semantic definitions', 'owner':'Kristal-Framework',
        'marker':'schemas/v11/kristal-semantic-graph.schema.json',
        'contracts':('schemas/v11/kristal-semantic-graph.schema.json',
                     'schemas/v11/kristal-identity-registry.schema.json',
                     'schemas/v11/kristal-external-crosswalk.schema.json'),
        'entrypoints':(), 'tests':(), 'docs':('AGENTS.md','README.md'),
        'version':('VERSION',),
        'next':'Pin Framework schema revision and retain provenance/authority semantics; no new ad-hoc data model.'
    },
    'arketype': {
        'title':'Arketype — noncanonical design patterns', 'owner':'Arketype',
        'marker':'AGENTS.md',
        'contracts':('contracts/structural-profiles.json',),
        'entrypoints':(), 'tests':(),
        'docs':('AGENTS.md','README.md'),
        'version':('VERSION','pyproject.toml'),
        'next':'Use 19 historical structures only as design suggestions; do not auto-mint KQ/KP identities.'
    },
    'ik': {
        'title':'Interaction Kernel — typed transport and receipts', 'owner':'Interaction-Kernel',
        'marker':'contracts/profiles/index.json',
        'contracts':('contracts/profiles/index.json',),
        'entrypoints':(), 'tests':(),
        'docs':('AGENTS.md','README.md'),
        'version':('VERSION','pyproject.toml'),
        'next':'Seek explicit generic external admission profile; do not extend kristal.build.request/2.0.0 silently.'
    },
    'konfid': {
        'title':'Konfid — identity, policy, receiver enforcement', 'owner':'Konfid',
        'marker':'README.md',
        'contracts':(),
        'entrypoints':('src/konfid/api.py','src/konfid/auth.py','src/konfid/services/'),
        'tests':(), 'docs':('docs/BRANCH08_POLICY_BRIDGE.md','README.md'),
        'version':('VERSION','pyproject.toml'),
        'next':'Prove authenticated host, real PEP and audit outcome; a local source hash is not an access grant.'
    },
    'integration_pack': {
        'title':'Kristal Integration Pack — read-only projection', 'owner':'Kristal-Integration-Pack',
        'marker':'tools/v11_handoff.py',
        'contracts':('contracts/v11-framework-pin.json',),
        'entrypoints':('tools/v11_handoff.py',),
        'tests':('tests/test_v11_handoff.py','tests/test_unesco_mt1_10_handoff.py'),
        'docs':('AGENTS.md','README.md'),
        'version':('VERSION','pyproject.toml'),
        'next':'Validate the read-only handoff against exact pinned Framework; no authority or automatic import.'
    },
    'manager': {
        'title':'Kristal Manager — instance registry', 'owner':'Kristal-Manager',
        'marker':'README.md',
        'contracts':(), 'entrypoints':(), 'tests':(), 'docs':('README.md',),
        'version':('VERSION','pyproject.toml'),
        'next':'Check instance-scoped references separately; inventory presence never grants cross-instance access.'
    },
}

BOUNDARIES = (
    ('source_to_custody','skope','mediatheque','Acquisition → custody',
     'Prove real producer/consumer fixture, license, immutable source revision and receiver-stored bytes; receipt is unsigned.'),
    ('custody_to_mapping','mediatheque','daat','Custody → DaAT',
     'Require owner-approved source-reference disclosure, verified identity/policy and exact admission schema.'),
    ('mapping_to_semantics','daat','dik','DaAT → lexical/crosswalk',
     'Require reviewed evidence with KS linkage and compatible Framework version; reject automatic exactMatch.'),
    ('proposal_to_kit','daat','kit','DaAT → Authoring Kit',
     'Adopt owner receiver profile; bilateral positive/negative tests; fail closed without explicit decision.'),
    ('review_to_kit','kristalizer','kit','Kristalizer → Authoring Kit',
     'Test actual staged workspace build with exact external Kit pin; no source mutation.'),
    ('policy_to_transport','konfid','ik','Konfid → Interaction Kernel',
     'Prove actual authenticated policy decision and PEP enforcement with audit and replay rejection.'),
)


def _version(root:Path,candidates):
    for rel in candidates:
        try:
            content=checked_path(root,rel,limit=100_000).read_text(encoding='utf-8-sig')
        except (ReadError,OSError,UnicodeError):
            continue
        if rel.endswith('pyproject.toml'):
            m=re.search(r'(?m)^\s*version\s*=\s*["\']([^"\'\n]{1,80})["\']',content)
            if not m:continue
            value=m.group(1)
        else:
            value=content.strip()
        if 0<len(value)<=80 and re.fullmatch(r'[A-Za-z0-9._+\-/]+',value):
            return {'value':value,'source':rel}
    return {'value':None,'source':None}


def _evidence_item(root:Path,rel:str):
    try:
        p=checked_path(root,rel,limit=2_000_000)
        out={'path':rel,'present':True,'bytes':p.stat().st_size,'sha256':sha_file(p)}
        if rel.endswith('.json') and p.stat().st_size<=200_000:
            try:
                body=json.loads(p.read_text(encoding='utf-8-sig'))
                if isinstance(body,dict):
                    # Only structural schema identifiers; never export source bodies or defaults.
                    out['declared_contract']={
                        key:body.get(key) for key in ('$id','$schema','title','type','profile','version')
                        if isinstance(body.get(key),str) and len(body[key])<=200}
                    out['declared_contract']['required_fields']=[x for x in body.get('required',[])[:60] if isinstance(x,str)][:60] if isinstance(body.get('required'),list) else []
                    out['declared_contract']['properties_count']=len(body.get('properties',{})) if isinstance(body.get('properties'),dict) else None
                    out['declared_contract']['properties_preview']=sorted(str(x) for x in body.get('properties',{}))[:35] if isinstance(body.get('properties'),dict) else []
            except (OSError,ValueError,UnicodeError):
                out['schema_parse']='UNREADABLE_JSON'
        return out
    except (ReadError,OSError):
        return {'path':rel,'present':False}


def _metadata(root:Path,profile):
    files={}
    for kind in ('contracts','entrypoints','tests','docs'):
        # Only the explicitly allowlisted files are examined; no owner data roots.
        files[kind]=[_evidence_item(root,p) for p in profile[kind] if not p.endswith('/')]
    return files


def run(cfg,report):
    try:
        index=inventory(cfg)
        owners=index['paths']
    except (ValueError,OSError) as exc:
        report.add('daat.links.inventory','BLOCKED','handoffs',
                   'Cannot examine source owners: C0 inventory is unavailable or unsafe.',
                   evidence={'reason':type(exc).__name__},
                   recommendation='Restore a validated C0 repository inventory and explicit workspace root.')
        return
    entries=[]; found=[]; missing=[]
    optional={'manager','mediatheque_blank'}
    for role,profile in PROFILES.items():
        root=owners.get(role)
        if root is None or not root.is_dir() or root.is_symlink():
            missing.append(role)
            entries.append({'role':role,'owner':profile['owner'],'status':'MISSING','declared_root':index['evidence'].get(role,{}).get('declared_windows_path'),
                            'next_action':profile['next']})
            report.add('daat.links.'+role,'WARN' if role in optional else 'BLOCKED','handoffs',
                       profile['owner']+': checkout not available in the declared C0 workspace.',
                       evidence={'role':role,'declared_path':index['evidence'].get(role,{}).get('declared_windows_path')},
                       recommendation='Provide the exact owner checkout at its C0-declared path; do not substitute another repository.')
            continue
        primary=_evidence_item(root,profile['marker'])
        items=_metadata(root,profile)
        version=_version(root,profile['version'])
        root_hint=index['evidence'].get(role,{}).get('declared_windows_path')
        checks={kind:{'observed':sum(bool(x['present']) for x in values),'listed':len(values)}
                for kind,values in items.items()}
        summary={'role':role,'owner':profile['owner'],'title':profile['title'],
                 'declared_root':root_hint, 'version':version,
                 'primary_anchor':primary,'files':items,'counts':checks,
                 'tested_live':False,'runtime_authorized':False,
                 'observation':'Static allowlisted filesystem inspection. Hashes prove local bytes only.',
                 'next_action':profile['next']}
        entries.append(summary)
        verdict='PASS' if primary['present'] else ('WARN' if role in optional else 'BLOCKED')
        if verdict=='PASS':found.append(role)
        else:missing.append(role)
        report.add('daat.links.'+role,verdict,'handoffs',
                   f'{profile["owner"]}: static interface '+('located' if primary['present'] else 'missing')+
                   f'; version {version["value"] or "not declared in allowlisted metadata"}; '+
                   f'{checks["contracts"]["observed"]} contracts, {checks["tests"]["observed"]} test references.',
                   evidence=summary,
                   recommendation=profile['next'])
    report.metrics.update({'owners_declared':len(PROFILES),'owners_observed':len(found),
                           'owners_missing':len(missing),'source_inventory_sha256':index['sha256'],
                           'contracts_observed':sum(x.get('counts',{}).get('contracts',{}).get('observed',0) for x in entries),
                           'tests_referenced':sum(x.get('counts',{}).get('tests',{}).get('observed',0) for x in entries),
                           'runtime_interfaces_executed':0})
    for bid,producer,consumer,name,needed in BOUNDARIES:
        role_presence={role:role in found for role in (producer,consumer)}
        status='WARN' if all(role_presence.values()) else 'BLOCKED'
        report.add('daat.links.boundary.'+bid,status,'handoffs',
                   f'{name}: '+('both static owner endpoints found; no bilateral execution.' if status=='WARN' else 'an endpoint is absent; exchange cannot be checked.'),
                   evidence={'producer':producer,'consumer':consumer,'owner_presence':role_presence,
                             'executed':False,'qualified':False},
                   recommendation=needed)
    report.add('daat.links.custody_to_semantics','WARN','handoffs',
               'Source receipt, custody receipt, access authorization, semantic validation and publish permission are five distinct controls.',
               evidence={'source_receipt_signature':'NOT_VERIFIED','custody_receipt_signature':'UNSIGNED_BY_OWNER_DOCS',
                         'authentication_checked_by_D11':False,'semantic_import_checked_by_D11':False},
               recommendation='Run owner-specific bilateral fixtures and obtain scoped signed admission evidence. No automatic canonical writes.')
