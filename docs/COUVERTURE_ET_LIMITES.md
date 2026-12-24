# Daat_Diag 1.2 — Coverage and limits

The tool is an external, offline-first diagnostic. The 36 source families are a discovery taxonomy, not a claim of 36 implemented connectors. The local readers are not production-qualified third-party integrations.

| Layer | Diagnostics | Current proof ceiling |
|---|---|---|
| Static local environment | N00–N06 | Source presence, integrity, VCS/heuristic hygiene (not a security certification) |
| Daat code / kOA inventory | D07–D08 | Exact local paths, expected version, C0 inventory digest (not authority) |
| Owner schemas and contracts | D09–D12 | Framework/Kit pins, diK bytes, IK local baseline, prototype handoff guards |
| Owner qualification | D13 | Dynamic only with independent signer trust anchors, pinned revisions and positive/negative fixtures |
| Daat unit tests, synthetic CSV | D14–D15 | Runs on a disposable bounded copy; no real owner writes or canonical Kristal |
| Actual source reader inventory | D16 | Six local modules and their limitations; no live PhilPapers/Acomba/SQL/API claim |
| Semantics and design templates | D17 | Fail-closed prototype schema and Arketype inventory; canonical semantic build needs owner fixture |
| Cross-owner bilateral handoffs | D18 | Owner source markers and signed fixture evidence; no implicit endpoint deployment |
| Production and distribution | D19 | Current packaging, security and performance gaps, optionally owner-qualified evidence |

## Important distinctions

- `PASS` for file equality is **not** a functioning inter-repository handoff.
- `OWNER_EVIDENCE_VERIFIED` is a report of signed evidence validity; the diagnostic does **not** execute an owner action, publish or activate a Kristal.
- `BLOCKED` is the correct outcome when the exact owner contract and bilateral evidence are missing.
- `WARN` for source parser risk means real-world untrusted PDF, ZIP or model outputs still require independent hardening and isolation.
- Local tests run on a disposable copy, but their subprocesses remain normal OS processes. This tool does **not** enforce networking prohibition or provide a hostile-code sandbox. Run only trusted code; use a controlled VM/container for untrusted sources.
- `integrity.json` and SHA-256 report records protect against mismatches, **not an attacker that controls report files and their integrity envelope**.

## Remaining before claiming a universal Daat 1.0

Owner-adopted exact generic IK/Kit profiles, provenance-authorized Médiathèque source references, reviewed semantic mappings, real Konfid policy/PEP and audit, signed and pinned bilateral positive/negative tests, retry/resume/load evidence, public install/rollback, policy/licensing review, and public UX validation. Daat_Diag cannot replace those owner decisions.
