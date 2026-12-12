# Pion lecteur — prototype au plus bas coût

**Statut : conception et test logiciel sur images simulées. Rien n'a encore été monté ni filmé sous un vrai pion.**

## Idée

Le téléphone n'a pas besoin de se promener sur le plateau. Un petit pion, par exemple le vaisseau d'un joueur de High Frontier, sait sur quel **nœud** il est posé et l'envoie à Mandragore. Le téléphone, posé n'importe où sur la table, affiche la zone agrandie, traduite et annotée à partir de l'image numérique du plateau. Le pion n'a **pas d'écran** : juste un capteur.

High Frontier est un cas favorable : un vaisseau par joueur, et une carte faite de nœuds reliés, pas un espace continu. Il suffit de savoir sur quel nœud on est, pas la position au millimètre.

## Trois façons de lire le nœud

| Piste | Coût indicatif par pion (non vérifié) | Principe | Limite |
|---|---|---|---|
| **1. Mini caméra + code imprimé** (ce prototype) | ~15 € (XIAO ESP32-S3 Sense ~14 $, batterie, LED) | Un code ArUco de 4 mm par nœud ; la caméra le lit à la pose | Mise au point de près et éclairage à valider ; codes visibles au stade proto |
| 2. Capteur de couleur + graphe du plateau | ~5–7 € (capteur couleur + ESP32-C3) | Une pastille de couleur par nœud ; deux nœuds voisins n'ont jamais la même couleur ; Mandragore lève l'ambiguïté avec le graphe | Un saut de plusieurs nœuds en une pose multiplie les candidats : le téléphone doit parfois faire confirmer |
| 3. Capteur d'une vieille souris optique | ~4–6 € (capteur récupéré + ESP32-C3) | Certains capteurs (ADNS-2610, ADNS-3080) livrent leur image (18×18 ou 30×30 px) : assez pour un code d'1 mm², presque invisible, façon tiptoi/OID | Savoir quelles souris contiennent ces capteurs ; lecture d'image lente |

La piste 1 valide toute la chaîne (code → lecture → nœud → téléphone). Les pistes 2 et 3 servent ensuite à baisser le coût. À plus long terme, les codes peuvent être imprimés directement dans le plateau à la fabrication.

## Matériel du prototype

- Seeed **XIAO ESP32-S3 Sense** (21 × 17,5 mm, caméra OV2640 comprise).
- Une LED blanche et sa résistance : sous un pion, il fait noir.
- Une petite batterie LiPo pour le pion autonome (facultative au premier essai : alimentation USB).
- Un socle imprimé en 3D qui tient la caméra à hauteur fixe au-dessus du plateau.

## Logiciel

1. **Sur l'ESP32** : l'exemple officiel *CameraWebServer* de l'IDE Arduino, avec `CAMERA_MODEL_XIAO_ESP32S3`. Il fournit `http://<ip>/capture`. Régler une petite résolution (QVGA) et les niveaux de gris.
2. **Sur le PC** : `lire_pion.py` récupère les images, décode le code le plus proche du centre, attend 3 lectures identiques et envoie `{"noeud": …, "nom": …}` au téléphone en UDP (port 5008).
3. `generer_etiquettes.py` produit la planche de codes à l'échelle (SVG, à imprimer à 100 % sur papier étiquette **mat**). `etiquettes_noeuds_000-119.svg` en est un exemple.
4. Le fichier `noeuds.csv` (`code;nom`) qui relie chaque code à un nœud reste **local** : ce dépôt ne publie aucun contenu de plateau.

Le décodage tourne d'abord sur PC pour régler la mise au point, la lumière et la taille des codes ; il pourra ensuite être porté sur l'ESP32.

## Ce que dit le test simulé

`test_decodage_simule.py` fabrique des vues de caméra : code de 4 mm sur fond sombre texturé, rotation quelconque, légère perspective, flou, bruit, éclairage inégal. Sur 200 vues par cas :

| Résolution au sol | Codes lus | Lectures fausses |
|---|---:|---:|
| 16 px/mm | 200/200 | 0 |
| 10 px/mm | 196/200 | 0 |
| 6 px/mm | 133/200 | 4 |
| 4 px/mm | 1/200 | 4 |

**Conséquence de conception :** viser au moins 10 px/mm. En QVGA (320 px de large), le champ doit faire au plus ~32 mm de large, soit une caméra à environ 2 à 2,5 cm du plateau. À cette distance, l'objectif d'origine ne fait probablement pas le point : il faudra le dévisser légèrement ou ajouter une petite lentille macro. **C'est le premier point à vérifier.** Les lectures fausses à basse résolution justifient le filtre de 3 lectures identiques.

Ces chiffres viennent d'images synthétiques ; ils ne remplacent pas un essai sous un vrai pion, sur un vrai plateau.

## Première séquence d'essai

1. Brancher la XIAO en USB, lancer *CameraWebServer*, trouver la hauteur et le réglage de mise au point où une étiquette de 4 mm est nette.
2. Ajouter la LED, photographier 20 étiquettes sous différents angles, décoder avec `lire_pion.py --images`.
3. Coller une dizaine d'étiquettes sur un plateau d'essai, poser et reposer le pion, noter les lectures manquées ou fausses.
4. Seulement ensuite : socle définitif, batterie, Bluetooth.

## Pour les cartes

La même caméra pourrait lire un code imprimé dans un coin de carte quand on pose la carte sur le lecteur. Ça ne s'applique pas aux dés.
