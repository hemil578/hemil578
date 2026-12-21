import sys, numpy as np, cv2
from scipy import ndimage as ndi
D=(sys.argv[1].rstrip('/')+'/') if len(sys.argv)>1 else './'  # folder with src.jpg, out1_white.png, out2_taupe.png
src=cv2.imread(D+'src.jpg').astype(np.float32)
w=cv2.imread(D+'out1_white.png').astype(np.float32)
t=cv2.imread(D+'out2_taupe.png').astype(np.float32)
H,W=src.shape[:2]
# person mask: where the two AI backgrounds disagree strongly it's background
d=np.abs(cv2.GaussianBlur(w,(0,0),2)-cv2.GaussianBlur(t,(0,0),2)).max(2)
person=(d<45)
person=ndi.binary_opening(person,iterations=3)
lab,n=ndi.label(person); sizes=ndi.sum(person,lab,range(1,n+1))
person=lab==(1+int(np.argmax(sizes)))
holes=ndi.binary_fill_holes(person)&~person
hl,hn=ndi.label(holes); hs=ndi.sum(holes,hl,range(1,hn+1))
for i,sz in enumerate(hs):
    if sz<1500: person|=(hl==i+1)
cv2.imwrite(D+'mask.png',(person*255).astype(np.uint8))
# inner = original pixels; feathered
inner=ndi.binary_erosion(person,iterations=7)
dd=np.abs(cv2.GaussianBlur(src,(0,0),2)-cv2.GaussianBlur(t,(0,0),2)).max(2)
lum=src.mean(2)
stray=(dd>40)&(lum>110); stray[:int(H*0.55)]=False
stray=ndi.binary_dilation(stray,iterations=4)
inner=(inner&~stray).astype(np.float32)
a_in=cv2.GaussianBlur(inner,(0,0),3)[...,None]
# clean background fit (robust poly deg 4) on taupe outside dilated person
far=~ndi.binary_dilation(person,iterations=60)
ys,xs=np.mgrid[0:H:8,0:W:8]; sub=far[::8,::8]; tv=cv2.GaussianBlur(t,(0,0),4)[::8,::8]
X=xs[sub]/W*2-1; Y=ys[sub]/H*2-1
def feats(X,Y):
    return np.stack([X**i*Y**j for i in range(5) for j in range(7) if i+j<=7],1)
F=feats(X,Y); keep=np.ones(len(X),bool); C=[]
for c in range(3):
    v=tv[...,c][sub]; k=keep.copy()
    for _ in range(4):
        coef,*_=np.linalg.lstsq(F[k],v[k],rcond=None); r=v-F@coef; s=r[k].std(); k=np.abs(r)<2*s
    C.append(coef)
yy,xx=np.mgrid[0:H,0:W]; Fa=feats((xx/W*2-1).ravel(),(yy/H*2-1).ravel())
bg=np.stack([(Fa@C[c]).reshape(H,W) for c in range(3)],2)
# keep AI pixels near person (hair edge, contact shadow), smooth bg farther out
near=ndi.binary_dilation(person,iterations=25).astype(np.float32)
# extend near region downward under boots for shadow
bootband=np.zeros_like(near); ys_p,xs_p=np.where(person); yb=ys_p.max()
xb0,xb1=xs_p[ys_p>yb-120].min(),xs_p[ys_p>yb-120].max()
bootband[yb-150:min(H,yb+60),max(0,xb0-80):xb1+80]=1
near=np.maximum(near,bootband)
a_near=cv2.GaussianBlur(near,(0,0),15)[...,None]
# add fine grain to smooth bg to match photo noise
rng=np.random.default_rng(1); grain=rng.normal(0,1.6,(H,W,1)).astype(np.float32)
bgc=bg+grain
outer=a_near*t+(1-a_near)*bgc
# soft contact shadow under boots
sh=np.zeros((H,W),np.float32)
cx=(xb0+xb1)//2; cv2.ellipse(sh,(int(cx),int(yb-10)),(int((xb1-xb0)*0.75),38),0,0,360,1.0,-1)
sh=cv2.GaussianBlur(sh,(0,0),22)[...,None]
sh2=np.zeros((H,W),np.float32); cv2.ellipse(sh2,(int(cx),int(yb-6)),(int((xb1-xb0)*0.45),14),0,0,360,1.0,-1); sh2=cv2.GaussianBlur(sh2,(0,0),7)[...,None]
outer=outer*(1-0.38*sh)*(1-0.35*sh2)
# --- relight original person: low-frequency colour/light from AI, high-frequency detail from original
pm=cv2.GaussianBlur(person.astype(np.float32),(0,0),2)
def mblur(img,sig):
    num=cv2.GaussianBlur(img*pm[...,None],(0,0),sig); den=cv2.GaussianBlur(pm,(0,0),sig)[...,None]
    return num/np.maximum(den,1e-3)
SIG=18; EPS=12.0
ratio=(mblur(t,SIG)+EPS)/(mblur(src,SIG)+EPS)
ratio=np.clip(ratio,0.6,1.7)
relit=src*ratio
# light wrap: backdrop colour bleeding onto the person's outer edge
edge=np.clip(cv2.GaussianBlur(person.astype(np.float32),(0,0),10),0,1)
wrap=np.clip((1-edge)*2.2,0,1)[...,None]*pm[...,None]*0.35
bgblur=cv2.GaussianBlur(outer,(0,0),12)
relit=relit*(1-wrap)+bgblur*wrap
# matching grain
relit=relit+rng.normal(0,1.2,(H,W,1)).astype(np.float32)*a_in
out=a_in*relit+(1-a_in)*outer
out=np.clip(out,0,255).astype(np.uint8)
cv2.imwrite(D+'final_polaroid_v2.png',out)
cv2.imwrite(D+'final_polaroid_v2.jpg',out,[cv2.IMWRITE_JPEG_QUALITY,97])
print('done',out.shape)
