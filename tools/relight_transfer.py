import sys, numpy as np, cv2
# Transfer lighting from an AI relight onto the original: keeps the original fine detail, takes only broad light/colour.
# Used for edits/sunlight_field: alpha_lum 0.55, alpha_col 0.65, exposure 1.22
# usage: relight.py src ai out alpha_lum alpha_col exposure
src_p,ai_p,out_p=sys.argv[1:4]; aL,aC,exp=map(float,sys.argv[4:7])
s=cv2.imread(src_p).astype(np.float32)/255; a=cv2.imread(ai_p).astype(np.float32)/255
SIG=8; E=0.03
bs=cv2.GaussianBlur(s,(0,0),SIG); ba=cv2.GaussianBlur(a,(0,0),SIG)
r=np.log((ba+E)/(bs+E))                      # per-channel log light ratio
lum=r.mean(2,keepdims=True); col=r-lum       # split into brightness and colour
g=np.exp(aL*lum+aC*col+np.log(exp))
o=s*g
# gentle highlight roll-off so sunlit areas don't clip
o=1-np.exp(-o*1.0/0.95)*1.0 if False else np.where(o>0.8,0.8+(1-np.exp(-(o-0.8)*5))*0.2,o)
cv2.imwrite(out_p,np.clip(o*255+0.5,0,255).astype(np.uint8))
