# Daat_Diag 1.3 — Rapport de validation (14 novembre 2026)

**Livrable :** Daat_Diag 1.3.0, basé sur le pack 1.2.0 de l'utilisateur, avec adaptation D11 et feedback analytique.

## Vérifications exécutées sur la copie des dépôts fournis

- Tests internes `unittest` : **28 réussis** (incluant D11, feedback, delta et rejets de rapports falsifiés).
- Campagne complète 19 niveaux : **terminée**, verdict global `BLOCKED` attendu (qualification inter-propriétaires non adoptée). Rapport vérifié avec `verify-run`. Les rapports complets représentent 131 constats et 41 actions sur 19 niveaux dans le premier passage.
- Lors de cette campagne, **131 constats**, **41 actions** et **13 interfaces de propriétaires** (les 13 sont observées dans le fixture extrait du SmartDump), **19 contrats** et **9 fichiers tests référencés** par la liste D11. Ces références ne signifient **pas** que les 19 contrats ou 9 tests ont subi une qualification bilatérale.
- D11 distingue explicitement les marqueurs statiques du comportement réel; aucun composant propriétaire n'est exécuté par D11.
- Rapport Markdown et JSON générés; ZIP de feedback disponible; SHA-256 de la campagne vérifiés localement. Deux campagnes consécutives sur le périmètre `chaine` ont produit un delta calculé (0 changement), avec baseline vérifiée.

## Sources et limites

- La campagne exploite les **snapshots** du SmartDump, avec Daat 0.4.2 restauré depuis son dernier pack fourni. Ce n'est pas une lecture ni une qualification d'un système de production Windows vivant.
- Les tests locaux Daat (D14) et la fixture synthétique (D15) sont exécutés sur copie temporaire. Les précautions fichiers ne sont pas une isolation réseau.
- Les admissions IK, les autorisations Konfid et la construction canonique par Kit restent **BLOCKED** faute de qualification des propriétaires.
- L'interface Windows, les associations `.pyw` et les consoles masquées doivent encore être vérifiées sur une vraie machine Windows. Aucun test graphique Windows natif dans cette session.
- L'intégrité SHA-256 est locale, elle ne signe pas les rapports et ne valide pas automatiquement leur origine.

## Intégration

Décompresser dans `C:\mycode` et lancer `C:\mycode\Daat_Diag\LANCER_DAAT_DIAG.pyw`. Les rapports résident dans `Daat_Diag/.daat_diag/`, non inclus dans le pack de distribution. Voir `docs/FEEDBACK_LOOP.md`.
