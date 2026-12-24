# Evidence qualification — Daat_Diag 1.2

**This file documents a diagnostic evidence envelope, NOT an adopted Interaction Kernel / Kristal wire contract.** It never grants owner privileges or authorizes publication. Exact owner revisions, independent signed approvals, actual positive/negative fixtures and release permission are separate decisions.

## Default behavior

No evidence directory is configured. All owner qualification gates remain `BLOCKED` even if bytes, tests and local markers agree. Do **not** create a dummy `PASS` claim to silence the diagnostic.

## Opt-in signed evidence

Place approved, sensitive qualification records outside source checkouts in a private directory with restricted ACLs and set `qualification.private_directory` in `levelupdiag.config.local.json`. It must contain:

- `trusted-keys.json`, schema `daat-diag.trusted-keys/1`, with `keys` keyed by signer ID. Each entry contains `owner`, `public_key_base64` (raw 32-byte Ed25519 public key), and `sha256` (SHA-256 of those raw key bytes). **Provision and verify these keys independently**, not from the same submitted claims package.
- `claims.json`, schema `daat-diag.qualification-claims/1`, with `claims` array. Every claim is `daat-diag.owner-claim/1`, has a named `gate`, `status: qualified`, a precise `contract_id`, `issued_at`, `expires_at`, `scope: diagnostic-evidence-only`, `owner_revisions` (actual checkout commit SHA per required owner), `evidence`, and `signatures`.
- Each `evidence` entry has `kind: positive` or `negative`, safe relative `path`, and exact SHA-256; each JSON fixture must contain `status: PASS`, the same `gate`, and producer/consumer revisions that belong to the claim's pinned owner revisions. Both kinds are mandatory.
- Each `signatures` entry contains a trusted `key_id` and Base64 Ed25519 `signature_base64` over the canonical UTF-8 JSON encoding of the claim **excluding `signatures`** (`sort_keys`, no spaces, no NaN). Every gate requires signatures from *all* listed owners. The optional Python package `cryptography` must be installed to validate those signatures. Missing dependency fails closed.

The `D13` report lists required owners and precise gaps. A valid signature only means the attesting party signed those bytes under the configured trust anchor. It does **not** establish that the anchor was correctly provisioned, nor does it prove a deployed live service is available.

## Gate map

| Gate | Required owner attestations |
|---|---|
| `framework_dik_draft` | Kristal-Framework, diK, Kristal-Authoring-Kit |
| `ik_generic_ingress` | Interaction-Kernel, Daat |
| `kit_receiver` | Kristal-Authoring-Kit, Daat |
| `konfid_host` | Konfid, Daat |
| `custody_authorization` | Mediatheque, Daat |
| `end_to_end` | Daat, Interaction-Kernel, Kristal-Authoring-Kit |
| `release_permission` | Kristal-Authoring-Kit, Kristal-Framework |
| `software_distribution` | Daat |
| `load_recovery` | Daat, Konfid |

The table is a **proposed local diagnostic governance policy**, subject to owner review; do not present it as already adopted by kOA or as an IK contract. A production deployment may need additional owners and independently protected trust anchors.

## Report verification

`python daat_diag.py verify-run .daat_diag/runs/<run-id>/summary.json` checks SHA-256 of every level output and the summary, recalculates verdicts and functional stages, and rejects inconsistent records. Local hashes make accidental alteration detectable against the generated integrity envelope; **an adversary able to rewrite the envelope too can still forge the whole set**. Obtain detached owner signatures or an independent log for external trust.
