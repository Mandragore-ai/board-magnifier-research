#!/usr/bin/env python3
"""
Odométrie du chariot Mandragore à 4 souris à boule.

Deux montages possibles, selon les souris trouvées :

  --source usb    Souris USB (ou PS/2 + adaptateur PS/2->USB *actif*), branchées
                  sur un hub USB. Tourne sur un Raspberry Pi (Zero 2 W ou mieux)
                  posé sur le chariot, ou sur n'importe quel PC Linux.
                  Installation : sudo apt install python3-evdev python3-numpy

  --source esp32  Mécanisme récupéré de n'importe quelle souris à boule, lu par
                  un ESP32 sur le chariot (croquis chariot_esp32.ino). L'ESP32
                  envoie ses crans en Wi-Fi ; ce programme tourne sur ton PC,
                  ton NAS ou un Pi, n'importe où sur le réseau local.
                  Installation : pip install numpy

Utilisation :
    python3 odometrie_souris.py lister    --source usb|esp32
    python3 odometrie_souris.py calibrer  --source usb|esp32 --distance 200
    python3 odometrie_souris.py suivre    --source usb|esp32 --telephone 192.168.1.42

Principe :
- Chaque souris donne des crans (dx, dy) dans son propre repère.
- L'étalonnage apprend, pour chaque souris, une matrice 2x2 (crans -> mm dans
  le repère du chariot : échelle, orientation, inversion) et la position de sa
  bille sur le chariot. On peut donc mélanger des modèles différents.
- À chaque pas, on résout aux moindres carrés le mouvement rigide du chariot
  (vx, vy, rotation). Si une bille est incohérente (patinage), on l'écarte.
- La pose (x, y, angle) est envoyée au téléphone en UDP (JSON). Le téléphone
  peut renvoyer une pose recalée par la caméra : {"recaler": [x, y, angle_deg]}.
"""
import argparse
import json
import math
import os
import select
import socket
import sys
import time

import numpy as np

FICHIER_CALIB = os.path.join(os.path.dirname(os.path.abspath(__file__)), "calibration.json")
PORT_POSE = 5005      # le téléphone écoute ici
PORT_RECALAGE = 5006  # ce programme écoute ici les recalages du téléphone
PORT_ESP32 = 5007     # ce programme écoute ici les crans envoyés par l'ESP32
SEUIL_PATINAGE_MM = 0.15  # écart au-delà duquel une bille est jugée incohérente


# ---------------------------------------------------------------- calculs purs
def etalonner(crans_x, crans_y, crans_rot, distance_mm, angle_rot_deg):
    """Calcule, pour chaque souris, la matrice crans->mm et la position de sa bille.

    crans_x[i]   : crans (cx, cy) cumulés de la souris i pendant la poussée en X
    crans_y[i]   : idem pendant la poussée en Y
    crans_rot[i] : idem pendant la rotation sur place
    Retourne une liste de dicts {"A": 2x2, "r": [x, y]} ; l'origine des r est
    ramenée au barycentre des billes.
    """
    souris = []
    theta = math.radians(angle_rot_deg)
    for cx, cy, cr in zip(crans_x, crans_y, crans_rot):
        C = np.column_stack([cx, cy]).astype(float)       # colonnes = poussées X puis Y
        if abs(np.linalg.det(C)) < 1e-6:
            raise ValueError("Une souris n'a presque rien mesuré : bille bloquée ou mal branchée ?")
        A = distance_mm * np.linalg.inv(C)                 # A @ C = distance * I
        m = A @ np.asarray(cr, float)                      # déplacement de la bille pendant la rotation (mm)
        # en repère chariot, la bille en r tourne autour du pivot c : m = theta * (-(ry - cy), rx - cx)
        r = np.array([m[1] / theta, -m[0] / theta])
        souris.append({"A": A, "r": r})
    centre = np.mean([s["r"] for s in souris], axis=0)
    for s in souris:
        s["r"] = s["r"] - centre
    return souris


def mouvement_chariot(mesures_mm, positions, seuil=SEUIL_PATINAGE_MM):
    """Mouvement rigide (vx, vy, w) le plus cohérent avec les mesures des billes.

    mesures_mm : liste de vecteurs (dx, dy) en mm, repère chariot
    positions  : liste des positions des billes (x, y) en mm
    Retourne (v, indices_utilisés).
    """
    def resoudre(ids):
        A, b = [], []
        for i in ids:
            x, y = positions[i]
            A += [[1, 0, -y], [0, 1, x]]
            b += list(mesures_mm[i])
        A, b = np.array(A), np.array(b)
        sol = np.linalg.lstsq(A, b, rcond=None)[0]
        res = A @ sol - b
        return sol, np.hypot(res[0::2], res[1::2])

    ids = list(range(len(positions)))
    sol, res = resoudre(ids)
    if len(ids) >= 3 and res.max() > seuil:
        ids.remove(int(res.argmax()))
        sol, _ = resoudre(ids)
    return sol, ids


def integrer(pose, v):
    """Ajoute le mouvement v (repère chariot) à la pose (x, y, angle) du monde."""
    x, y, a = pose
    am = a + v[2] / 2  # angle au milieu du pas
    c, s = math.cos(am), math.sin(am)
    return (x + c * v[0] - s * v[1], y + s * v[0] + c * v[1], a + v[2])


# ------------------------------------------------------- source : souris USB
class SourceUSB:
    """Souris vues par Linux (evdev), une par prise du hub."""

    def __init__(self):
        import evdev
        from evdev import ecodes
        self.ecodes = ecodes
        trouvees = []
        for chemin in evdev.list_devices():
            d = evdev.InputDevice(chemin)
            caps = d.capabilities()
            rel = caps.get(ecodes.EV_REL, [])
            if ecodes.REL_X in rel and ecodes.REL_Y in rel and ecodes.EV_ABS not in caps:
                trouvees.append(d)
        # tri par prise physique : l'ordre reste le même tant qu'on ne change pas les prises du hub
        self.appareils = sorted(trouvees, key=lambda d: d.phys or d.path)
        self.ids = [d.phys or d.path for d in self.appareils]
        self.noms = [f"{d.name} ({d.path})" for d in self.appareils]

    def prendre(self):
        for d in self.appareils:
            d.grab()  # le curseur de la machine ne bouge plus

    def lire(self, cumul):
        ec = self.ecodes
        prets, _, _ = select.select([d.fd for d in self.appareils], [], [], 0)
        for i, d in enumerate(self.appareils):
            if d.fd not in prets:
                continue
            try:
                for ev in d.read():
                    if ev.type == ec.EV_REL:
                        if ev.code == ec.REL_X:
                            cumul[i][0] += ev.value
                        elif ev.code == ec.REL_Y:
                            cumul[i][1] += ev.value
            except BlockingIOError:
                pass


# ----------------------------------------------------- source : ESP32 en Wi-Fi
class SourceESP32:
    """Crans cumulés envoyés par l'ESP32 : 'MS1 x0 y0 x1 y1 x2 y2 x3 y3'."""

    def __init__(self, attente=5.0):
        self.sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        self.sock.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        self.sock.bind(("", PORT_ESP32))
        self.sock.settimeout(attente)
        try:
            paquet, adresse = self.sock.recvfrom(256)
        except socket.timeout:
            sys.exit(f"Rien reçu de l'ESP32 sur le port {PORT_ESP32} en {attente:.0f} s. "
                     "Est-il allumé et sur le même Wi-Fi ?")
        self.precedent = self._decoder(paquet)
        n = len(self.precedent) // 2
        self.ids = [f"esp32:{i}" for i in range(n)]
        self.noms = [f"souris {i} sur l'ESP32 {adresse[0]}" for i in range(n)]
        self.sock.setblocking(False)

    @staticmethod
    def _decoder(paquet):
        champs = paquet.decode(errors="replace").split()
        if not champs or champs[0] != "MS1":
            raise ValueError("paquet inconnu")
        return [int(c) for c in champs[1:]]

    def prendre(self):
        pass

    def lire(self, cumul):
        dernier = None
        while True:  # on vide la file, seul le dernier paquet compte (les crans sont cumulés)
            try:
                dernier = self._decoder(self.sock.recv(256))
            except (BlockingIOError, ValueError):
                break
        if dernier is None or len(dernier) != len(self.precedent):
            return
        for i in range(len(cumul)):
            cumul[i][0] += dernier[2 * i] - self.precedent[2 * i]
            cumul[i][1] += dernier[2 * i + 1] - self.precedent[2 * i + 1]
        self.precedent = dernier


def ouvrir_source(nom):
    return SourceESP32() if nom == "esp32" else SourceUSB()


def mesurer_etape(source, consigne):
    n = len(source.ids)
    input(f"\n{consigne}\nPlace le chariot au départ, puis appuie sur Entrée.")
    source.lire([[0, 0] for _ in range(n)])  # oublie ce qui a bougé avant
    cumul = [[0, 0] for _ in range(n)]
    print("Vas-y. Appuie sur Entrée quand c'est fini.")
    while True:
        source.lire(cumul)
        if select.select([sys.stdin], [], [], 0.005)[0]:
            sys.stdin.readline()
            break
    print("  crans mesurés :", cumul)
    return cumul


# ------------------------------------------------------------------ commandes
def cmd_lister(args):
    source = ouvrir_source(args.source)
    for i, nom in enumerate(source.noms):
        print(f"[{i}] {nom}")
    if args.source == "esp32":
        print("Fais rouler chaque bille à la main : les crans doivent bouger.")
        cumul = [[0, 0] for _ in source.ids]
        try:
            while True:
                source.lire(cumul)
                print("  ".join(f"{i}:{c[0]:+6d},{c[1]:+6d}" for i, c in enumerate(cumul)), end="\r")
                time.sleep(0.05)
        except KeyboardInterrupt:
            print()


def cmd_calibrer(args):
    source = ouvrir_source(args.source)
    if len(source.ids) < 2:
        sys.exit(f"Seulement {len(source.ids)} souris trouvée(s).")
    print(f"{len(source.ids)} souris trouvées.")
    source.prendre()
    D = args.distance
    cx = mesurer_etape(source, f"1/3 — Pousse le chariot de {D:.0f} mm vers la DROITE, bien droit, le long d'une règle.")
    cy = mesurer_etape(source, f"2/3 — Pousse le chariot de {D:.0f} mm vers l'AVANT, bien droit, le long d'une règle.")
    cr = mesurer_etape(source, f"3/3 — Fais tourner le chariot sur place de {args.angle:.0f}° dans le sens "
                               "inverse des aiguilles d'une montre (contre une équerre).")
    souris = etalonner(cx, cy, cr, D, args.angle)
    donnees = {"source": args.source, "ids": source.ids,
               "souris": [{"A": s["A"].tolist(), "r": s["r"].tolist()} for s in souris]}
    with open(FICHIER_CALIB, "w") as f:
        json.dump(donnees, f, indent=2)
    print("\nPositions des billes (mm, depuis le centre) :")
    for i, s in enumerate(souris):
        crans_par_mm = 1 / math.sqrt(abs(np.linalg.det(s["A"])))
        print(f"  souris {i} : x={s['r'][0]:7.1f}  y={s['r'][1]:7.1f}   ~{crans_par_mm:.1f} crans/mm")
    print(f"Étalonnage enregistré dans {FICHIER_CALIB}")


def cmd_suivre(args):
    with open(FICHIER_CALIB) as f:
        calib = json.load(f)
    source = ouvrir_source(args.source)
    if calib.get("source", "usb") != args.source or calib["ids"] != source.ids:
        sys.exit("Les souris ne sont pas branchées comme à l'étalonnage. Recalibre.")
    source.prendre()
    n = len(source.ids)
    A = [np.array(s["A"]) for s in calib["souris"]]
    pos = [np.array(s["r"]) for s in calib["souris"]]

    envoi = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    envoi.setsockopt(socket.SOL_SOCKET, socket.SO_BROADCAST, 1)
    cible = (args.telephone or "255.255.255.255", PORT_POSE)
    ecoute = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    ecoute.bind(("", PORT_RECALAGE))
    ecoute.setblocking(False)

    pose = (0.0, 0.0, 0.0)
    ecartees = [0] * n
    periode = 1 / args.frequence
    print("Suivi en cours (Ctrl+C pour arrêter).")
    while True:
        t0 = time.monotonic()
        cumul = [[0, 0] for _ in range(n)]
        source.lire(cumul)
        if any(c != [0, 0] for c in cumul):
            mesures = [A[i] @ np.array(cumul[i], float) for i in range(n)]
            v, ids = mouvement_chariot(mesures, pos)
            for i in set(range(n)) - set(ids):
                ecartees[i] += 1
            pose = integrer(pose, v)
        try:
            msg = json.loads(ecoute.recv(1024))
            x, y, a = msg["recaler"]
            pose = (float(x), float(y), math.radians(float(a)))
        except (BlockingIOError, ValueError, KeyError, TypeError):
            pass
        etat = {"x": round(pose[0], 2), "y": round(pose[1], 2),
                "angle": round(math.degrees(pose[2]), 3), "patinages": ecartees}
        envoi.sendto(json.dumps(etat).encode(), cible)
        if args.verbeux:
            print(etat, end="\r")
        time.sleep(max(0, periode - (time.monotonic() - t0)))


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sp = p.add_subparsers(dest="cmd", required=True)

    def avec_source(sous):
        sous.add_argument("--source", choices=["usb", "esp32"], default="usb",
                          help="usb : souris sur hub USB ; esp32 : mécanismes lus par l'ESP32")
        return sous

    avec_source(sp.add_parser("lister")).set_defaults(f=cmd_lister)
    c = avec_source(sp.add_parser("calibrer"))
    c.add_argument("--distance", type=float, default=200, help="longueur des poussées droites (mm)")
    c.add_argument("--angle", type=float, default=90, help="angle de la rotation sur place (degrés)")
    c.set_defaults(f=cmd_calibrer)
    s = avec_source(sp.add_parser("suivre"))
    s.add_argument("--telephone", help="IP du téléphone (sinon diffusion sur le réseau local)")
    s.add_argument("--frequence", type=float, default=100, help="pas de calcul par seconde")
    s.add_argument("--verbeux", action="store_true")
    s.set_defaults(f=cmd_suivre)
    args = p.parse_args()
    args.f(args)


if __name__ == "__main__":
    main()
