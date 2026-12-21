import numpy as np, cv2
from scipy import ndimage as ndi
D='/tmp/claude-0/s/181048528419/scratchpad/kie/'
img=cv2.imread(D+'out8_white.png').astype(np.float32)
a=cv2.imread(D+'seg_out8.png',0).astype(np.float32)/255
lab=cv2.cvtColor(img.astype(np.uint8),cv2.COLOR_BGR2LAB).astype(np.float32)
L,A,B=lab[...,0]/255,lab[...,1],lab[...,2]
skin=np.clip((L*255-50)/60,0,1)                 # affect skin and lit areas, leave black clothes black
Ln=1-(1-L)**1.22                                  # lift shadows and mids like soft studio fill light
Ln=L+(Ln-L)*(0.45+0.55*skin)
Ln=Ln*(1+0.06*skin)                               # a bit more exposure on skin
Bn=B-7*skin                                       # remove warm/yellow garage cast
An=A-1.0*skin
g=cv2.cvtColor(np.stack([np.clip(Ln*255,0,255),np.clip(An,0,255),np.clip(Bn,0,255)],-1).astype(np.uint8),cv2.COLOR_LAB2BGR).astype(np.float32)
# white light wrap: the bright backdrop glows onto the outer edge of her silhouette
hard=(a>0.5).astype(np.float32)
edge=np.clip(1-cv2.GaussianBlur(hard,(0,0),5),0,1)*hard
wrap=(np.clip(edge*2.0,0,1)*0.28)[...,None]
bgglow=cv2.GaussianBlur(img*(1-a[...,None]),(0,0),10)/np.maximum(cv2.GaussianBlur(1-a,(0,0),10)[...,None],1e-3)
g=g*(1-wrap)+bgglow*wrap
m=cv2.GaussianBlur(a,(0,0),1.0)[...,None]
out=np.clip(m*g+(1-m)*img,0,255).astype(np.uint8)
cv2.imwrite(D+'white_studio_graded.png',out); cv2.imwrite(D+'white_studio_graded.jpg',out,[cv2.IMWRITE_JPEG_QUALITY,97])
lab2=cv2.cvtColor(out,cv2.COLOR_BGR2LAB).astype(float)
for n,(x0,y0,x1,y1) in [('chest',(780,560,880,620)),('cheek',(780,380,820,430)),('wall',(100,300,400,900))]: print(n,lab2[y0:y1,x0:x1].reshape(-1,3).mean(0).round(1))
