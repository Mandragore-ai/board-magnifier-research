#!/usr/bin/env python3
"""
Génère le SVG de découpe laser des plaques du chariot à souris à boule.

  --souris 2 (défaut, prototype compact) : deux coques de souris posées en
      travers, l'une derrière l'autre, sous le téléphone. La fenêtre caméra
      est en bout, là où tombe la caméra du téléphone. Le chariot fait à peu
      près la taille du téléphone.
  --souris 4 : quatre coques en carré, fenêtre au centre (plus fiable quand ça
      patine, mais grand).

  Plaque basse : se pose SUR les coques inférieures des souris (bille, rouleaux,
                 carte et câble restent dans leur coque d'origine). Contours
                 gravés pour placer les coques, fenêtre caméra, trous d'entretoise.
  Plaque haute : porte le téléphone. Facultative : si la caméra fait le point
                 posée directement sur la plaque basse, inutile.

Rouge = découpe, bleu = gravure légère (marquage). Unités : mm.

Mesure UNE coque inférieure (sans le dessus de la souris) et lance par ex. :
    python3 plaques_chariot.py --long 112 --large 60
"""
import argparse


def rect(x, y, w, h, r, couleur):
    return (f'<rect x="{x:.2f}" y="{y:.2f}" width="{w:.2f}" height="{h:.2f}" rx="{r:.2f}" '
            f'fill="none" stroke="{couleur}" stroke-width="0.1"/>')


def cercle(cx, cy, d, couleur):
    return f'<circle cx="{cx:.2f}" cy="{cy:.2f}" r="{d/2:.2f}" fill="none" stroke="{couleur}" stroke-width="0.1"/>'


def texte(x, y, t, taille=3.5):
    return (f'<text x="{x:.2f}" y="{y:.2f}" font-family="sans-serif" font-size="{taille}" '
            f'fill="none" stroke="blue" stroke-width="0.1" text-anchor="middle">{t}</text>')


def disposition_2(a):
    """Deux coques en travers, fenêtre caméra en bout. Renvoie W, H, fenêtre, coques, téléphone."""
    m = a.marge
    fy = m + a.cam_haut                                   # centre de la fenêtre (= caméra)
    y1 = fy + a.fenetre / 2 + 4                           # début de la première coque
    y2 = y1 + a.large + a.ecart
    fin = y2 + a.large
    W = max(a.long, a.tel_large) + 2 * m
    H = max(m + a.tel_long, fin) + m
    cx = W / 2
    coques = [(cx - a.long / 2, y1, a.long, a.large), (cx - a.long / 2, y2, a.long, a.large)]
    tel = (cx - a.cam_cote, m, a.tel_large, a.tel_long)   # caméra au-dessus de la fenêtre
    fen = (cx - a.fenetre / 2, fy - a.fenetre / 2)
    return W, H, fen, coques, tel, f"billes espacées d'environ {a.large + a.ecart:.0f} mm"


def disposition_4(a):
    m = a.marge
    W = 2 * a.large + a.ecart + 2 * m
    H = 2 * a.long + a.ecart + 2 * m
    coques = [(m + ix * (a.large + a.ecart), m + iy * (a.long + a.ecart), a.large, a.long)
              for ix in range(2) for iy in range(2)]
    fen = (W / 2 - a.fenetre / 2, H / 2 - a.fenetre / 2)
    tel = (W / 2 - a.cam_cote, H / 2 - a.cam_haut, a.tel_large, a.tel_long)
    return W, H, fen, coques, tel, (f"billes espacées d'environ {a.large + a.ecart:.0f} x "
                                     f"{a.long + a.ecart:.0f} mm")


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--souris", type=int, choices=[2, 4], default=2)
    p.add_argument("--long", type=float, default=112, help="longueur d'une coque de souris")
    p.add_argument("--large", type=float, default=60, help="largeur d'une coque de souris")
    p.add_argument("--ecart", type=float, default=None, help="espace entre les coques (défaut : 4 si 2 souris, 34 si 4)")
    p.add_argument("--marge", type=float, default=7, help="débord de la plaque autour des coques")
    p.add_argument("--fenetre", type=float, default=28, help="côté de la fenêtre caméra")
    p.add_argument("--trou", type=float, default=3.2, help="diamètre des trous d'entretoise (M3)")
    p.add_argument("--tel-long", type=float, default=160, help="longueur du téléphone")
    p.add_argument("--tel-large", type=float, default=76, help="largeur du téléphone")
    p.add_argument("--cam-haut", type=float, default=15, help="bord haut du téléphone -> centre caméra")
    p.add_argument("--cam-cote", type=float, default=20, help="bord latéral du téléphone -> centre caméra")
    p.add_argument("--sortie", default="plaques_chariot.svg")
    a = p.parse_args()
    if a.ecart is None:
        a.ecart = 4 if a.souris == 2 else 34

    W, H, fen, coques, tel, info = (disposition_2 if a.souris == 2 else disposition_4)(a)
    espace = 10
    el = []
    for n, ox in enumerate([0, W + espace]):
        haute = n == 1
        el.append(rect(ox, 0, W, H, 6, "red"))
        el.append(rect(ox + fen[0], fen[1], a.fenetre, a.fenetre, 2, "red"))
        for tx in (ox + 4.5, ox + W - 4.5):
            for ty in (4.5, H - 4.5):
                el.append(cercle(tx, ty, a.trou, "red"))
        if not haute:
            for (x, y, w, h) in coques:
                el.append(rect(ox + x, y, w, h, 10, "blue"))
            el.append(texte(ox + W / 2, H - 2, "plaque basse - sur les coques"))
        else:
            x, y, w, h = tel
            el.append(rect(ox + x, y, w, h, 8, "blue"))
            el.append(texte(ox + W / 2, H - 2, "plaque haute - telephone"))

    total_w = 2 * W + espace
    svg = (f'<svg xmlns="http://www.w3.org/2000/svg" width="{total_w:.1f}mm" height="{H:.1f}mm" '
           f'viewBox="0 0 {total_w:.2f} {H:.2f}">\n' + "\n".join(el) + "\n</svg>\n")
    with open(a.sortie, "w") as fh:
        fh.write(svg)
    print(f"{a.sortie} : {a.souris} souris, plaques de {W:.0f} x {H:.0f} mm ({info})")


if __name__ == "__main__":
    main()
