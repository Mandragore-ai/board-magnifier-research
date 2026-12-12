import numpy as np
rng=np.random.default_rng(1)
STEP=1.0; N=1500          # 1,5 m de parcours par essai
RES=0.04                  # mm par cran (bille 20 mm, rouleau + AS5600)
NOISE=0.01                # mm de bruit par mesure
def trial(pos, p_slip, p_contact=0.0, gyro=False):
    pos=np.array(pos,float); n=len(pos)
    scale=1+rng.normal(0,0.005,n)           # 0,5 % d'erreur de diamètre/étalonnage
    acc=np.zeros((n,2)); last=np.zeros((n,2))
    est=np.zeros(3); true=np.zeros(3)
    for k in range(N):
        d=np.array([STEP*np.cos(k/200), STEP*np.sin(k/140), 0.003*np.sin(k/60)])
        c,s=np.cos(true[2]),np.sin(true[2])
        dl=np.array([c*d[0]+s*d[1], -s*d[0]+c*d[1], d[2]])
        true+=d
        meas=np.zeros((n,2))
        for i,(x,y) in enumerate(pos):
            m=np.array([dl[0]-dl[2]*y, dl[1]+dl[2]*x])*scale[i]
            if rng.random()<p_contact: m=np.zeros(2)          # bille décollée
            elif rng.random()<p_slip: m*=rng.uniform(0,0.5)   # patinage
            acc[i]+=m+rng.normal(0,NOISE,2)
            q=np.round(acc[i]/RES)*RES
            meas[i]=q-last[i]; last[i]=q
        if gyro:
            dth=dl[2]+rng.normal(0,0.0003)+0.00003   # gyro téléphone: bruit + biais
            m=meas[0]; x,y=pos[0]
            sol=np.array([m[0]+dth*y, m[1]-dth*x, dth])
        else:
            def solve(ids):
                A=[];b=[]
                for i in ids:
                    x,y=pos[i]; A+=[[1,0,-y],[0,1,x]]; b+=list(meas[i])
                A=np.array(A); b=np.array(b)
                sol=np.linalg.lstsq(A,b,rcond=None)[0]; r=A@sol-b
                return sol, np.hypot(r[0::2],r[1::2])
            ids=list(range(n)); sol,res=solve(ids)
            if n>=3 and res.max()>0.1:   # une bille incohérente -> on l'écarte
                w=int(res.argmax()); sol,_=solve([i for i in ids if i!=w])
        c,s=np.cos(est[2]),np.sin(est[2])
        est+=np.array([c*sol[0]-s*sol[1], s*sol[0]+c*sol[1], sol[2]])
    return np.hypot(*(est[:2]-true[:2])), abs(est[2]-true[2])*180/np.pi

tri=[(-50,-30),(50,-30),(0,55)]
quad=[(-50,-40),(50,-40),(50,40),(-50,40)]
cfgs=[('1 bille + gyro téléphone',dict(pos=[(0,0)],gyro=True)),
      ('2 billes + 1 appui libre',dict(pos=[(-50,0),(50,0)])),
      ('3 billes à ressort',dict(pos=tri)),
      ('4 billes à ressort',dict(pos=quad)),
      ('4 billes rigides',dict(pos=quad,p_contact=0.15))]
for p in [0.0,0.01,0.05]:
    print(f'\n=== patinage sur {p*100:.0f} % des mesures (1,5 m parcourus)')
    for name,c in cfgs:
        e=np.array([trial(p_slip=p,**c) for _ in range(30)])
        print(f'{name:26s} position méd {np.median(e[:,0]):5.1f} mm  pire 5% {np.percentile(e[:,0],95):5.1f} mm | angle méd {np.median(e[:,1]):4.2f}°')
