## 1.4.2 — 2026-12-24

- N00 reports independent ZmartZnap byte drift separately; core integrity remains fail-closed.
- Dependency scheduler preserves the direct blocker for every downstream level.
- Historical 1.4.0 feedback retains original owner labels during verification.
- Target remains Daat 0.5.1.

## 1.4.1 — 2026-12-24

- Normalized human name Daat; local defaults and complete local campaign, version-pinned readiness alignment, external qualification remains blocked.

## 1.4.0 — 2026-11-14 : pont Daat vers ChatGPT

- Nouveaux niveaux B20–B26: catalogue, routes, export, droits, citations IA, lots et garde-fous réseau.
- Campagnes `pont` / `pont-local` et `complet` recentré sur le périmètre source → ChatGPT.
- Diagnostics historiques Kristal conservés séparément (`chaine`).
- Interface Windows et étapes fonctionnelles actualisées, sans CMD initial.
- Aucun accès fournisseur, publication ni création de Kristal.

## 1.3.1 — Daat feedback corrective update (2026-11-14)

- D17 validates the 19 JSON archetypes instead of counting directories.
- N06 recognizes a bounded inert secret fixture without ignoring real keys.
- D15 exercises Daat 0.4.3 chain audit on temporary copy.

# Changelog

## 1.2.0 — 2026-11-14

- Lancement Windows silencieux via `LANCER_DAAT_DIAG.vbs` + `pythonw.exe` / `pyw.exe`.
- Masquage de toutes les consoles des sous-processus contrôlés par le diagnostic.
- Barre de progression déterministe sur les niveaux réellement terminés, jusqu'à la finalisation du rapport.
- Événements de progression JSON cadrés pour interface et CLI (option `--progress-json`).
- Affichage en direct des niveaux en cours et des verdicts, avec les comptes PASS/WARN/BLOCKED à la fin.
- Les blocages canoniques restent des blocages; aucune permission de publication nouvelle.

## 1.1.0 — 2026-11-14

- Registre de qualification dynamique avec signatures Ed25519 vérifiées sur preuves exactes, clés préalablement approuvées et versions épinglées; aucun grant implicite.
- Contrôle des empreintes des rapports, recalcul de chaque verdict et des six étapes fonctionnelles.
- Exécution des tests sur copie temporaire bornée, détection des fichiers ajoutés/modifiés/supprimés dans le dépôt observé, sans restauration silencieuse.
- Nouveaux niveaux D16–D19 : lecteurs réels, sécurité sémantique, échanges bilatéraux, production/installation.
- Tableau de chaîne en six étapes dans l’interface Windows.
- Documentation explicite des limites et des preuves requises.

# Changelog

## 1.0.0 — Daat_Diag (13 novembre 2026)

- Adaptation autonome de LevelUpDiag-Orgo vers la chaîne Daat/Kristal; retrait de tous les scénarios de base de données, mobile, navigateur et API Orgo.
- Interface Windows Tkinter autonome et CLI sans installation obligatoire.
- Inventaire des 14 chemins C0, vérification des pins Framework/Kit, parité diK et bundle IK.
- Vérification des frontières Skope/Médiathèque/diK/Kristalizer/Kit/Konfid.
- Deux campagnes explicites de tests : suite Daat et test synthétique CSV → paquet de revue, avec rejet de falsification.
- État canonique volontairement `BLOCKED` sans admission ni preuve qualifiée.
- Résultats isolés dans `.daat_diag` de l'application.

## 1.3.0 — Feedback approfondi de la chaîne

- D11 passe de 8 simples marqueurs de présence à un inventaire structuré (versions, contrats, empreintes, repères, tests et actions) des propriétaires de la chaîne.
- Enregistre les frontières entre producteurs/consommateurs avec les qualifications manquantes, sans exécuter les outils tiers.
- Produit `feedback.json` et `FEEDBACK-DAAT.md` couvrant tous les niveaux, les problèmes priorisés, les références et les modifications depuis la dernière campagne vérifiée.
- Produit un ZIP de feedback contenant les constats techniques (pas les documents d'origine) pour la boucle de correction.
- Le vérificateur de rapport recalcule le feedback et refuse un rapport falsifié, même s'il conserve un schéma plausible.
- L'interface expose les preuves complètes, un panneau plus lisible et les boutons d'ouverture/copie du feedback.
- Lanceur `.pyw` recommandé et lanceur `.cmd` de secours intégrés à la distribution.
