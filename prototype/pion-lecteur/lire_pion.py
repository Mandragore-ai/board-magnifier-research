#!/usr/bin/env python3
"""
Prototype de pion lecteur : quel nœud du plateau est sous le pion ?

Chaîne du prototype :
  caméra du pion (XIAO ESP32-S3 Sense, croquis d'exemple « CameraWebServer »)
  -> images JPEG en Wi-Fi -> ce programme (PC ou NAS) décode le code ArUco
  -> envoie le nœud au téléphone en UDP (JSON) : {"noeud": 42, "nom": "...", "t": ...}

Le décodage se fait d'abord sur PC pour régler la mise au point, l'éclairage et
la taille des codes. Il pourra ensuite être porté sur l'ESP32 lui-même.

    pip install opencv-contrib-python numpy
    python3 lire_pion.py --camera http://192.168.1.50/capture --noeuds noeuds.csv
    python3 lire_pion.py --camera 0                 # webcam du PC, pour tester
    python3 lire_pion.py --images dossier_photos/   # photos prises sous le pion

noeuds.csv (facultatif) : deux colonnes « code;nom », ex. « 42;L1 Mars ».
Il reste local : ce dépôt ne publie aucun contenu de plateau.
"""
import argparse
import glob
import json
import os
import socket
import time
import urllib.request

import cv2
import numpy as np

PORT_TELEPHONE = 5008


def charger_noeuds(chemin):
    noms = {}
    if chemin and os.path.exists(chemin):
        with open(chemin, encoding="utf-8") as f:
            for ligne in f:
                if ";" in ligne and not ligne.startswith("#"):
                    code, nom = ligne.rstrip("\n").split(";", 1)
                    if code.strip().isdigit():
                        noms[int(code)] = nom.strip()
    return noms


def creer_detecteur():
    dico = cv2.aruco.getPredefinedDictionary(cv2.aruco.DICT_4X4_1000)
    params = cv2.aruco.DetectorParameters()
    params.cornerRefinementMethod = cv2.aruco.CORNER_REFINE_SUBPIX
    return cv2.aruco.ArucoDetector(dico, params)


def lire_code(detecteur, image):
    """Renvoie le code le plus proche du centre de l'image (sous l'axe du pion), ou None."""
    gris = image if image.ndim == 2 else cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)
    coins, ids, _ = detecteur.detectMarkers(gris)
    if ids is None or len(ids) == 0:
        return None
    ids = np.asarray(ids).reshape(-1)  # forme (N,1) ou (N,) selon la version d'OpenCV
    centre = np.array(gris.shape[::-1]) / 2
    distances = [np.linalg.norm(np.asarray(c).reshape(-1, 2).mean(axis=0) - centre) for c in coins]
    return int(ids[int(np.argmin(distances))])


def images_camera(source):
    if source.isdigit():
        cap = cv2.VideoCapture(int(source))
        while True:
            ok, img = cap.read()
            if ok:
                yield img
    else:
        while True:
            try:
                data = urllib.request.urlopen(source, timeout=2).read()
                img = cv2.imdecode(np.frombuffer(data, np.uint8), cv2.IMREAD_GRAYSCALE)
                if img is not None:
                    yield img
            except OSError:
                time.sleep(0.2)


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    g = p.add_mutually_exclusive_group(required=True)
    g.add_argument("--camera", help="URL /capture de l'ESP32, ou numéro de webcam")
    g.add_argument("--images", help="dossier de photos à décoder (test hors ligne)")
    p.add_argument("--noeuds", help="fichier code;nom")
    p.add_argument("--telephone", help="IP du téléphone (sinon diffusion locale)")
    p.add_argument("--stabilite", type=int, default=3, help="lectures identiques avant d'annoncer un nœud")
    a = p.parse_args()

    detecteur = creer_detecteur()
    noms = charger_noeuds(a.noeuds)

    if a.images:
        for chemin in sorted(glob.glob(os.path.join(a.images, "*"))):
            img = cv2.imread(chemin, cv2.IMREAD_GRAYSCALE)
            if img is not None:
                code = lire_code(detecteur, img)
                print(f"{os.path.basename(chemin)} : {code if code is not None else 'aucun code'}"
                      f"{' — ' + noms[code] if code in noms else ''}")
        return

    envoi = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    envoi.setsockopt(socket.SOL_SOCKET, socket.SO_BROADCAST, 1)
    cible = (a.telephone or "255.255.255.255", PORT_TELEPHONE)
    annonce, candidat, compte = None, None, 0
    for img in images_camera(a.camera):
        code = lire_code(detecteur, img)
        if code is None:
            continue  # pion soulevé ou entre deux nœuds : on garde le dernier nœud annoncé
        compte = compte + 1 if code == candidat else 1
        candidat = code
        if compte >= a.stabilite and code != annonce:
            annonce = code
            msg = {"noeud": code, "nom": noms.get(code, ""), "t": time.time()}
            envoi.sendto(json.dumps(msg).encode(), cible)
            print(f"nœud {code} {noms.get(code, '')}")


if __name__ == "__main__":
    main()
