# DaAT_Diag 1.1.0 — Validation and release limitations

**Artifact:** updated standalone application `DaAT_Diag/` (not DaAT itself).

## Source basis

- Original independent DaAT_Diag 1.0 ZIP supplied in the conversation.
- kOA owner source code as provided in `SmartDump_20261113_191237.zip`.
- DaAT 0.4.2 drop previously delivered in this conversation (used in the throwaway validation workspace because the SmartDump's DaAT snapshot is historical).
- The shared Framework / Kit / diK / IK contracts have **not** been edited.

## Tests performed

- Internal Python `unittest` regression suite: **18 tests passed**. Includes report mutation, false-verdict prevention, shadow-copy safety, absent evidence refusal and real two-owner Ed25519 signing/tampering.
- Campaign `complet` exercised against a disposable repository layout reconstructed from the supplied owner snapshots and DaAT 0.4.2. All diagnostic levels returned structured results; the expected overall verdict was **BLOCKED**, not `PASS`.
- Within the campaign, D14 executed DaAT's existing pytest, owner contract check and Markdown link check on a temporary copy. D15 exercised the synthetic CSV → preview → review → noncanonical handoff and tamper refusal on a temporary copy.
- `verify-run` successfully rechecked 19 report files, the campaign summary, derived functional stage statuses, byte hashes and recomputed verdict.
- No owner runtime was contacted, no real Kristal was constructed and no publication was attempted.

## Expected validation boundaries

| Area | Outcome | Meaning |
|---|---|---|
| Local diagnostics installation | PASS (N00) | Files matched this package's SHA-256 list; not a signed release |
| C0 owner paths | PASS (D08) | Source locations were found from C0 inventory; not authority |
| Framework/Kit/dik | Mixed PASS/WARN (D09) | Exact local bytes can agree, but diK draft compatibility is not owner-qualified |
| IK contract baseline | PASS (D10) | Local v6 contracts only; no adopted generic external ingress |
| Local DaAT tests and CSV fixture | WARN-level with PASS subtests (D14/D15) | Tests succeeded but cannot claim a real owner integration |
| Owner qualification and canonical authoring | BLOCKED (D13/D17/D18) | No signed, pinned, owner-qualified bilateral evidence provided |
| Universal remote sources & production | BLOCKED (D16/D19) | Real remote connectors, host security, installers and load/recovery are not verified |

## Security note

- Test code runs on an independently copied, bounded checkout, not the original source tree. The check monitors ordinary files inside DaAT before/after, including previously untracked files, and flags changes; it does not restore or delete user files.
- There is **no OS-level sandbox**. Untrusted executable code must run in a separately restricted VM/container with network controls.
- SHA-256 integrity documents are not signatures. The qualification feature only accepts Ed25519 evidence under separately provisioned public keys; none are included in the package.
- The original LevelUpDiag/OrgoDiag code provenance is credited. Its public redistribution rights are not established here.

## Conclusion

**DaAT_Diag 1.1.0 is ready as an offline/localhost operator diagnostic for the provided source baseline. It is not a certification of the complete DaAT-to-Kristal production chain.**
