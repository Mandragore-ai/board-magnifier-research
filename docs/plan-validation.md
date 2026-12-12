# Plan de validation du prototype

## État des fichiers R09

La [notice R09](../prototype/R09/LIRE-AVANT-IMPRESSION.html) décrit le Galaxy A13 SM-A137F/DSN sans coque, les deux modules optiques ronds supposés Ø32 mm, leur entraxe de 82 mm, le boîtier, les attaches TPU, la LilyGo et la batterie. Les STL ont fait l'objet d'un contrôle automatique de fermeture des maillages, du nombre de composants et des intersections entre enveloppes nominales. Le fichier [`validation.json`](../prototype/R09/validation.json) donne le détail. **Aucune impression ni mesure de montage réel n'est attestée par ces contrôles.**

## Séquence minimale

1. Imprimer d'abord les quatre `TEST-*.stl`. Contrôler le téléphone réel, la carte optique et sa lentille, l'accès USB, les boutons et la retenue. Documenter les écarts de dimensions et ajuster le modèle avant d'imprimer le coffrage complet.
2. Monter un capteur, sans batterie, et lire ses déplacements sur plusieurs zones d'un plateau imprimé. Mesurer la hauteur de fonctionnement et les pertes de suivi. Ajouter le second capteur et vérifier le sens et l'échelle des deux axes.
3. Tracer sur le plateau des trajets connus : segment, rectangle, rotation sur place, retour au départ, passage sur zones peu texturées et zones chargées, puis soulèvement/repose du téléphone. Relever position et orientation vraies à la règle/gabarit, conserver les données brutes et les échecs.
4. Calibrer l'entraxe, les orientations des capteurs et les mm par unité de déplacement ; comparer un capteur, deux capteurs, deux capteurs + gyroscope, puis avec recalage manuel. Mesurer erreur médiane, 95e percentile, maximum et dérive au retour, séparément pour position et angle.
5. Tester ensuite un recalage ponctuel par caméra sur les mêmes trajets. Employer au moins un plateau et des trajets **non utilisés** pour régler l'algorithme.
6. Poser des figurines sur l'écran et mesurer la transformation de leurs coordonnées tactiles vers celles du plateau, en notant contacts manqués, contacts fantômes, rotation et occlusion. Identifier une pièce demande un test supplémentaire avec des socles adaptés.

## 12 décembre 2026 : essai prioritaire, le téléphone seul

1. Ouvrir le laboratoire caméra de la sandbox (une fois déployé) ou, à défaut, prendre des photos à la main.
2. Tenir le téléphone à plat à 10–15 cm et faire au moins 20 localisations : zones claires et noires, bords, reflets, mains et pions dans le champ, téléphone incliné, hauteurs de 5, 10, 15 et 25 cm, caméra principale et ultra grand-angle.
3. Pour chaque essai, vérifier sur la vue agrandie que le cadre correspond à ce que filme la caméra. Une localisation **fausse** est plus grave qu'une absence de réponse.
4. Exporter le journal et garder les photos des cas ratés ; elles peuvent être rejouées hors ligne avec `localize_photos.py`.
5. Critère de décision : si plus de 9 essais sur 10 sont justes et qu'aucun n'est faux, poursuivre avec le suivi pendant le glissement et le support du téléphone. Sinon, revenir au chariot à souris à boule.

## Décembre 2026 : séquence pour le chariot à souris à boule

Cette séquence passe après l'essai téléphone seul, et avant celle du R09, désormais en second choix.

1. Trouver 4 à 6 souris à boule d'occasion, en USB de préférence, car certaines seront mortes ou encrassées. En ouvrir une, la photographier, mesurer la coque, la bille et la cage.
2. Brancher une souris seule et la pousser sur le plateau HF4A le long d'une règle : mesurer le **taux de patinage** sur zones noires pelliculées et sur zones imprimées. C'est la donnée qui manque à la simulation.
3. Découper les plaques avec les mesures réelles, monter deux coques, étalonner (`odometrie_souris.py calibrer`).
4. Reprendre les trajets connus du point 3 de la séquence ci-dessus (segment, rectangle, rotation, retour au départ, soulèvement). Relever erreur médiane, 95e percentile, maximum et dérive, pour la position et pour l'angle.
5. Ajouter le recalage (manuel, puis caméra) et mesurer l'erreur résiduelle.

## Décembre 2026 : séquence pour le pion lecteur

1. Trouver la hauteur et le réglage de mise au point où une étiquette ArUco de 4 mm donne au moins 10 px/mm (seuil tiré du test simulé).
2. Décoder 20 photos d'étiquettes sous différents angles et éclairages.
3. Poser et reposer le pion sur une dizaine de nœuds étiquetés : compter les lectures manquées et **fausses**. Une lecture fausse est plus grave qu'une absence de lecture.

## Critères de décision

Définir à l'avance la tolérance utile en fonction des cases ou zones du jeu. Un pourcentage de trames qui « sortent une position » ne suffit pas : une erreur de grande amplitude peut être plus gênante qu'une perte de suivi annoncée. Le prototype doit déclarer explicitement « position inconnue » quand l'incertitude dépasse la tolérance. Les chiffres existants ne permettent pas encore de choisir ce seuil.

Les vidéos ou plateaux de jeux tiers utilisés pour l'analyse restent hors du dépôt public. Les données de mesure partageables peuvent être anonymisées et dénuées d'image de jeu, avec accord de leurs contributeurs.
