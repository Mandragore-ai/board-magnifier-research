# État de la recherche

## Question technique

Connaître à chaque instant la position et l'angle d'un téléphone qui glisse sur un plateau imprimé, puis projeter les contacts de figurines sur son écran dans le repère de ce plateau. Le téléphone reste utilisable comme interface et fenêtre d'information. La position du téléphone, la détection d'un contact, l'identité d'une figurine et l'interprétation des règles sont quatre mesures distinctes.

## Travaux réalisés

### Calage manuel et capteurs du téléphone

Le banc `physical-board` du sandbox Mandragore sait afficher le plateau, régler son échelle et l'aligner manuellement. Il comprend un laboratoire de mouvement fondé sur les capteurs Android et des vues d'expérimentation. Ces fonctions constituent un banc d'essai logiciel ; la précision physique visée n'a pas été mesurée. L'accéléromètre intégré deux fois dérive. La caméra frontale regarde le plafond lorsque l'écran est vers le haut et n'offre pas de repère du plateau.

### Caméra arrière du Galaxy A13

Une vidéo de 30,02 s (902 images, 901 transitions) a été analysée à environ 1 cm du plateau. Le suivi initial a rendu une position sur 406/901 transitions (45,1 %), la mémoire v1 sur 349/901 (38,7 %), et la mémoire avec reprise locale v2 sur 495/901 (54,9 %). Le retour dans la zone initiale à 29 s est confirmé visuellement par 67 correspondances SIFT. La v2 a été ajustée sur la vidéo évaluée ; ce n'est ni un test aveugle ni une mesure d'erreur en millimètres.

Sur trois scènes de test à grille, l'ajout des lignes à la texture améliore la disponibilité d'une position : 22,6 % sur la grille vierge, 79,7 % sur le décor, 98,2 % sur le décor avec microcodes. Un passage du dernier essai présente pourtant environ 1 612 pixels et 35° de divergence par rapport au repère Micro-GPS. La sortie d'une position ne prouve donc pas sa justesse.

Un essai sur un extrait vidéo du plateau HF4A a donné 11 positions globales confirmées sur 186 images, 17 courtes positions relatives et 156 images sans position. Les zones ponctuellement retrouvées justifient l'étude d'un recalage visuel, sans établir un suivi continu.

### Capteurs optiques sous le téléphone

Un support R09 a été modélisé pour deux cartes optiques rondes de diamètre annoncé 32 mm, entraxe 82 mm, sous un Galaxy A13. Le déplacement de deux points distincts peut en principe livrer translation et rotation de l'ensemble. Le pas réel sur les textures des plateaux, le glissement des patins, la hauteur lentille-plateau, la synchronisation, le soulèvement et la dérive restent à mesurer. Aucune capture physique des PMW ne figure dans ce dossier.

La caméra arrière pourrait être utilisée **ponctuellement** pour rattacher la trajectoire relative à une image ou un repère du plateau. Cette fusion n'a pas été exécutée sur un enregistrement commun PMW + caméra. Une procédure de calage manuel reste nécessaire au prototype, notamment après une levée du téléphone.

### Décembre 2026 : les capteurs optiques accrochent mal sur HF4A

Un essai avec des capteurs de souris optiques sur le plateau HF4A a montré un **mauvais accrochage**. C'est une observation qualitative, sans trace enregistrée. L'explication avancée : le capteur filme la surface et a besoin de texture. Or le plateau est en grande partie noir, uni et pelliculé. Le noir absorbe l'éclairage, l'uni n'offre rien à suivre, le brillant fait des reflets, et la tolérance de hauteur du capteur (1 à 2 mm) aggrave les décrochages. La caméra du téléphone sert au recalage, mais pas à mesurer finement le déplacement entre deux recalages.

Trois solutions ont été examinées pour la mesure fine, dans cet ordre de priorité :

1. **Billes de souris à boule récupérées** (priorité). La bille ne dépend ni de la couleur ni du brillant. On réutilise le bloc complet de vieilles souris : bille, rouleaux, roues ajourées, capteurs infrarouges, galet à ressort, carte et coque. Une simulation compare 1 à 4 billes (voir [le prototype](../prototype/chariot-souris-a-boule/README.md)). Quatre billes qui flottent chacune sont les plus robustes au patinage (1,4 mm d'erreur médiane après 1,5 m avec 1 % de patinage), mais quatre souris sont trop encombrantes. Le premier prototype en utilise **deux**, sur la longueur du téléphone (1,6 mm sans patinage en simulation), pour valider le principe sur plateau vide. Le taux de patinage réel sur plateau pelliculé reste à mesurer.
2. **Capteur optique adapté aux surfaces difficiles** (second choix, gardé). Il s'agit d'un capteur gamer récent (PMW3360/3389), mieux réglé en hauteur, ou de la technologie Darkfield de Logitech, qui suit même sur du verre mais ne se trouve qu'en récupérant la carte d'une souris MX. Atouts : pas de pièce mobile, pas d'encrassement, pas de patinage, module compact. Mais le capteur doit rester à 1 à 2 mm du plateau : **aucun gain de garde au sol** par rapport à la bille.
3. **Film à motif de points** (troisième, coût et travail plus élevés). Un film transparent mat porte un motif de points façon Anoto, éventuellement en encre fluorescente UV, invisible en lumière normale. Lu par une caméra, il donne une **position absolue sans dérive**, et le film mat supprime le brillant. Il faut couvrir chaque plateau et écrire le décodeur. Piège à tester : les azurants du papier brillent eux-mêmes sous UV.

**Contrainte pour la version finale.** Le chariot doit avoir environ 3 mm de garde au sol pour passer au-dessus d'un pion de carton seul (2 à 3 mm), mais pas des piles. Tout point de contact pousse un jeton léger au lieu de monter dessus : seules les billes de mesure doivent toucher. Il faut alors des modules de bille porteurs, à concevoir après avoir ouvert de vraies souris, car leur construction varie d'un modèle à l'autre.

### Décembre 2026 : la caméra plus haute, expérience prioritaire

Les essais caméra d'octobre filmaient à environ 1 cm du plateau : la vue ne couvrait qu'un timbre-poste, et le suivi d'image en image dérivait. L'idée du « chariot à vision » est de tenir la caméra arrière à **10–15 cm**. Elle voit alors 15 à 40 cm de plateau, avec l'ultra grand-angle éventuellement. On recherche **chaque image sur la carte entière** (SIFT puis homographie RANSAC) au lieu de suivre un déplacement relatif. Il n'y a pas d'accumulation d'erreur, et le calcul ne fait appel à aucune IA.

Une simulation sur l'image de référence HF4A a été faite avec exposition variable, reflet, flou, bruit, couleurs décalées, 3 à 8 pions dans le champ et distorsion de grand-angle non corrigée. Pour des champs de 15 à 40 cm, 80 vues sur 80 ont été retrouvées dans chaque cas, avec une erreur médiane de 0,13 à 0,25 mm, aucune position fausse, et 160 à 250 ms de calcul. **Limite majeure :** les vues proviennent de la même image que la référence. L'édition réelle du plateau (VF/VO), les reflets, la mise au point de près et l'optique du téléphone restent à éprouver.

Le laboratoire correspondant est prêt sur la branche `claude/hf4a-camera-localisation-20261212` du dépôt Mandragore. Il comprend le service OpenCV, une page téléphone et un outil qui analyse des photos sans déploiement. Si l'essai réel confirme la simulation, cette voie rend les billes et les capteurs inutiles pour le chariot : **le téléphone suffit**. Elle passe donc en tête.

### Décembre 2026 : piste dérivée, le pion lecteur

Le téléphone qui glisse reste encombrant et immobilisé. Le pion lecteur inverse le dispositif : un **petit pion sans écran** sait sur quel nœud il est posé et l'envoie à Mandragore. Le téléphone, posé à côté, affiche la zone agrandie et traduite à partir de l'image numérique du plateau. HF4A s'y prête bien : un vaisseau par joueur, et une carte faite de nœuds plutôt qu'un espace continu. Trois façons de lire le nœud sont décrites dans [le prototype](../prototype/pion-lecteur/README.md) : mini caméra et code ArUco imprimé (prototype, ~15 €), capteur de couleur et graphe du plateau (~5–7 €), capteur d'image de vieille souris optique et code d'1 mm² (~4–6 €, capteurs à identifier). Les codes optiques OID des produits tiptoi (1 mm², environ 15 000 codes, peu visibles) montrent qu'un marquage quasi invisible imprimé dans le plateau est industriellement possible. Aucun module lecteur OID vendu seul n'a été trouvé.

## Décision actuelle

*Mise à jour du 12 décembre 2026.* **Priorité : l'essai téléphone seul**, caméra arrière à 10–15 cm, localisée sur la carte de référence. Il ne demande aucun matériel. Si cet essai échoue sur le vrai plateau, construire le **chariot à deux souris à boule** (montage bas, plateau vide) avec recalage manuel ou par caméra, et mesurer le patinage réel. Le montage R09 à deux capteurs optiques passe en **second choix**, et le film à motif de points en troisième. En parallèle, prototyper le **pion lecteur** à caméra et codes ArUco, qui valide la chaîne nœud → Mandragore → téléphone. Mesurer séparément le suivi du téléphone et les contacts des figurines, puis seulement leur composition. Les repères imprimés ajoutés au plateau restent une option si le plateau peut être modifié et si l'éditeur l'autorise.

## Sources de travail internes

Les chiffres ci-dessus ont été extraits des dossiers locaux suivants, qui contiennent aussi des images ou vidéos de jeu non republiées ici :

- `output/a13-camera-only-20261025/RESULTATS-A13.html`
- `output/a13-grid-microgps-20261025/RESULTATS-MICROGPS-GRILLES-A13.html`
- `mandragore-sandbox-prod-sync/experiments/tabletop-kit/physical-board/markerless/README.md`
- `mandragore-sandbox-prod-sync/experiments/tabletop-kit/physical-board/README.md`
- `output/stl/HF4A-A13-R09/validation.json`

Références techniques publiques : [RP2040/PMW3360](https://github.com/jfedor2/rp2040-pmw3360), [LilyGo T7-S3](https://github.com/Xinyuan-LilyGO/T7-S3), [SurfaceSliding](https://www2.informatik.uni-stuttgart.de/zdi/buecherei/NCSTRL_listings/FAK/2016.html.en), [Minput](https://www.chrisharrison.net/index.php/Research/Minput). Elles étayent l'intérêt de l'approche, sans valider ce prototype.
