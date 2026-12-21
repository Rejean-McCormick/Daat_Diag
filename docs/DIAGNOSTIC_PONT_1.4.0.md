# DaaT_Diag 1.4.0 — Validation du pont d'information DaaT 0.5

## Décision de périmètre

Ce diagnostic valide **sources accessibles → dossier contextuel → prompt et réponse ChatGPT**, dans le dépôt local `C:\mycode\Interaction-Kernel\Daat`. Il ne fabrique, ne publie, n'admet ni ne qualifie de Kristal. Le mandat actuel exclut les états canoniques Framework/Kit. Les niveaux historiques D08–D19 restent consultables dans la campagne `chaine` mais n'entrent pas dans le verdict du pont.

## Commandes et interface

- `LANCER_DAAT_DIAG.pyw` : interface sans fenêtre CMD initiale. **Pont informationnel** correspond à `pont`; **Tout diagnostiquer** correspond à `complet`.
- `py daat_diag.py run pont` : vérifie 7 niveaux B20–B26 avec dépendances N00/N01.
- `py daat_diag.py run pont-local` : vérifie B20–B25 sans qualification externe et sans tests historiques complets.
- `py daat_diag.py run complet` : vérifie également le dépôt, la sécurité locale et les tests du dépôt DaaT, sur copie temporaire (14 niveaux).
- `py daat_diag.py run chaine` : ancienne campagne Kristal hors périmètre, volontaire uniquement.

Le moteur conserve les rapports par niveau, `summary.json`, `FEEDBACK-DAAT.md`, `feedback.json`, ZIP de feedback et `integrity.json`. Une barre de progression indique les niveaux **réellement terminés**.

## Niveaux actifs du pont

| Niveau | Test | Preuve | Limite |
|---|---|---|---|
| B20 | Catalogue et modules | JSON 89 profils, 36 familles, modes et empreinte | 89 fiches ≠ 89 connecteurs testés |
| B21 | Décision d'accès | `plan` PhilPapers et Medium, refus sans grant et plateforme inconnue | Aucun réseau réel |
| B22 | Lecture et export | 3 sources fictives, 2 incluses, 1 exclue, fragments, prompt, `verify`, falsification détectée | Source fictive, pas d'article privé |
| B23 | Droits et chemins | Refus `unknown`, `denied`, `unverified`, `expired`, `revoked`, traversée de chemin | Tests de règles, pas de licences fournisseurs |
| B24 | ChatGPT | Citation exacte acceptée, fausse citation/fragment/autorité rejetés, modèle de réponse | Pas d'appel automatique à ChatGPT; vérité non certifiée |
| B25 | Lots | Plusieurs lots, intégrité et unicité des fragments, `verify` par partie | Test synthétique borné, pas un benchmark massif |
| B26 | Protection réseau et maturité | HTTPS et allowlist testées sans socket; suites déclarées; limites externes explicites | **BLOCKED** tant que les accès fournisseurs ne sont pas qualifiés |

## Interprétation des verdicts

- **PASS** : contrôle local effectivement vérifié dans le périmètre indiqué.
- **WARN** : risque ou limite explicitement identifié; n'invalide pas nécessairement le parcours local.
- **BLOCKED** : preuve requise absente, notamment pour une prétention « universelle » ou fournisseur en production.
- **FAIL/ERROR/INFRA_ERROR** : contrôle échoué, anomalie du diagnostic ou environnement insuffisant.

Un `pont-local` favorable démontre un parcours hors ligne testable. Un `pont` ou `complet` bloqué sur B26 **ne signifie pas** que l'import local fonctionne mal; il signifie que la collecte réelle sur toutes les plateformes et les autorisations n'ont pas été démontrées. Aucune quantité de succès synthétiques ne constitue une preuve de licence, de connexion authentifiée ou de certification de production.

## Sécurité du diagnostic

Les tests actifs recopient le dépôt dans un répertoire temporaire, ne lisent pas de contenus Medium/PhilPapers privés et ne se connectent pas aux fournisseurs. Cette copie empêche les écritures de test vers les fichiers source, mais **n'est pas une sandbox système** : exécuter sur un dépôt auquel on fait confiance. Les rapports n'incluent que des fragments d'erreurs de commande et des métadonnées synthétiques; les vérifications de hachage locales ne sont pas des signatures.

## Critères d'acceptation ultérieurs

Pour passer de `BLOCKED` à une qualification de connecteur, le propriétaire de chaque accès devra fournir les conditions de licence et d'usage IA, un compte d'essai autorisé, les limites HTTP/rate et pagination, des scénarios de révocation, des tests avec jeux approuvés, et des résultats traçables. Ceci reste distinct de toute éventuelle construction Kristal, totalement hors du mandat DaaT.
