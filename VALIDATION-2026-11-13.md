# DaAT_Diag 1.0.0 — preuve de validation locale

**Date utilisateur :** 2026-11-13 (America/Toronto). **Nature :** diagnostic de sources et fixture synthétique; pas de qualification de production.

## Jeux de données vérifiés

Le diagnostic a été lancé sur une copie reconstituée des **14 dépôts** du SmartDump `SmartDump_20261113_191237.zip`, à l'aide des coordonnées exactes de `docs/inventory/repositories.json`. Le DaAT observé était la version **0.4.2** assemblée précédemment; le SmartDump avait encore la version 0.3.0 de DaAT et celle-ci n'a pas remplacé la 0.4.2 pour ces essais.

## Résultats

| Vérification | Résultat | Portée |
|---|---|---|
| Suite DaAT_Diag | **8/8 PASS** | Fonctions du diagnostic, sûreté de l'inventaire, falsification de pin, absence d'autorité |
| Découverte des dépôts | **PASS** | 14 emplacements C0, pas de permission ni d'identité authentifiée |
| Framework v11 / Kit v4 | **PASS** | 13 fichiers avec empreintes SHA-256 exactes |
| diK v11 | **PASS** | 11 schémas identiques octet à octet, sans preuve de compatibilité fonctionnelle draft.3/draft.4 |
| IK | **PASS** | 9 pins IK v6 et profil de build existant, pas d'ingress générique |
| Repères Skope/Médiathèque/diK/Kristalizer/Kit/Konfid | **PASS pour la présence locale** | Interfaces non invoquées et aucune preuve bilatérale |
| Suite DaAT via D14 | **PASS** | `pytest`, `verify-contracts`, liens Markdown; périmètre du checkout local |
| Fixture DaAT D15 | **7/7 PASS** | CSV synthétique → preview → review → handoff → vérification + paquet falsifié refusé |
| Acceptation canonique D13 | **BLOCKED** | 7 groupes de preuves propriétaire/transport/sécurité/publication manquantes |
| Campagne complète | **BLOCKED (attendu)** | La réussite des tests locaux n'accorde aucune autorité canonique |

## Notes d'environnement

- N01 a rendu `WARN` car la copie snapshot testée n'était pas une véritable copie de travail Git (elle n'avait pas l'historique `.git`).
- N06 a rendu `WARN` sur une chaîne de clé privée factice dans un test de DaAT (`tests/test_onramp_git.py`, ligne 61); ce diagnostic n'affiche pas les valeurs trouvées. Cette observation n'a pas été traitée comme preuve d'exfiltration.
- La GUI Tkinter a été vérifiée à l'importation du module seulement; un écran Windows réel n'a pas été testé dans cet environnement sans affichage.
- Aucun appel réseau, aucun déploiement, aucune modification de dépôt propriétaire, aucune publication de Kristal n'a eu lieu.

## Prochaines qualifications, indépendantes de DaAT_Diag

Contrat IK générique propriétaire, admission autorisée du Kit, compatibilité diK–Kit, permission Médiathèque par source et tenant, hôte Konfid/PEP/Audit réel, TCK inter-propriétaires avec négatifs et reprise, consentement de publication et activation. Leur absence est délibérément considérée comme un blocage de la chaîne complète.
