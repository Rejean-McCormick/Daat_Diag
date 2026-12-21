# DaAT_Diag 1.2.0 — Validation et limites

**Date :** 2026-11-14

## Modifications

- Lanceur `LANCER_DAAT_DIAG.vbs` sans console Windows, via `pythonw.exe` ou `pyw.exe`.
- Sous-processus d'interface, niveaux et commandes enfants munis de `CREATE_NO_WINDOW` sous Windows.
- Protocole de progression `--progress-json` : démarrage, niveau en cours, niveau terminé, finalisation, verdict.
- Progression liée uniquement aux niveaux réellement terminés : 19 niveaux en campagne complète, dernière unité réservée au rapport.
- Temps écoulé, compteurs de verdicts, prévention des rapports obsolètes.

## Tests

- Tests `unittest` du moteur, des qualifications et du protocole (incluant tests de non-mutation de dossiers temporaires).
- Exécution CLI avec un dépôt DaAT extrait temporairement, événements de progression et rapport final.
- Cohérence du manifeste SHA-256 du pack.

## Limites de qualification

Les contrôles Windows sont documentés et instrumentés, mais **aucune exécution Windows graphique native n'a été effectuée dans l'environnement Linux de génération du pack**. Les processus lancés par des logiciels externes que DaAT_Diag ne contrôle pas peuvent employer leurs propres paramètres de console. Une exécution sous Windows reste nécessaire pour une validation visuelle définitive. Les signaux `BLOCKED`/`WARN` fournis précédemment par l'utilisateur ne sont pas corrigés par une nouvelle interface : cette version ne qualifie ni publication ni activation Kristal.
