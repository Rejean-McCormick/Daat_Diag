# DaAT_Diag — corrective update aligned with DaAT 0.4.3

- D17 counts `archetypes/*.json` (the actual 19 source metadata descriptors), checks ARK-01..ARK-19 and their noncanonical flags. Directory count was an erroneous detector.
- N06 recognizes only the exact inert string fixture in `tests/test_onramp_git.py`; other PEM patterns still require human review. This is a scoped classification, not a general secrets-ignore rule.
- D15 executes the DaAT `kristal-local-chain-audit` on a disposable checkout and checks that it never claims owner admission.
- D07/D12 discover the new DaAT local audit. Missing this version is reported, not silently qualified.
- Real bilateral owner grants, source custody and canonical Kit build still remain gated by qualified signed evidence.
