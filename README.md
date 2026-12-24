# Daat_Diag 1.4.2 — Pont d’information vers ChatGPT

**Portée déclarée au 12 décembre 2026 :** aucune connexion Daat active, interne ou externe. Pour qualifier les capacités actuelles, utiliser `pont-local` (par défaut), `local` ou `complet-local`. `pont` et `chaine` examinent des qualifications externes ou historiques non acquises; leurs blocages restent légitimes. Ne pas convertir ces blocages en PASS.

**Intégrité N00 :** les fichiers du diagnostic restent strictement vérifiés. Une variation des octets de l’utilitaire indépendant `ZmartZnap.pyw` (et lui seul) est signalée séparément en WARN avec les deux SHA-256; il n’est ni exécuté ni certifié. Un fichier cœur altéré, un lien ou un fichier requis absent reste bloquant. Ne pas recalculer les empreintes pour masquer un changement inexpliqué.

**Périmètre actuel :** vérifier le pont Daat 0.5.1 jusqu’au corpus contextuel et à la boucle ChatGPT, **sans Kristal**. Le diagnostic distingue tests locaux et qualification fournisseurs.

Démarrage Windows : `LANCER_DAAT_DIAG.pyw`. Sélectionner **Pont local** ou **Tout diagnostiquer (local)**. Les anciens diagnostics Kristal sont conservés uniquement via la campagne `chaine`.

Voir [`docs/DIAGNOSTIC_PONT_1.4.0.md`](docs/DIAGNOSTIC_PONT_1.4.0.md) pour les niveaux B20–B26, leurs preuves et leurs limites.

---

## Historique — Daat_Diag 1.3 et chaîne Daat → Kristal

Daat_Diag est une **application autonome** dérivée du snapshot LevelUpDiag fourni. Elle **n’écrit jamais dans les dépôts propriétaires et ne publie aucun Kristal**. Une vérification statique ne doit pas être confondue avec une qualification inter-systèmes.

## Installation Windows : ZIP DROP-IN

Extraire le ZIP directement dans `C:\mycode` pour obtenir `C:\mycode\Daat_Diag` (aucun double sous-dossier), puis double-cliquer **`LANCER_DAAT_DIAG.pyw`** (ou `LANCER_DAAT_DIAG.vbs`) (sans fenêtre CMD). Si les scripts VBS sont bloqués par Windows, essayer directement **`Daat_Diag.pyw`** (association à Python installée nécessaire). Ne pas utiliser le fichier `.bat` pour un lancement silencieux : Windows crée obligatoirement une console pour les fichiers BAT. Python 3.10+ avec Tkinter requis. Les dépôts sont recherchés à leurs chemins déclarés dans `kOA_Digital_Ecosystem/kOA_Digital_Ecosystem/docs/inventory/repositories.json`. Aucune installation ni modification des autres dépôts.

Une **barre de progression réelle** montre le nombre de niveaux terminés (selon la campagne sélectionnée), les niveaux en cours et les verdicts PASS/WARN/BLOCKED. Le dernier pourcentage est réservé à la finalisation du rapport. Les tests sont lancés dans des sous-processus sans fenêtre console sur Windows.

L’interface actuelle propose **Dépôt**, **Pont local**, **Tests locaux** et **Tout diagnostiquer (local)**. La chaîne Kristal historique reste accessible explicitement en CLI. Le tableau de six étapes montre les preuves locales et les preuves propriétaires indépendantes sans attribuer automatiquement de permission de publication.

## CLI

```powershell
cd C:\mycode\Daat_Diag
python .\daat_diag.py doctor
python .\daat_diag.py run chaine
python .\daat_diag.py run local
python .\daat_diag.py run complet-local
python .\daat_diag.py run complet-local --progress-json  # pour intégration GUI
python .\daat_diag.py verify-run .\.daat_diag\latest\summary.json
```

- `chaine` : lecture statique et contrôle d’attestations, **aucune exécution de code propriétaire**.
- `local` : tests Daat et scénarios du pont informationnel sur une **copie temporaire bornée**. Requiert `pytest` et les dépendances déjà installées ; le diagnostic n’installe rien.
- `complet-local` : toutes les vérifications du périmètre local actuel (dont D14).
- `complet` : qualification historique du pont avec B26; volontaire uniquement. Les verdicts `BLOCKED` sont normaux lorsque les contrats inter-dépôts ne sont pas qualifiés.

La copie temporaire protège les fichiers de la source contre les écritures de tests; elle **n’est pas un sandbox réseau ni hostile-code**. Exécuter les tests seulement sur du code jugé fiable.

## Portée et limites

- N00–N06 : environnement, intégrité locale, hygiène.
- D07–D12 : Daat, chemins kOA, empreintes Framework/Kit, schémas diK, IK et paquet non canonique.
- D13 : **9 qualifications dynamiques**. Sans clés et attestations indépendantes, elles sont `BLOCKED`. Aucune approbation ne peut provenir de la seule présence d'un fichier.
- D14–D15 : tests Daat et transfert positif/négatif synthétique, sur shadow checkout.
- D16 : 36 familles documentées vs lecteurs effectivement codés (aucun raccourci marketing).
- D17 : schéma Kristal non canonique, protections KQ/KP/KA/KS, Arketype et limites sémantiques.
- D18 : présence des extrémités bilatérales, et preuve signée si elle est fournie.
- D19 : limites réelles Windows, hôtes multi-tenant, sécurité, installation et charge.

Les preuves et méthodes de signatures sont documentées dans [`docs/PREUVES_QUALIFICATION.md`](docs/PREUVES_QUALIFICATION.md). Lire aussi [`docs/COUVERTURE_ET_LIMITES.md`](docs/COUVERTURE_ET_LIMITES.md).

## Rapports et vérification

Les rapports restent privés dans `C:\mycode\Daat_Diag\.daat_diag\runs\...`. Chaque exécution produit `summary.json`, `summary.txt`, `levels/*/result.json`, `feedback.json`, `FEEDBACK-DAAT.md`, un `Daat_Diag_FEEDBACK.zip` et `integrity.json`. Le feedback reprend **tous les constats**, leur priorité, leur preuve, le propriétaire concerné et la prochaine action. Les niveaux D11 incluent désormais les fichiers de contrats allowlistés et leurs empreintes. Une comparaison avec la campagne précédente **vérifiée** est incluse lorsque disponible. Voir [`docs/FEEDBACK_LOOP.md`](docs/FEEDBACK_LOOP.md). La commande `verify-run` vérifie les empreintes et **recalcule** les verdicts et les étapes. Les SHA-256 locaux n’authentifient pas l’origine d'un rapport si un attaquant peut aussi modifier son enveloppe.

## Droits et Kintsugi

Moteur adapté du snapshot LevelUpDiag fourni par l’utilisateur. La licence de redistribution publique du snapshot original reste à confirmer; voir [`THIRD-PARTY-REFERENCES.md`](THIRD-PARTY-REFERENCES.md). Le package ne contient pas le code de Framework, Kit, diK, Médiathèque ou Konfid.

## Résultat de la campagne du 14 novembre 2026 (fourni par l'utilisateur)

La campagne intégrale antérieure (1.1.0) a produit **7 PASS, 7 WARN, 5 BLOCKED, 0 FAIL et 0 ERROR**. Les niveaux D13/D16/D17/D18/D19 attendent des preuves/contrats réels; cacher les consoles et afficher la progression ne change pas ces qualifications. L'application affichera ces comptes en fin de campagne.

**Détails Windows :** le lanceur `.vbs` démarre `pythonw.exe` (ou `pyw.exe`) sans ouvrir de terminal. Les travailleurs Python et les outils enfants utilisent des indicateurs Windows empêchant les consoles de s'ouvrir. Le lancement direct de `.bat` reste possible, mais ne peut être parfaitement silencieux par définition. Le mode console CLI reste disponible pour les développeurs.

## Correction 1.3.1 — Daat 0.4.3

D17 vérifie les 19 fichiers `archetypes/*.json` avec leurs identifiants; N06 distingue une chaîne factice très précise d'un secret réel. D15 teste aussi le nouvel audit local `kristal-local-chain-audit` dans une copie temporaire. Aucune qualification canonique n'est déduite de ces tests.
