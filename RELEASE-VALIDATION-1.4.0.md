# DaaT_Diag 1.4.0 — validation du pont DaaT 0.5.0

## Périmètre

Ce pack ajoute sept niveaux B20–B26; ils contrôlent le parcours sources → contexte ChatGPT, **sans Kristal**. Le diagnostic complet n'inclut plus les admissions canoniques historiques. L'ancienne campagne reste disponible par CLI avec `chaine`.

## Tests à considérer séparément

- 35 tests unitaires du diagnostic : exécutés avec succès sur le snapshot adapté.
- Campagne `pont` réelle sur la copie DaaT 0.5.0 : vérifie les niveaux B20–B26 avec fixtures synthétiques, refus, lots et export; la qualification de plateformes réelles reste explicitement `BLOCKED`.
- Campagne `complet` : exécute également les tests DaaT sur une copie temporaire lorsque les dépendances Python sont disponibles; aucune permission fournisseur n'est implicitement accordée.
- ZIP de distribution : N00 compare les fichiers aux empreintes SHA-256 locales; ceci ne constitue ni une signature ni une certification.

Les résultats exacts de chaque installation sont dans les rapports de campagne générés dans `.daat_diag`. Les tests n'ont pas utilisé de comptes Medium, PhilPapers, ChatGPT ou autre service externe.

## Limites

Pas de validation du lancement graphique Windows dans cet environnement. Le mode « copie temporaire » n'est pas un confinement système du code malveillant. La vérification d'absence de corruption des exports n'est pas une preuve d'autorisation ou de vérité scientifique. Le statut `BLOCKED` de B26 indique les accès distants non qualifiés et ne remet pas en cause automatiquement le parcours local validé.
