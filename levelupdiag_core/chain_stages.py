"""Six independent chain readings; never infer release from local success."""
from __future__ import annotations
STAGES = (
 ('S01','Acquisition / connecteurs',('daat.code.present','daat.sources.reader.common'),('daat.sources.live_connectors',)),
 ('S02','Conservation des preuves',('daat.links.mediatheque','daat.bilateral.hop_01.markers'),('daat.acceptance.custody_authorization',)),
 ('S03','Mapping / interprétation',('daat.proposals.handoff_schema','daat.semantic.prototype_fail_closed'),('daat.acceptance.framework_dik_draft',)),
 ('S04','Revue et transfert non canonique',('daat.proposals.code.review','daat.proposals.code.handoff'),('daat.acceptance.ik_generic_ingress',)),
 ('S05','Construction Kristal (Kit)',('daat.contracts.framework_kit','daat.contracts.dik'),('daat.acceptance.kit_receiver','daat.acceptance.end_to_end')),
 ('S06','Publication / activation',('daat.contracts.framework_kit',),('daat.acceptance.release_permission','daat.acceptance.konfid_host')),
)

BRIDGE_STAGES = (
 ('S01','Registre et choix des accès',('daat.bridge.catalog','daat.bridge.route_default_denies_medium','daat.bridge.route_default_denies_philpapers')),
 ('S02','Import local et dossier ChatGPT',('daat.bridge.synthetic_disclosure','daat.bridge.synthetic_integrity')),
 ('S03','Provenance, droits et exclusions',('daat.bridge.rights_denied_rejection','daat.bridge.rights_expired_rejection','daat.bridge.rights_revoked_rejection','daat.bridge.path_escape_rejection')),
 ('S04','Boucle ChatGPT et citations',('daat.bridge.chatgpt_citation_valid','daat.bridge.chatgpt_invented_quote_rejected','daat.bridge.chatgpt_unknown_fragment_rejected')),
 ('S05','Traitement de lots',('daat.bridge.batch_integrity',)),
 ('S06','Sécurité réseau et accès externes',('daat.bridge.network_guards_without_io','daat.bridge.live_provider_qualification')),
)

def bridge_stages(results):
    facts={f['id']:f['verdict'] for r in results for f in r.get('findings',[]) if isinstance(f,dict) and 'id' in f}
    output=[]
    for id,name,checks in BRIDGE_STAGES:
        states={k:facts.get(k,'NOT_RUN') for k in checks}
        vals=list(states.values())
        if 'FAIL' in vals or 'ERROR' in vals:state='FAIL'
        elif 'BLOCKED' in vals or 'NOT_RUN' in vals:state='BLOCKED'
        elif 'WARN' in vals:state='PARTIAL'
        else:state='LOCAL_VERIFIED'
        output.append({'id':id,'name':name,'status':state,'local_checks':states,
                       'owner_gates':{},'published':False,'activated':False,
                       'note':'Vérification locale non canonique; ChatGPT n’est pas contacté. Les droits et l’accès fournisseur sont qualifiés séparément.'})
    return output

def chain_stages(results):
    if any(r.get('level_id','').startswith('B2') for r in results):
        return bridge_stages(results)
    status={f['id']:f['verdict'] for r in results for f in r.get('findings',[]) if isinstance(f,dict) and 'id' in f}
    response=[]
    for sid,name,local,gates in STAGES:
        local_states={key:status.get(key,'NOT_RUN') for key in local}
        auth_states={key:status.get(key,'NOT_RUN') for key in gates}
        if all(v=='PASS' for v in auth_states.values()) and all(v=='PASS' for v in local_states.values()):
            state='OWNER_EVIDENCE_VERIFIED'
        elif any(v=='FAIL' for v in (*auth_states.values(),*local_states.values())):
            state='FAIL'
        elif all(v=='PASS' for v in local_states.values()):
            state='PARTIAL'
        else:
            state='BLOCKED' if any(v in ('BLOCKED','FAIL','ERROR','NOT_RUN') for v in local_states.values()) else 'PARTIAL'
        response.append({'id':sid,'name':name,'status':state,'local_checks':local_states,
                         'owner_gates':auth_states,'published':False,'activated':False,
                         'note':'Signed evidence verification never itself writes, publishes or activates a Kristal.'})
    return response
