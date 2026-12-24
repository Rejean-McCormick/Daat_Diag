# Correctif DaaT_Diag 1.4.1 (24 décembre 2026)

La capture contrôlée 1.4.0 échouait à N00 : l'empreinte de ZmartZnap.pyw était périmée et la casse de DaAT_Diag.pyw ne correspondait pas au fichier Daat_Diag.pyw. Le premier problème bloque également Windows. Le second bloque les systèmes sensibles à la casse.
Le manifeste conserve une vérification SHA-256 des octets exacts et inclut désormais le document A11. Doctor exécute le même N00 sans campagne. Les modifications futures des fichiers inventoriés nécessitent une revue et un nouveau manifeste de distribution ; ne jamais recalculer les empreintes automatiquement pour faire passer un diagnostic. Attention aux conversions CRLF/LF lors d'un checkout Git : l'empreinte porte sur les octets distribués.

Le dépôt Daat 0.5.0, les configurations personnelles et les historiques de diagnostic sont inchangés. Les limites externes B26 et les campagnes propriétaires restent inchangées. Aucun PASS de production n'est déduit de N00.

Depuis le dossier Daat_Diag :
- `py -3 -B -m unittest discover -s tests -v`
- `py -3 -B daat_diag.py doctor`
- `py -3 -B daat_diag.py run local`

Les tests D14 nécessitent les dépendances Daat et pytest dans l'interpréteur sélectionné. Ne pas installer de dépendances à l'insu de l'utilisateur. Les rapports sont privés.

D14 distingue désormais les modules manquants (BLOCKED, suite non exécutée) des échecs de tests réels ; les contrôles indépendants restent exécutés.
