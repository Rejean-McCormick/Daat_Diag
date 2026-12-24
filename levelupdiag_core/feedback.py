"""Evidence-first, deterministic, safe-to-share developer feedback package.

Produces a detailed human log and machine-readable action inventory. Only data
already in diagnostic reports is exported; owner document/source bytes are NEVER
included. Local checks are not owner attestation or production qualification.
"""
from __future__ import annotations

import json
from pathlib import Path
from .util import redact

SCHEMA='daat-diag.feedback/1'
MAX_FINDINGS=2500
OWNER_FOR_LEVEL={
    'D07':'Daat','D08':'kOA-Digital-Ecosystem','D09':'Kristal-Framework / Kit / diK',
    'D10':'Interaction-Kernel','D11':'owner repositories','D12':'Daat',
    'D13':'multiple owner approvals','D14':'Daat','D15':'Daat',
    'D16':'Daat / source adapter owners','D17':'Kristal-Framework / Kit / diK',
    'D18':'bilateral producer/consumer owners','D19':'Konfid / deployment owners',
    'B20':'Daat / catalogue sources','B21':'Daat / routage',
    'B22':'Daat / export de contexte','B23':'Daat / permissions',
    'B24':'Daat / revue IA','B25':'Daat / batch',
    'B26':'Daat / responsable accès externes',
}
PRIORITY={'FAIL':'P0','ERROR':'P0','CONFIG_ERROR':'P0','INFRA_ERROR':'P0',
          'BLOCKED':'P0','WARN':'P1','PARTIAL':'P1','SKIP':'P2','PASS':'OBSERVED'}
SEVERITY={'ERROR':0,'CONFIG_ERROR':0,'INFRA_ERROR':0,'FAIL':1,'BLOCKED':2,
          'WARN':3,'PARTIAL':3,'SKIP':4,'PASS':5}


def _safe_string(value,limit=30000):
    s=redact(str(value))
    if len(s)>limit:
        return s[:limit]+f' ... [truncated to {limit} characters]'
    return s


def _safe_evidence(value):
    """Keep fields and precise digests but scrub secret-looking report text."""
    if isinstance(value,dict):
        # Refuse unbounded nested sources and obvious secret keys.
        out={}
        for i,(k,v) in enumerate(value.items()):
            if i>=160:out['__truncated__']=True;break
            if any(x in str(k).lower() for x in ('password','api_key','secret','private_key','access_token')):
                out[str(k)]='<REDACTED>'
            else:out[str(k)]=_safe_evidence(v)
        return out
    if isinstance(value,(list,tuple)):
        seq=[_safe_evidence(v) for v in value[:160]]
        if len(value)>160:seq.append({'truncated_entries':len(value)-160})
        return seq
    if isinstance(value,str):return _safe_string(value)
    if isinstance(value,(int,float,bool)) or value is None:return value
    return _safe_string(value)


def previous_snapshot(summary, records):
    """Snapshot minimal statuses for future delta comparison (no raw source data)."""
    return {'run_id':summary.get('run_id'), 'target_repo_root':summary.get('target_repo_root'),
            'verdict':summary.get('verdict'),
            'levels':{r['level_id']:{'verdict':r['verdict'],
                      'findings':{f['id']:f['verdict'] for f in r.get('findings',[]) if 'id' in f}}
                      for r in records}}


def _changes(previous, current):
    if not previous or previous.get('target_repo_root')!=current.get('target_repo_root'):
        return {'baseline_available':False,'changes':[],
                'note':'No verified preceding campaign with the same target was available.'}
    out=[]
    prev=previous.get('levels',{})
    for lid, row in current.get('levels',{}).items():
        p=prev.get(lid,{})
        if p.get('verdict') and p['verdict']!=row['verdict']:
            out.append({'level':lid,'finding_id':None,'before':p['verdict'],'after':row['verdict'],'kind':'level_transition'})
        for fid,status in row.get('findings',{}).items():
            earlier=p.get('findings',{}).get(fid)
            if earlier and earlier!=status:
                out.append({'level':lid,'finding_id':fid,'before':earlier,'after':status,'kind':'finding_transition'})
            elif earlier is None:
                out.append({'level':lid,'finding_id':fid,'before':None,'after':status,'kind':'new_finding'})
        for fid,status in p.get('findings',{}).items():
            if fid not in row.get('findings',{}):
                out.append({'level':lid,'finding_id':fid,'before':status,'after':None,'kind':'finding_disappeared_not_necessarily_resolved'})
    return {'baseline_available':True,'previous_run_id':previous.get('run_id'),
            'previous_verdict':previous.get('verdict'),'changes':out[:500],
            'change_count':len(out),
            'note':'Missing findings may reflect a different campaign; absence alone is not proof of correction.'}


def build_feedback(summary,records,prior=None):
    if sum(len(x.get('findings',[])) for x in records)>MAX_FINDINGS:
        raise ValueError('Too many findings to export safely')
    legacy=summary.get('standard')=='DaAT_Diag'
    detailed=[];actions=[];owners=[]
    for level in records:
        lid=level['level_id']
        issues=[]
        for item in level.get('findings',[]):
            fid=str(item.get('id','unknown'))
            owner=OWNER_FOR_LEVEL.get(lid,'DaAT diagnostic' if legacy else 'Daat diagnostic')
            if legacy and lid in {f'B{n}' for n in range(20,27)}:
                owner=owner.replace('Daat /','DaaT /',1)
            if lid=='D11' and fid.startswith('daat.links.'):
                ev=item.get('evidence') or {}
                if fid.startswith('daat.links.boundary.') and isinstance(ev,dict):
                    owner=str(ev.get('producer','?'))+' → '+str(ev.get('consumer','?'))
                elif fid=='daat.links.custody_to_semantics':
                    owner='Skope / Médiathèque / DaAT / Kit' if legacy else 'Skope / Médiathèque / Daat / Kit'
                else:
                    role=fid.removeprefix('daat.links.').split('.')[0]
                    owner=str(ev.get('owner') or role) if isinstance(ev,dict) else role
            entry={'id':fid,'verdict':item.get('verdict','ERROR'),
                   'category':item.get('category',''),
                   'message':_safe_string(item.get('message','')),
                   'owner':owner,'recommendation':_safe_string(item.get('recommendation') or ''),
                   'evidence':_safe_evidence(item.get('evidence')),
                   'path':_safe_string(item.get('path','')) if item.get('path') else None,
                   'data':_safe_evidence(item.get('data')) if 'data' in item else None}
            issues.append(entry)
            if entry['verdict'] not in ('PASS',):
                actions.append({'id':entry['id'],'level':lid,'priority':PRIORITY.get(entry['verdict'],'P1'),
                                'verdict':entry['verdict'],'owner':owner,
                                'problem':entry['message'],
                                'next_action':entry['recommendation'] or
                                'Review level report and request exact producer/consumer evidence.',
                                'evidence':entry['evidence']})
            if (lid=='D11' and fid.startswith('daat.links.') and
                isinstance(entry['evidence'],dict) and 'primary_anchor' in entry['evidence']):
                owners.append({'role':fid.removeprefix('daat.links.'),'verdict':entry['verdict'],
                               'observed':entry['evidence']})
        detailed.append({'id':lid,'name':level.get('level_name',''),
                         'verdict':level['verdict'],'purpose':level.get('purpose',''),
                         'metrics':_safe_evidence(level.get('metrics',{})),
                         'findings':issues})
    actions.sort(key=lambda a:(SEVERITY.get(a['verdict'],3),a['level'],a['id']))
    local={'run_id':summary['run_id'],'target_repo_root':summary.get('target_repo_root'),
           'verdict':summary['verdict'],'levels':{r['level_id']:{'verdict':r['verdict'],
           'findings':{f['id']:f['verdict'] for f in r.get('findings',[])}} for r in records}}
    delta=_changes(prior,local)
    return {'schema':SCHEMA,'standard':summary.get('standard','Daat_Diag'),
            'run_id':summary['run_id'],'selection':summary.get('selection'),
            'started_at':summary.get('started_at'),'ended_at':summary.get('ended_at'),
            'target_repo_root':summary.get('target_repo_root'),
            'verdict':summary.get('verdict'),'counts':summary.get('counts'),
            'security_disclaimer':'Local static/filesystem and synthetic observations, no source-byte authorization, owner attestation, production approval, publication or activation. Report checksums are not a signature.',
            'coverage':{'levels_present':len(detailed),'findings':sum(len(x['findings']) for x in detailed),
                        'actions':len(actions),'observed_repository_interfaces':len(owners)},
            'chain_stages':summary.get('chain_stages',[]),
            'target_protection':_safe_evidence(summary.get('target_protection')),
            'owners':owners,'actions':actions,'delta':delta,'levels':detailed}


def _cell(value):return _safe_string(value,3000).replace('|','\\|').replace('\n',' ')


def render_markdown(feedback):
    f=feedback;out=[f'# {f["standard"]} — Rapport de feedback {f["run_id"]}',
       '',f'**Campagne :** `{f["selection"]}`  |  **Verdict :** `{f["verdict"]}`',
       f'**Dépôt :** `{f["target_repo_root"]}`',
       f'**Début :** {f["started_at"]}  |  **Fin :** {f["ended_at"]}',
       '', '**Limites :** '+f['security_disclaimer'],'',
       '## Vue synthétique', '',
       f'- Niveaux : {f["coverage"]["levels_present"]}',
       f'- Observations : {f["coverage"]["findings"]}',
       f'- Actions ouvertes : {f["coverage"]["actions"]}',
       f'- Interfaces de dépôt documentées : {f["coverage"]["observed_repository_interfaces"]}',
       '','## Étapes de la chaîne','',
       '| Étape | Statut | Verrous propriétaires |','|---|---|---|']
    for s in f['chain_stages']:
        locks=', '.join(k+'='+v for k,v in s.get('owner_gates',{}).items())
        out.append(f'| {_cell(s["name"])} | `{s["status"]}` | {_cell(locks)} |')
    out+=['','## Actions prioritaires','',
          '| Priorité | Niveau | Propriétaire | État | Prochaine action |',
          '|---|---|---|---|---|']
    for a in f['actions']:
        out.append(f'| {a["priority"]} | {a["level"]} | {_cell(a["owner"])} | {a["verdict"]} | {_cell(a["next_action"])} |')
    out+=['','## Évolution depuis le précédent diagnostic','',f['delta']['note'],'']
    if f['delta']['baseline_available']:
        out += [f'Ancien run : `{f["delta"].get("previous_run_id")}` · {f["delta"].get("change_count",0)} modifications observées.','']
        for ch in f['delta']['changes']:
            out.append(f'- `{ch["level"]}` / `{ch["finding_id"] or "niveau"}` : `{ch["before"]}` → `{ch["after"]}` ({ch["kind"]})')
    out+=['','## Inventaire des propriétaires et des interfaces (D11)','']
    for o in f['owners']:
        data=o['observed'] or {}
        out += [f'### {data.get("title") or o["role"]} — {o["verdict"]}','',
                f'- Dépôt : `{data.get("declared_root")}`',
                f'- Version observée : `{(data.get("version") or {}).get("value")}`',
                f'- Interface principale : `{(data.get("primary_anchor") or {}).get("path")}`',
                f'- Contrats référencés : `{(data.get("counts") or {}).get("contracts",{}).get("observed",0)}`',
                f'- Tests référencés : `{(data.get("counts") or {}).get("tests",{}).get("observed",0)}`',
                f'- Prochaine étape : {data.get("next_action","N/A")}',
                '']
        for kind, items in data.get('files',{}).items():
            if not items:continue
            out += [f'**{kind}**','']
            for item in items:
                digest=item.get('sha256') or 'not observed'
                out.append(f'- `{item["path"]}` — {"présent" if item.get("present") else "absent"}; SHA-256 `{digest}`')
            out.append('')
    out+=['','## Observations complètes par niveau','']
    for level in f['levels']:
        out += [f'### {level["id"]} — {level["name"]} [{level["verdict"]}]','']
        if level.get('metrics'):
            out+=['**Métriques :**','', '```json',json.dumps(level['metrics'],indent=2,ensure_ascii=False),'```','']
        for issue in level['findings']:
            out += [f'#### [{issue["verdict"]}] `{issue["id"]}`', '',issue['message'],'']
            if issue.get('recommendation'):out += ['**Action :** '+issue['recommendation'],'']
            if issue.get('path'):out += ['**Chemin :** `'+issue['path']+'`','']
            if issue.get('evidence') is not None:
                out += ['**Preuves/observations :**','', '```json',
                        json.dumps(issue['evidence'],indent=2,ensure_ascii=False),'```','']
            if issue.get('data') is not None:
                out += ['**Données de diagnostic :**','', '```json',
                        json.dumps(issue['data'],indent=2,ensure_ascii=False),'```','']
    out+=['','---','',
          'Ce document est une photographie technique reproductible des diagnostics exécutés, pas une autorisation de modifier ou publier des Kristals.','']
    return '\n'.join(out)
