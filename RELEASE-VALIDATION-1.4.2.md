# Daat_Diag 1.4.2 — correctif du feedback du 24 décembre 2026

## Diagnostic du feedback
[UPSTREAM-FACT] Rapport 1.4.0, campagne local : 1 FAIL (N00), 8 BLOCKED. Le seul écart du manifeste était ZmartZnap.pyw. Le ZIP source 1.4.0 confirme l'écart : SHA-256 attendu 70775b94ff616ed9efdb3d6b989639fa3cd22a250f1389fec485791d161df1ea ; observé 7f2066f7e46bb87a886936a405ca2ce48de266e7178b9e40f33ad7d8755cc9a9. La version 1.4.1 avait déjà corrigé l'empreinte de distribution. Aucune panne propre à Daat n'était démontrée par les niveaux non exécutés.

## Correctif
[PROPOSAL] Daat_Diag 1.4.2 reste compatible avec Daat 0.5.1 (inchangé).
- N00 : manifeste avec déclaration explicite du seul utilitaire auxiliaire ZmartZnap.pyw. Son écart d'octets est WARN avec les deux empreintes, et ne bloque pas les contrôles du cœur. Un fichier cœur altéré, un fichier requis manquant ou un lien invalide reste FAIL. Le fichier auxiliaire n'est ni exécuté ni réputé fiable. Aucune auto-réécriture du manifeste et aucune exemption générique.
- Ordonnanceur : la propagation des blocages reprend jusqu'à identifier la dépendance directe de chaque niveau; le garde-fou des cycles reste en place.
- Rapports : le calcul du feedback historique 1.4.0 préserve les libellés exacts de propriétaires pour vérifier leur intégrité. Les nouveaux rapports affichent Daat. Un ancien FAIL demeure FAIL.
- Modifications : levels/n00_diagnostic_integrity.py, levelupdiag_core/{runner,feedback,__init__,desktop_ui}.py, README.md, CHANGELOG.md, pyproject.toml, levelupdiag_manifest.json, MANIFEST.sha256.json, tests/test_feedback_recovery.py et cette note.

## Validation Linux
[TESTED] python -m unittest discover -s tests -q : 40 tests réussis, dont trois régressions (dérive auxiliaire vs altération cœur, chaîne de blocage, libellés historiques).
[TESTED] python daat_diag.py verify-run <feedback original>/summary.json : valide, 9 niveaux, FAIL historique préservé.
[TESTED] python daat_diag.py --target <Daat> run pont-local : WARN (6 PASS, 2 WARN). N00 et B21–B25 PASS, N01 et B20 WARN (absence de Git dans le snapshot; catalogue non certifié).
[TESTED] python daat_diag.py --target <Daat> run local : BLOCKED (6 PASS, 2 WARN, 1 BLOCKED). N00 et B21–B25 PASS, D14 BLOCKED (pytest et rfc3339_validator non installés); les vérifications de contrats et liens de D14 passent. Le rapport de cette campagne est vérifiable, 9 niveaux.
[TESTED] Daat 0.5.1 : manifeste source 274 fichiers vérifié, contrats IK 9 fichiers vérifiés, 213 liens Markdown validés, deux tests de disponibilité exécutés directement et réussis.
Les campagnes ont utilisé une copie jetable et une variable DAAT_DIAG_WORKSPACE explicite; TMPDIR hors de la cible.

## Limites et risques
[BLOCKED] Suite pytest complète de Daat non exécutée dans cet environnement, interface Windows non testée visuellement. Aucun lien fournisseur, session, autorisation ou intégration propriétaire ne sont déduits. Les manifestes et rapports SHA-256 restent locaux et non signés. L'exception auxiliaire est une décision limitée : un ZmartZnap modifié ne doit pas être lancé avant revue indépendante.

## Installation
Extraire le dossier Daat_Diag dans C:\mycode en sauvegardant le checkout précédent; conserver Daat 0.5.1 dans C:\mycode\Interaction-Kernel\Daat. Puis lancer le diagnostic local. Vérifier les dépendances du Python utilisé par D14 si nécessaire.
