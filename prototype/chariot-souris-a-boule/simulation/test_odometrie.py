import sys, math, numpy as np
import os; sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
from odometrie_souris import etalonner, mouvement_chariot, integrer
rng=np.random.default_rng(3)
# 4 souris : position réelle de la bille, orientation, miroir, résolution (crans/mm)
vrai=[]
for (x,y) in [(-48,-62),(48,-62),(48,62),(-48,62)]:
    ang=rng.choice([0,90,180,270])+rng.normal(0,2)
    a=math.radians(ang); R=np.array([[math.cos(a),-math.sin(a)],[math.sin(a),math.cos(a)]])
    if rng.random()<0.5: R=R@np.diag([1,-1])
    cpi=rng.choice([200,300,400]); k=cpi/25.4
    vrai.append(dict(r=np.array([x+5.0,y-3.0]), M=k*np.linalg.inv(R)))  # mm chariot -> crans
def crans(mvts):  # liste de (vx,vy,w) en repère chariot ; renvoie crans cumulés par souris
    out=[np.zeros(2) for _ in vrai]
    for v in mvts:
        for i,s in enumerate(vrai):
            d=np.array([v[0]-v[2]*s['r'][1], v[1]+v[2]*s['r'][0]])
            out[i]+=s['M']@d
    return [np.round(o) for o in out]
N=400
cx=crans([(200/N,0,0)]*N); cy=crans([(0,200/N,0)]*N)
pivot=np.array([12.0,-7.0]); th=math.radians(90)/N
cr=crans([( th*pivot[1], -th*pivot[0], th)]*N)   # rotation autour du pivot
cal=etalonner(cx,cy,cr,200,90)
A=[c['A'] for c in cal]; pos=[c['r'] for c in cal]
centre=np.mean([s['r'] for s in vrai],axis=0)
print('erreur positions billes (mm):',[round(float(np.linalg.norm(p-(s['r']-centre))),2) for p,s in zip(pos,vrai)])
# parcours avec patinage de la souris 2 sur 5 % des pas
pose=(0,0,0); vraie=(0,0,0); acc=[np.zeros(2) for _ in vrai]; last=[np.zeros(2) for _ in vrai]
for k in range(3000):
    v=np.array([math.cos(k/300), math.sin(k/170), 0.002*math.sin(k/90)])
    meas=[]
    for i,s in enumerate(vrai):
        d=np.array([v[0]-v[2]*(s['r'][1]-centre[1]), v[1]+v[2]*(s['r'][0]-centre[0])])
        if i==2 and rng.random()<0.05: d*=0.3
        acc[i]+=s['M']@d; q=np.round(acc[i]); meas.append(A[i]@(q-last[i])); last[i]=q
    sol,ids=mouvement_chariot(meas,pos)
    pose=integrer(pose,sol); vraie=integrer(vraie,v)
print('après 3 m : erreur position %.2f mm, angle %.3f°'%(math.hypot(pose[0]-vraie[0],pose[1]-vraie[1]), math.degrees(pose[2]-vraie[2])))
