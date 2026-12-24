"""Inspect concrete noncanonical protections; no creation or semantic approval."""
from __future__ import annotations
from pathlib import Path
from .daat_common import parse_json, inventory, ReadError

SEMANTIC_PROHIBITIONS=['mint_KQ_KP_KA_KS','activate','publish','write_owner_workspace']

def run(cfg,report):
    root=Path(cfg['_target_root'])
    try:
        schema=parse_json(root,'contracts/daat/kristal-review-handoff.prototype.schema.json')
        props=schema['properties'];required=set(schema['required'])
        # semantic_identity belongs to a candidate, not to the parent proposal
        conditions=(schema.get('additionalProperties') is False and
                    {'owner_contract','owner_approval','publication_authorized','ik_ingress_approved','prohibited_effects'}.issubset(required) and
                    props['owner_contract'].get('type')=='null' and
                    props['owner_approval'].get('type')=='null' and
                    props['publication_authorized'].get('const') is False and
                    props['ik_ingress_approved'].get('const') is False and
                    props['prohibited_effects'].get('const')==SEMANTIC_PROHIBITIONS and
                    schema.get('$defs',{}).get('candidate',{}).get('properties',{}).get('semantic_identity',{}).get('type')=='null')
        report.add('daat.semantic.prototype_fail_closed','PASS' if conditions else 'FAIL','semantic',
                   'Prototype schema forbids owner authority, semantic ID minting and publication.' if conditions
                   else 'Noncanonical schema constraints are missing or broadened.')
        # Require actual JSON Schema validators to test accepts/rejects, not invented homebrew validation.
        try:
            import jsonschema
            jsonschema.Draft202012Validator.check_schema(schema)
            report.add('daat.semantic.schema_validator','PASS','semantic','Draft 2020-12 schema validated by jsonschema.',
                       evidence={'validator_version':'Draft202012Validator'})
        except ImportError:
            report.add('daat.semantic.schema_validator','WARN','semantic','jsonschema not installed: schema runtime validation not exercised.')
        except Exception as exc:
            report.add('daat.semantic.schema_validator','FAIL','semantic','Invalid JSON Schema.',evidence=type(exc).__name__)
    except (OSError,ReadError,ValueError,TypeError,KeyError):
        report.add('daat.semantic.prototype_fail_closed','BLOCKED','semantic','Exact Daat prototype schema unavailable.')
    try:
        owner=inventory(cfg)['paths']; ar=owner.get('arketype')
        if ar and ar.is_dir():
            folder=ar/'archetypes'
            files=sorted(p for p in folder.glob('*.json') if p.is_file() and not p.is_symlink()) if folder.is_dir() else []
            ids=set();slugs=set(); invalid=[]
            for f in files:
                try:
                    entry=parse_json(ar, 'archetypes/'+f.name, limit=200_000)
                    ident, slug = entry.get('id'), entry.get('slug')
                    if (not isinstance(ident,str) or not isinstance(slug,str) or
                        entry.get('kind') != 'open_archetype_not_standard' or
                        entry.get('canonical_claims_in_template') is not False or
                        entry.get('contract_status') != 'not_defined' or
                        ident in ids or slug in slugs):
                        invalid.append(f.name)
                    ids.add(ident);slugs.add(slug)
                except (ReadError, OSError, ValueError, TypeError, AttributeError):
                    invalid.append(f.name)
            expected={'ARK-'+str(n).zfill(2) for n in range(1,20)}
            good=len(files)==19 and ids==expected and not invalid
            report.add('daat.semantic.arketype_design','PASS' if good else 'WARN','semantic',
                       'Noncanonical Arketype JSON design descriptors inspected (not a Kit build).',
                       evidence={'observed_templates':len(files),'expected':19,
                                 'unique_id_count':len(ids),'missing_ids':sorted(expected-ids),
                                 'invalid_descriptors':invalid[:30]},
                       recommendation='Confirm the 19 archetypes/*.json descriptors and design-only flags.' if not good else None)
        else:
            report.add('daat.semantic.arketype_design','BLOCKED','semantic','Arketype repository unavailable.')
    except (OSError,ValueError):
        report.add('daat.semantic.arketype_design','BLOCKED','semantic','Could not read design archetypes.')
    from levelupdiag_core.qualification import evaluate
    q=evaluate(cfg)
    proven=all(q.get(gate,('BLOCKED',))[0]=='PASS' for gate in ('framework_dik_draft','kit_receiver','end_to_end'))
    report.add('daat.semantic.canonical_graph','PASS' if proven else 'BLOCKED','semantic',
               'Signed owner attestations cover exact Kit/semantic fixtures; no graph constructed by this level.' if proven
               else 'Exact Kit-authored KQ/KP/KA/KS new state and bilateral negative fixtures are not owner-qualified. '
                    'Wikidata and lexical similarity do not imply exactMatch.')
