#!/usr/bin/env python3
"""
Planche d'étiquettes pour le prototype de pion lecteur.

Chaque nœud du plateau reçoit un petit code ArUco (dictionnaire 4x4, jusqu'à
1000 codes distincts), à coller sur le nœud ou juste à côté. Le pion le lit
avec sa caméra et Mandragore en déduit le nœud.

Sortie : un SVG à l'échelle (mm), à imprimer à 100 % sur papier étiquette mat
(le brillant gêne la caméra), ou à découper. Le numéro est imprimé sous chaque
code pour la pose ; il ne sert pas à la lecture.

    pip install opencv-contrib-python numpy
    python3 generer_etiquettes.py --premier 0 --nombre 120 --taille 4
"""
import argparse

import cv2


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--premier", type=int, default=0)
    p.add_argument("--nombre", type=int, default=120)
    p.add_argument("--taille", type=float, default=4.0, help="côté du code noir, en mm (bord blanc en plus)")
    p.add_argument("--colonnes", type=int, default=20)
    p.add_argument("--sortie", default="etiquettes_noeuds.svg")
    a = p.parse_args()

    dico = cv2.aruco.getPredefinedDictionary(cv2.aruco.DICT_4X4_1000)
    cellule = a.taille / 6            # 4x4 bits + bordure noire d'une cellule de chaque côté
    marge = cellule                   # zone blanche obligatoire autour du code
    pas_x = a.taille + 2 * marge + 2
    pas_y = a.taille + 2 * marge + 4  # place pour le numéro
    lignes = -(-a.nombre // a.colonnes)
    W, H = a.colonnes * pas_x + 4, lignes * pas_y + 4

    el = []
    for k in range(a.nombre):
        ident = a.premier + k
        if ident >= 1000:
            break
        img = cv2.aruco.generateImageMarker(dico, ident, 6)  # 6x6 pixels = 1 pixel par cellule
        ox = 2 + (k % a.colonnes) * pas_x + marge
        oy = 2 + (k // a.colonnes) * pas_y + marge
        el.append(f'<rect x="{ox - marge:.3f}" y="{oy - marge:.3f}" width="{a.taille + 2 * marge:.3f}" '
                  f'height="{a.taille + 2 * marge:.3f}" fill="white" stroke="#bbb" stroke-width="0.05"/>')
        for i in range(6):
            for j in range(6):
                if img[i, j] < 128:
                    el.append(f'<rect x="{ox + j * cellule:.3f}" y="{oy + i * cellule:.3f}" '
                              f'width="{cellule + 0.01:.3f}" height="{cellule + 0.01:.3f}" fill="black"/>')
        el.append(f'<text x="{ox + a.taille / 2:.3f}" y="{oy + a.taille + marge + 2.2:.3f}" '
                  f'font-family="sans-serif" font-size="1.8" text-anchor="middle">{ident}</text>')

    svg = (f'<svg xmlns="http://www.w3.org/2000/svg" width="{W:.1f}mm" height="{H:.1f}mm" '
           f'viewBox="0 0 {W:.2f} {H:.2f}"><rect width="100%" height="100%" fill="white"/>\n'
           + "\n".join(el) + "\n</svg>\n")
    with open(a.sortie, "w") as f:
        f.write(svg)
    print(f"{a.sortie} : codes {a.premier} à {a.premier + a.nombre - 1}, {a.taille} mm, planche {W:.0f} x {H:.0f} mm")


if __name__ == "__main__":
    main()
