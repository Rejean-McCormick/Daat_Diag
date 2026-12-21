# DaAT_Diag 1.3 — Feedback loop de diagnostic

## But

Ne pas se limiter à `PASS: fichier présent`. Produire, lors d'une campagne, un dossier suffisamment précis pour comprendre **ce qui a réellement été inspecté**, **ce qui n'a pas été exécuté**, **quelles preuves sont nécessaires**, **à quel propriétaire demander les correctifs**, et **ce qui a changé depuis la dernière campagne vérifiée**.

Le diagnostic est un **observateur**. Il ne modifie jamais les dépôts propriétaires, ne fabrique pas d'identités KQ/KP et ne qualifie pas une admission ou publication sans attestations propriétaires exactes.

## D11 : inventaire des interfaces

D11 couvre les propriétaires enregistrés dans `docs/inventory/repositories.json` du dépôt central kOA. Pour chaque rôle présent, le rapport inclut :

- rôle et propriétaire, chemin déclaré et interface principale inspectée;
- version lorsqu'un `VERSION` ou `pyproject.toml` allowlisté le déclare;
- chemins et présence des contrats, points d'entrée, tests et références documentaires **sélectionnés**;
- taille et SHA-256 des fichiers de contrôle détectés;
- structure minimale des schémas JSON allowlistés : identifiant, version, liste de champs requis, décompte de propriétés;
- statut explicitement `tested_live=false`, `runtime_authorized=false`;
- les étapes de validation bilatérale demandées pour les frontières entre producteurs et consommateurs.

**Précision :** seules les références du catalogue explicite sont examinées; ce n'est pas un inventaire exhaustif de tous les fichiers des dépôts. Un fichier ou un test présent **n'est pas un test exécuté**, un hash local **n'est pas une signature** et une URL Git **n'est pas une preuve de récupération des données originales**.

## Artefacts par campagne

```
DaAT_Diag/.daat_diag/runs/<run_id>/
  summary.json                # métriques et verdicts
  summary.txt                 # résumé court
  feedback.json               # actions structurées et preuves des 19 niveaux
  FEEDBACK-DAAT.md            # rapport riche prêt pour analyse/correction
  DaAT_Diag_FEEDBACK.zip      # bundle exportable à partager après revue
  integrity.json              # SHA-256 des artefacts (non signé)
  previous-snapshot.json      # optionnel, dernier run préalablement vérifié
  levels/<id>/result.json     # constats du niveau, origine du feedback
```

Des copies pratiques sont déposées dans `.daat_diag/latest/` avec des noms identiques. L'interface comporte les boutons **Ouvrir feedback complet**, **Copier feedback complet** et **Ouvrir ZIP feedback**. Choisir un niveau affiche également toutes ses observations, empreintes et recommandations, sans n'afficher que le message court.

## Mécanisme de correction

1. Lancer `Tout diagnostiquer` (ou `Chaîne Kristal`).
2. Ouvrir `FEEDBACK-DAAT.md`, commencer par les `P0` (bloquages), lire leurs champs *propriétaire* et *prochaine action*.
3. Pour une correction locale : changer **le bon dépôt**, avec les contrats et validations des propriétaires; ne jamais corriger artificiellement le diagnostiqueur pour lui faire afficher `PASS`.
4. Relancer une campagne; le rapport compare les changements de verdicts et les constats de la campagne antérieure **vérifiable**.
5. Enregistrer les preuves exactes d'admission et de tests bilatéraux quand les propriétaires les approuvent. Le diagnostic ne considère pas un `PASS` local comme une autorisation de publication.

Une disparition de constat ne prouve pas à elle seule une correction (une campagne peut avoir un périmètre différent). Toute évolution favorable doit être corrélée aux artefacts ou tests qui la démontrent.

## Confidentialité et limites

- Lecture locale, aucun scraping ni transmission automatique.
- Pas de contenu brut des PDF, bases privées ou sources de Médiathèque. D11 ne lit que des fichiers de contrôle allowlistés.
- Le ZIP de feedback peut contenir des **chemins locaux, noms de dépôts, sorties de tests et métadonnées internes**. À examiner avant partage externe. Les résultats de tests hérités conservent leurs sorties bornées avec nettoyage des secrets connus, mais le nettoyage ne constitue pas une garantie absolue.
- La comparaison des campagnes requiert que l'ancienne campagne passe la vérification locale des empreintes et de cohérence; elle n'authentifie pas un rapport produit par un tiers.
- Les diagnostics actifs sont exécutés dans une **copie de travail temporaire**, sans garantie d'isolement réseau au niveau du système d'exploitation.
- `BLOCKED` signifie *non qualifié / preuves manquantes* et non nécessairement *défaut logiciel*.

## Vérifier un rapport

```powershell
python .\daat_diag.py verify-run .\.daat_diag\latest\summary.json
```

La vérification recalcule les verdicts, les étapes de la chaîne, le contenu de `feedback.json` et de `FEEDBACK-DAAT.md`. L'enveloppe SHA-256 est **locale et non signée**.
