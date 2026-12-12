# Simule ce que voit la caméra du pion : code de 4 mm sur fond texturé sombre, 16 px/mm,
# perspective légère, flou, bruit, éclairage inégal ; vérifie le décodage.
import sys, cv2, numpy as np
import os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from lire_pion import creer_detecteur, lire_code
rng=np.random.default_rng(0); det=creer_detecteur()
dico=cv2.aruco.getPredefinedDictionary(cv2.aruco.DICT_4X4_1000)
def scene(ident, pxmm, flou, bruit, angle):
    W=320; img=(rng.random((240,W))*60+20).astype(np.float32)          # fond sombre texturé
    for _ in range(15): cv2.line(img,tuple(rng.integers(0,W,2)),tuple(rng.integers(0,240,2)),float(rng.integers(80,200)),1)
    taille=int(6*pxmm)                                                   # 4 mm + bord blanc = 6 cellules ≈ 6 mm
    m=cv2.aruco.generateImageMarker(dico,ident,int(4*pxmm)); m=cv2.copyMakeBorder(m,taille//6,taille//6,taille//6,taille//6,cv2.BORDER_CONSTANT,value=255)
    h=m.shape[0]; src=np.float32([[0,0],[h,0],[h,h],[0,h]])
    c=np.array([W/2+rng.normal(0,15),120+rng.normal(0,15)]); r=h/2
    pts=np.array([[-r,-r],[r,-r],[r,r],[-r,r]]); a=np.radians(angle)
    R=np.array([[np.cos(a),-np.sin(a)],[np.sin(a),np.cos(a)]]); dst=np.float32(pts@R.T+c+rng.normal(0,1.5,(4,2)))
    M=cv2.getPerspectiveTransform(src,dst); warped=cv2.warpPerspective(m,M,(W,240),borderValue=0).astype(np.float32)
    mask=cv2.warpPerspective(np.ones_like(m),M,(W,240)).astype(bool); img[mask]=warped[mask]*0.85+20
    img*=np.linspace(0.6,1.1,W)[None,:]                                  # éclairage inégal de la LED
    if flou: img=cv2.GaussianBlur(img,(0,0),flou)
    img+=rng.normal(0,bruit,img.shape); return np.clip(img,0,255).astype(np.uint8)
for pxmm,flou in [(16,0.8),(10,1.2),(6,1.5),(4,1.5)]:
    ok=0; faux=0; N=200
    for _ in range(N):
        ident=int(rng.integers(0,1000)); r=lire_code(det,scene(ident,pxmm,flou,6,rng.uniform(0,360))); ok+= r==ident; faux+= (r is not None and r!=ident)
    print(f"{pxmm:>2} px/mm, flou {flou} : {ok}/{N} codes lus, {faux} faux")
