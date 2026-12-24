# Alignement Daat / Daat_Diag — 2026-12-24

[OWNER-DECISION] Nom humain normalisé : Daat. Identifiant machine inchangé : `daat`.
[PROPOSAL] Versions correctives : Daat 0.5.1 et Daat_Diag 1.4.1, à intégrer par le mainteneur.
[UPSTREAM-FACT] Déclaration de déploiement du 12 décembre : zéro connexion active déclarée, non observée. Aucune qualification réseau ou propriétaire. Les 89 profils / 36 familles restent des références de catalogue.

## Compatibilité
- Daat : `python -m daat.information_bridge.cli diagnose --summary` publie la version, le périmètre déclaré et l'observation distincte. Le schéma 1.0-local reste additif.
- B21 exécute cette commande sur une copie jetable, rapproche la version de la cible configurée et rejette les écarts de périmètre.
- CLI par défaut : `pont-local`. GUI : Pont local et Tout diagnostiquer (local). Nouvelle campagne `complet-local` (sans B26). Les campagnes `pont`, `complet`, `chaine` restent explicites, sans changement de qualification.
- Les contrats propriétaires, IDs, profils IK, noms de module, variables d'environnement, marqueurs et fichiers techniques FEEDBACK-DAAT restent compatibles. Vérification prévue pour l'ancien titre de feedback Daat et l'ancien standard des rapports Daat_Diag. Aucun autre dépôt du SmartDump modifié.
- Les index de capture d'origine sont retirés des nouveaux ZIP car ils décrivaient l'ancien instantané. Les manifestes SHA-256 de distribution sont recalculés; ce ne sont pas des signatures.
- Installation : extraire Daat dans `C:\mycode\Interaction-Kernel` et Daat_Diag dans `C:\mycode` (dossiers racines inclus), en conservant une sauvegarde de l'ancien checkout. Aucun rapport local, cache ou environnement virtuel inclus.

## Validation effectuée (Linux, code fourni)
[TESTED] `python -m unittest discover -s tests -q` dans Daat_Diag : 37 réussis.
[TESTED] `PYTHONPATH=src python -m daat verify-contracts` dans Daat : 9 fichiers de pin vérifiés.
[TESTED] `python tools/check_markdown_links.py` : 213 liens relatifs validés.
[TESTED] Les deux fonctions de tests de tests/test_deployment_scope.py exécutées directement : réussies.
[TESTED] `TMPDIR=<hors cible> DAAT_DIAG_WORKSPACE=<workspace> python daat_diag.py --target <Daat> run pont-local` : WARN (6 PASS, 2 WARN); B21–B25 PASS.
[TESTED] Même commande avec `run pont` : BLOCKED (B26 maintenu).
[TESTED] Même commande avec `run complet-local` : BLOCKED (D14); 9 PASS, 3 WARN, 1 BLOCKED.
[TESTED] `python daat_diag.py verify-run <summary.json>` : intégrité du rapport vérifiée, 13 niveaux sur complet-local.
[BLOCKED] Suite pytest Daat non exécutée : pytest et rfc3339_validator absents; D14 ne prétend pas avoir testé. Contrats et liens ont néanmoins été vérifiés. N01 signale le snapshot sans Git; N06 garde deux alertes conservatrices sur des fixtures de test; B20 rappelle la non-certification des connecteurs.
[BLOCKED] GUI Windows non testée visuellement, pas de fournisseur réel, pas de compte, pas de test bilatéral, pas de publication. Une copie jetable protège le dépôt source, pas un sandbox réseau ou hostile-code.

### Suite recommandée au mainteneur
Installer les dépendances déclarées dans l'environnement Python de confiance, relancer complet-local, puis vérifier le rapport. Ne pas transformer un blocage externe en PASS sans preuve indépendante et décision propriétaire.

## Fichiers actualisés dans ce paquet

- `ALIGNEMENT-2026-12-24.md`
- `CHANGELOG.md`
- `LANCER_DAAT_DIAG.pyw`
- `LANCER_DAAT_DIAG.vbs`
- `MANIFEST.sha256.json`
- `README.md`
- `RELEASE-VALIDATION-1.1.0.md`
- `RELEASE-VALIDATION-1.2.0.md`
- `RELEASE-VALIDATION-1.3.0.md`
- `RELEASE-VALIDATION-1.3.1.md`
- `RELEASE-VALIDATION-1.4.0.md`
- `THIRD-PARTY-REFERENCES.md`
- `VALIDATION-2026-11-13.md`
- `docs/CONTRACT-CATALOG-A11.md`
- `docs/COUVERTURE_ET_LIMITES.md`
- `docs/DIAGNOSTIC_CORRECTIONS_1.3.1.md`
- `docs/DIAGNOSTIC_PONT_1.4.0.md`
- `docs/FEEDBACK_LOOP.md`
- `docs/NIVEAUX_ET_ACCEPTATION.md`
- `docs/PREUVES_QUALIFICATION.md`
- `levels/bridge_checks.py`
- `levels/daat_bilateral.py`
- `levels/daat_capabilities.py`
- `levels/daat_fixture.py`
- `levels/daat_handoffs.py`
- `levels/daat_ik.py`
- `levels/daat_inventory.py`
- `levels/daat_operational.py`
- `levels/daat_proposals.py`
- `levels/daat_semantics.py`
- `levels/daat_tests.py`
- `levels/n01_target_context.py`
- `levels/n05_declared_validations.py`
- `levelupdiag.config.json`
- `levelupdiag_core/__init__.py`
- `levelupdiag_core/cli.py`
- `levelupdiag_core/config.py`
- `levelupdiag_core/desktop_ui.py`
- `levelupdiag_core/feedback.py`
- `levelupdiag_core/progress.py`
- `levelupdiag_core/report.py`
- `levelupdiag_core/runner.py`
- `levelupdiag_manifest.json`
- `pyproject.toml`
- `tests/test_daat_alignment.py`
- `tests/test_daat_diag.py`
- `tests/test_feedback_loop.py`
- `tests/test_integrity_and_qualification.py`
- `tests/test_progress_and_windows.py`

## Fichiers retirés ou renommés

- `SNAPSHOT_INDEX.txt`
