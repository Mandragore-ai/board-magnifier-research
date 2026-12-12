# Chariot à souris à boule — prototype

**Statut : conception, simulation et logiciel testés sur données simulées. Aucune souris n'a encore été montée ni mesurée sur un plateau.**

## Pourquoi ce changement de piste

Lors d'un essai, les capteurs de souris optiques ont **mal accroché** sur le plateau de HF4A. Il s'agit d'une observation qualitative, sans trace enregistrée. L'explication la plus probable : un capteur optique filme la surface et a besoin de texture. Or le plateau est en grande partie noir, uni et pelliculé. Le noir absorbe la lumière, l'uni n'offre rien à suivre, et le brillant renvoie des reflets.

Une **bille** ne dépend ni de la couleur ni du brillant. On récupère le bloc complet de vieilles souris à boule : bille, cage, rouleaux à 90°, roues ajourées, capteurs infrarouges, galet presseur à ressort, carte, câble et coque inférieure. Il n'y a ni ressort ni rouleau à fabriquer, et la bille flotte dans sa cage : elle touche le plateau par son propre poids.

La caméra du téléphone reste le moyen de **recalage** ponctuel. Elle ne suffisait pas à mesurer finement le déplacement.

## Simulation : combien de billes ?

`simulation/simulation_billes.py` : 1,5 m de trajet sans recalage, 30 essais par montage. Erreur de position médiane :

| Montage | Sans patinage | 1 % de patinage | 5 % de patinage |
|---|---:|---:|---:|
| 1 bille + gyroscope du téléphone | 7,1 mm | 7,5 mm | 7,6 mm |
| 2 billes + 1 appui libre | 1,6 mm | 5,8 mm | 12,4 mm |
| 3 billes à ressort | 1,6 mm | 4,7 mm | 16,1 mm |
| 4 billes à ressort | 1,2 mm | 1,4 mm | 3,7 mm |
| 4 billes rigides | 19,1 mm | 22,4 mm | 28,9 mm |

Hypothèses : 0,5 % d'erreur d'étalonnage par bille, 0,04 mm par cran, patinage modélisé comme une sous-lecture aléatoire. Trois billes n'apportent presque rien par rapport à deux. Quatre billes qui flottent chacune (comme dans une souris) sont les plus robustes. Quatre billes rigides sont à proscrire, car l'une décolle toujours. **Le vrai taux de patinage sur un plateau pelliculé est inconnu** : c'est lui qui départagera les montages.

## Choix pour le prototype : 2 souris, montage bas

Quatre souris donnent un chariot de la taille d'une feuille A4, trop encombrant. Le prototype utilise **deux coques posées en travers**, l'une derrière l'autre, sous le téléphone : 126 × 174 mm, à peu près la taille du téléphone. La caméra garde une fenêtre en bout. C'est un banc d'essai sur plateau vide, pas la version finale.

## Fichiers

- `plaques_chariot.py` : génère les plaques à découper au laser (rouge = découpe, bleu = gravure) à partir des mesures d'une coque (`--long`, `--large`) ; `--souris 4` pour la variante carrée. `plaques_chariot_2_souris.svg` est la version par défaut.
- `odometrie_souris.py` : étalonnage (deux poussées de 200 mm, un quart de tour contre une équerre) puis suivi (x, y, angle) envoyé au téléphone en UDP ; accepte un recalage renvoyé par le téléphone. Il accepte des modèles de souris, des résolutions et des orientations mélangés.
  - `--source usb` : souris USB, ou PS/2 avec un adaptateur **actif**, sur un hub et un Raspberry Pi. Aucune soudure.
  - `--source esp32` : seul le mécanisme est gardé. Un ESP32 classique compte les crans en matériel (8 compteurs) et les envoie en Wi-Fi.
- `chariot_esp32/chariot_esp32.ino` : croquis de l'ESP32 (bibliothèque ESP32Encoder). Les signaux 0–5 V des capteurs passent par des 74LVC14 alimentés en 3,3 V. **Non compilé à ce stade.**
- `simulation/test_odometrie.py` : vérifie l'étalonnage et la fusion sur 4 souris simulées (orientations, sens et résolutions différents, une bille qui patine 5 % du temps). Il retrouve les positions des billes à 0,02 mm près, et l'erreur est de 1,4 mm après 3 m.

## Montage

1. Démonter les souris, garder la coque inférieure et tout son contenu, nettoyer les rouleaux.
2. Poser les coques sur une surface bien plane, poser la plaque basse dessus en suivant les gravures, coller ou visser. Comme le montage se fait à plat, tous les patins sont au même niveau.
3. Si la caméra ne fait pas le point téléphone posé sur la plaque basse : plaque haute sur entretoises M3, à la hauteur qui marchait déjà.
4. `lister`, `calibrer`, puis `suivre`.

## Coûts indicatifs (non vérifiés, décembre 2026)

| Version | Coût |
|---|---|
| USB : 2 souris d'occasion (1–5 € pièce en ressourcerie) + Raspberry Pi Zero 2 W + hub + batterie | ~40–60 € |
| ESP32 : souris de récupération + ESP32 + 3 × 74LVC14 + batterie | ~15–25 € |

## Version finale : ce qui change

- **Garde au sol** : environ 3 mm, pour passer au-dessus d'un pion de carton seul (2 à 3 mm). Pas au-dessus des piles.
- Tout ce qui touche le plateau **pousse** un jeton léger au lieu de monter dessus, même une bille. Seules les billes de mesure doivent toucher, et elles portent alors le chariot. Une bille de souris n'est pas faite pour ça : il faudra des modules de bille porteurs, conçus d'après ce qu'on trouvera en ouvrant les souris.
- Avec quatre billes, celle qui heurte un pion et décroche est écartée par le logiciel, et les trois autres continuent de mesurer.
