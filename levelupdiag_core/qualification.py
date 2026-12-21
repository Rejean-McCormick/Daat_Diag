"""Independent, opt-in, offline owner evidence verification.

This is a diagnostic evidence protocol, NOT an Interaction Kernel/Kristal wire contract.
Unsigned JSON, local SHA-256 or diagnostic checkouts NEVER grant owner authority.
"""
from __future__ import annotations

import base64
import binascii
import hashlib
import json
import re
from datetime import datetime, timezone
from pathlib import Path

GATES = {
    'framework_dik_draft': {
        'owners': ('Kristal-Framework', 'diK', 'Kristal-Authoring-Kit'),
        'purpose': 'Exact Framework/Kit/diK compatibility qualification',
    },
    'ik_generic_ingress': {
        'owners': ('Interaction-Kernel', 'Daat'),
        'purpose': 'Adopted generic versioned IK ingress and receiver conformance',
    },
    'kit_receiver': {
        'owners': ('Kristal-Authoring-Kit', 'Daat'),
        'purpose': 'Approved Kit proposal receiver, semantic and negative fixtures',
    },
    'konfid_host': {
        'owners': ('Konfid', 'Daat'),
        'purpose': 'Authenticated host, policy enforcement and durable owner audit',
    },
    'custody_authorization': {
        'owners': ('Mediatheque', 'Daat'),
        'purpose': 'Source-reference admission, permissions and custody fixtures',
    },
    'end_to_end': {
        'owners': ('Daat', 'Interaction-Kernel', 'Kristal-Authoring-Kit'),
        'purpose': 'Exact-input end-to-end producer/consumer positive, negative and replay tests',
    },
    'release_permission': {
        'owners': ('Kristal-Authoring-Kit', 'Kristal-Framework'),
        'purpose': 'Separate explicit publication and activation authority',
    },
    'software_distribution': {
        'owners': ('Daat',),
        'purpose': 'Qualified signed installer, rollback and supported-platform artifacts',
    },
    'load_recovery': {
        'owners': ('Daat', 'Konfid'),
        'purpose': 'Qualified load, interruption, multi-tenant containment and recovery evidence',
    },
}
HEX = re.compile(r'^[0-9a-f]{64}$')


class QualificationError(ValueError):
    pass


def canonical_bytes(value):
    return json.dumps(value, sort_keys=True, ensure_ascii=False, separators=(',', ':'), allow_nan=False).encode('utf-8')


def _safe_json(path: Path, base: Path, limit: int = 2_000_000):
    """Confine all evidence to an explicit private folder, refusing linked inputs."""
    if path.is_symlink() or not path.resolve().is_relative_to(base.resolve()):
        raise QualificationError('evidence path escapes trusted private directory')
    if not path.is_file() or path.stat().st_size > limit:
        raise QualificationError('missing/oversized qualification document')
    return json.loads(path.read_text(encoding='utf-8-sig'))


def _when(value):
    if not isinstance(value, str): raise QualificationError('invalid time')
    try:
        t = datetime.fromisoformat(value.replace('Z', '+00:00'))
        if t.tzinfo is None: raise ValueError()
        return t.astimezone(timezone.utc)
    except ValueError as exc:
        raise QualificationError('invalid or naive signed timestamp') from exc


def _verify_ed25519(pub: bytes, sig: bytes, message: bytes):
    try:
        from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PublicKey
    except ImportError as exc:
        raise QualificationError('cryptography package required for signed owner evidence') from exc
    try:
        Ed25519PublicKey.from_public_bytes(pub).verify(sig, message)
    except Exception as exc:
        raise QualificationError('owner signature verification failed') from exc


def _git_revisions(cfg):
    """Read source evidence revisions without running owner code or Git hooks."""
    from levels.daat_common import inventory
    paths = inventory(cfg)['paths']
    revisions = {}
    for name, path in paths.items():
        head = path / '.git' / 'HEAD'
        # Git checkout revision is verified by git via a bounded, read-only command.
        # For archive snapshots without .git, no owner revision can be qualified.
        if not head.is_file(): continue
        from levelupdiag_core.commands import run_command
        try:
            result = run_command(['git', '-c', 'core.hooksPath=/dev/null', 'rev-parse', '--verify', 'HEAD'],
                                 cwd=path, timeout_seconds=8, capture_limit_kb=2)
            sha = result['stdout_tail'].strip().lower()
            if result['exit_code'] == 0 and re.fullmatch(r'[0-9a-f]{40,64}', sha):
                revisions[name] = sha
        except (OSError, ValueError):
            pass
    return revisions


def evaluate(cfg):
    """Verify opt-in multisigner claims against pinned checkouts and evidence bytes.

    All problems deny qualification; malformed/fraudulent evidence is distinguishable
    from merely missing evidence. Configured trust roots require out-of-band vetting.
    """
    opts = cfg.get('qualification', {})
    dirname = opts.get('private_directory')
    if not dirname:
        return {gate: ('BLOCKED', 'No trusted owner evidence configured.', {}) for gate in GATES}
    base = Path(dirname).expanduser()
    if not base.is_absolute():
        base = Path(cfg['_tool_root']) / base
    base = base.resolve()
    try:
        if not base.is_dir(): raise QualificationError('configured evidence directory missing')
        keys = _safe_json(base / 'trusted-keys.json', base)
        doc = _safe_json(base / 'claims.json', base)
        if keys.get('schema') != 'daat-diag.trusted-keys/1' or doc.get('schema') != 'daat-diag.qualification-claims/1':
            raise QualificationError('unsupported qualification document version')
        trust = keys.get('keys'); claims = doc.get('claims')
        if not isinstance(trust, dict) or not isinstance(claims, list) or len(claims)>100:
            raise QualificationError('invalid key/claim set')
        revisions = _git_revisions(cfg)
    except (OSError, ValueError, TypeError, KeyError) as exc:
        return {gate: ('BLOCKED', 'Owner evidence cannot be verified: '+str(exc), {}) for gate in GATES}

    found = {}
    for claim in claims:
        if not isinstance(claim, dict): continue
        gate = claim.get('gate')
        if gate not in GATES: continue
        if gate in found:
            found[gate] = ('FAIL', 'Duplicate signed evidence for this gate.', {})
            continue
        try:
            body = {k:v for k,v in claim.items() if k != 'signatures'}
            if body.get('schema') != 'daat-diag.owner-claim/1' or body.get('status') != 'qualified':
                raise QualificationError('claim does not declare qualified evidence')
            if body.get('gate') != gate or not isinstance(body.get('contract_id'), str) or len(body['contract_id']) < 8:
                raise QualificationError('missing exact owner contract reference')
            issued, expiry = _when(body.get('issued_at')), _when(body.get('expires_at'))
            now = datetime.now(timezone.utc)
            if issued > now or expiry <= now or expiry <= issued:
                raise QualificationError('signed claim is future-dated or expired')
            if body.get('scope') != 'diagnostic-evidence-only':
                raise QualificationError('claim scope must not impersonate publication permission')
            pins = body.get('owner_revisions')
            if not isinstance(pins, dict):raise QualificationError('missing owner revision pins')
            owners = GATES[gate]['owners']
            for owner in owners:
                rev = revisions.get(_owner_role(owner))
                if not rev or pins.get(owner) != rev:
                    raise QualificationError('missing or mismatched checkout revision for '+owner)
            ev = body.get('evidence')
            if not isinstance(ev, list) or not ev or len(ev)>50:raise QualificationError('bilateral evidence is required')
            positive = negative = False
            for item in ev:
                if not isinstance(item, dict):raise QualificationError('invalid evidence entry')
                rel = item.get('path')
                if not isinstance(rel, str) or not rel or Path(rel).is_absolute() or '..' in Path(rel).parts:
                    raise QualificationError('unsafe fixture path')
                p = base / rel
                if p.is_symlink() or not p.resolve().is_relative_to(base) or not p.is_file() or p.stat().st_size>2_000_000:
                    raise QualificationError('fixture missing, linked or oversized')
                sha = hashlib.sha256(p.read_bytes()).hexdigest()
                if not HEX.fullmatch(item.get('sha256', '')) or sha != item['sha256']:
                    raise QualificationError('bilateral fixture digest mismatch')
                result = _safe_json(p, base)
                if result.get('status') != 'PASS' or result.get('gate') != gate:
                    raise QualificationError('fixture contains wrong outcome or gate')
                if result.get('producer_revision') not in pins.values() or result.get('consumer_revision') not in pins.values():
                    raise QualificationError('fixture does not bind two pinned owner revisions')
                if item.get('kind') == 'positive':positive=True
                if item.get('kind') == 'negative':negative=True
            if not positive or not negative:
                raise QualificationError('positive and negative bilateral fixtures both required')
            signatures = claim.get('signatures', [])
            if not isinstance(signatures, list):raise QualificationError('invalid signatures list')
            approved_owners = set()
            for sig in signatures:
                if not isinstance(sig, dict):raise QualificationError('invalid signature entry')
                kid = sig.get('key_id'); entry = trust.get(kid)
                if not isinstance(entry, dict) or entry.get('owner') not in owners:
                    raise QualificationError('untrusted or wrong-owner key')
                if entry['owner'] in approved_owners:
                    raise QualificationError('duplicate signer owner')
                raw = base64.b64decode(entry.get('public_key_base64', ''), validate=True)
                if len(raw)!=32 or hashlib.sha256(raw).hexdigest()!=entry.get('sha256'):
                    raise QualificationError('trust anchor fingerprint mismatch')
                sig_raw = base64.b64decode(sig.get('signature_base64', ''), validate=True)
                if len(sig_raw)!=64:raise QualificationError('malformed Ed25519 signature')
                _verify_ed25519(raw, sig_raw, canonical_bytes(body))
                approved_owners.add(entry['owner'])
            if set(owners) != approved_owners:raise QualificationError('all required owners have not signed')
            found[gate] = ('PASS', 'Exact pinned, signed, positive+negative owner evidence verified; no runtime publication grant.',
                           {'contract_id':body['contract_id'],'owners':sorted(approved_owners),'evidence_count':len(ev)})
        except (ValueError, TypeError, KeyError, binascii.Error) as exc:
            found[gate] = ('FAIL', 'Invalid owner qualification claim: '+str(exc), {})
    return {gate:found.get(gate, ('BLOCKED', 'Owner-qualified signed evidence not supplied.', {'required_owners':list(GATES[gate]['owners'])})) for gate in GATES}


def _owner_role(name):
    mapping = {'Daat':'daat','Interaction-Kernel':'ik','Kristal-Framework':'framework',
               'Kristal-Authoring-Kit':'kit','diK':'dik','Konfid':'konfid',
               'Mediatheque':'mediatheque'}
    return mapping[name]
