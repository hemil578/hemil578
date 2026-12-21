import numpy as np, cv2
from scipy import ndimage as ndi
D='/tmp/claude-0/s/181048528419/scratchpad/kie/'
src=cv2.imread(D+'src.jpg').astype(np.float32)
w=cv2.imread(D+'out1_white.png').astype(np.float32)
t=cv2.imread(D+'out4_fullref.png').astype(np.float32)
H,W=src.shape[:2]; FL=1953
# --- person mask from the two AI takes (backgrounds differ, person agrees)
d=np.abs(cv2.GaussianBlur(w,(0,0),2)-cv2.GaussianBlur(t,(0,0),2)).max(2)
person=ndi.binary_opening(d<40,iterations=3)
lab,n=ndi.label(person); person=lab==(1+int(np.argmax(ndi.sum(person,lab,range(1,n+1)))))
holes=ndi.binary_fill_holes(person)&~person; hl,hn=ndi.label(holes)
for i,sz in enumerate(ndi.sum(holes,hl,range(1,hn+1))):
    if sz<1500: person|=(hl==i+1)
# --- clean wall: robust smooth fit above the floor line, away from the person
far=~ndi.binary_dilation(person,iterations=50)
yy,xx=np.mgrid[0:H,0:W]
def feats(X,Y): return np.stack([X**i*Y**j for i in range(4) for j in range(4) if i+j<=4],-1)
tb=cv2.GaussianBlur(t,(0,0),3)
wallfit=np.zeros_like(t)
sel=far&(yy<FL-25); ys,xs=np.where(sel); idx=np.random.default_rng(0).choice(len(ys),min(60000,len(ys)),replace=False); ys,xs=ys[idx],xs[idx]
F=feats(xs/W*2-1,ys/H*2-1); Fa=feats((xx/W*2-1),(yy/H*2-1)).reshape(-1,F.shape[1])
for c in range(3):
    v=tb[ys,xs,c]; k=np.ones(len(v),bool)
    for _ in range(5):
        coef,*_=np.linalg.lstsq(F[k],v[k],rcond=None); r=v-F@coef; k=np.abs(r)<2*r[k].std()
    wallfit[...,c]=(Fa@coef).reshape(H,W)
rng=np.random.default_rng(1)
wallfit+=rng.normal(0,1.4,(H,W,1)).astype(np.float32)
# floor: keep AI floor; soften the wall/floor seam
wall_a=np.clip((FL-yy-0)/1.0,0,1).astype(np.float32)
bg=wall_a[...,None]*wallfit+(1-wall_a[...,None])*t
seam=np.exp(-((yy-FL)/10.0)**2)[...,None]
bg=bg*(1-seam*0.7)+cv2.GaussianBlur(bg,(1,0),sigmaX=0.1,sigmaY=6)*seam*0.7 if False else bg
band=(np.abs(yy-FL)<18)[...,None].astype(np.float32)
bgv=cv2.GaussianBlur(bg,(0,0),sigmaX=0.5,sigmaY=7)
bg=bg*(1-band)+bgv*band
# keep AI pixels right around the person (edges, hair), smooth wall elsewhere
near=cv2.GaussianBlur(ndi.binary_dilation(person,iterations=22).astype(np.float32),(0,0),12)[...,None]
outer=near*t+(1-near)*bg
# boot contact shadow on the floor
ys_p,xs_p=np.where(person); yb=ys_p.max(); low=ys_p>yb-130; xb0,xb1=xs_p[low].min(),xs_p[low].max(); cx=(xb0+xb1)/2
sh=np.zeros((H,W),np.float32); cv2.ellipse(sh,(int(cx),int(yb-12)),(int((xb1-xb0)*0.8),34),0,0,360,1,-1); sh=cv2.GaussianBlur(sh,(0,0),20)
sh2=np.zeros((H,W),np.float32); cv2.ellipse(sh2,(int(cx),int(yb-6)),(int((xb1-xb0)*0.5),12),0,0,360,1,-1); sh2=cv2.GaussianBlur(sh2,(0,0),6)
floor_only=(yy>FL-5).astype(np.float32)
outer=outer*(1-0.30*(sh*floor_only)[...,None])*(1-0.35*(sh2*floor_only)[...,None])
# --- person: original fine detail, broad light/colour from the AI take
pm=cv2.GaussianBlur(person.astype(np.float32),(0,0),2)
def mblur(img,s):
    return cv2.GaussianBlur(img*pm[...,None],(0,0),s)/np.maximum(cv2.GaussianBlur(pm,(0,0),s)[...,None],1e-3)
ratio=np.clip((mblur(t,14)+12)/(mblur(src,14)+12),0.6,1.7)
relit=src*ratio
edge=np.clip(cv2.GaussianBlur(person.astype(np.float32),(0,0),9),0,1)
wrap=(np.clip((1-edge)*2.2,0,1)*pm*0.3)[...,None]
relit=relit*(1-wrap)+cv2.GaussianBlur(outer,(0,0),10)*wrap
inner=ndi.binary_erosion(person,iterations=7)
dd=np.abs(cv2.GaussianBlur(src,(0,0),2)-cv2.GaussianBlur(t,(0,0),2)).max(2)
stray=(dd>40)&(src.mean(2)>110); stray[:int(H*0.55)]=False
inner=(inner&~ndi.binary_dilation(stray,iterations=4)).astype(np.float32)
a_in=cv2.GaussianBlur(inner,(0,0),3)[...,None]
out=np.clip(a_in*relit+(1-a_in)*outer,0,255).astype(np.uint8)
cv2.imwrite(D+'final_polaroid_v4.png',out); cv2.imwrite(D+'final_polaroid_v4.jpg',out,[cv2.IMWRITE_JPEG_QUALITY,97])
cv2.imwrite(D+'mask_v4.png',(person*255).astype(np.uint8)); print('done')
