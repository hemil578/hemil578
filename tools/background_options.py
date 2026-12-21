import numpy as np, cv2
from PIL import Image, ImageDraw, ImageFont
opts=[("1. Pure white studio","#F4F4F2","#E6E5E2"),("2. Off-white / cream","#EFE9DF","#DDD5C8"),
("3. Light grey seamless","#D9D9D7","#C4C4C2"),("4. Mid grey studio","#9C9C9A","#858583"),
("5. Warm beige","#D8C7B0","#C3B199"),("6. Mauve-taupe (your reference)","#B89D99","#87706B"),
("7. Blush pink","#E8CFC9","#D4B8B1"),("8. Concrete wall","#B5B2AC","#8E8B86"),
("9. Soft sky blue","#C9D6DF","#B2C0CA"),("10. Charcoal / dark","#3E3E3F","#2C2C2D")]
W,H=360,480; FL=int(H*0.80)
def hx(h): h=h.lstrip('#'); return np.array([int(h[i:i+2],16) for i in (0,2,4)],np.float32)
tiles=[]
rng=np.random.default_rng(3)
for i,(name,wall,floor) in enumerate(opts):
    yy,xx=np.mgrid[0:H,0:W].astype(np.float32)
    w=hx(wall); f=hx(floor)
    t=np.clip((yy-(FL-40))/80,0,1)[...,None]          # soft sweep into the floor
    img=w*(1-t)+f*t
    light=1+0.05*np.exp(-(((xx-W*0.5)/(W*0.45))**2+((yy-H*0.35)/(H*0.5))**2))-0.06*((xx/W-0.5)**2+(yy/H-0.4)**2)
    img=img*light[...,None]
    if 'Concrete' in name:
        n=cv2.GaussianBlur(rng.normal(0,1,(H,W)).astype(np.float32),(0,0),2.5)*18+cv2.GaussianBlur(rng.normal(0,1,(H,W)).astype(np.float32),(0,0),14)*30
        img=img+n[...,None]*(yy<FL)[...,None]
    # simple silhouette stand-in for scale
    sil=np.zeros((H,W),np.uint8); cx=W//2
    cv2.ellipse(sil,(cx,110),(26,32),0,0,360,255,-1); cv2.rectangle(sil,(cx-40,145),(cx+40,260),255,-1)
    cv2.rectangle(sil,(cx-34,255),(cx-4,FL+40),255,-1); cv2.rectangle(sil,(cx+4,255),(cx+34,FL+40),255,-1)
    sil=cv2.GaussianBlur(sil,(0,0),1.2).astype(np.float32)[...,None]/255
    sh=np.zeros((H,W),np.float32); cv2.ellipse(sh,(cx,FL+40),(60,10),0,0,360,1,-1); sh=cv2.GaussianBlur(sh,(0,0),8)
    img=img*(1-0.25*sh[...,None])
    img=img*(1-sil)+np.array([40,40,44],np.float32)*sil
    img+=rng.normal(0,1.2,(H,W,1))
    tile=Image.fromarray(np.clip(img,0,255).astype(np.uint8))
    lab=Image.new('RGB',(W,60),(255,255,255)); d=ImageDraw.Draw(lab)
    try: fnt=ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf',19); fs=ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf',15)
    except: fnt=fs=ImageFont.load_default()
    d.text((10,8),name,fill=(20,20,20),font=fnt); d.text((10,34),'wall '+wall+'  floor '+floor,fill=(90,90,90),font=fs)
    c=Image.new('RGB',(W,H+60),(255,255,255)); c.paste(tile,(0,0)); c.paste(lab,(0,H)); tiles.append(c)
cols=5; g=12
sheet=Image.new('RGB',(cols*W+(cols+1)*g,2*(H+60)+3*g),(255,255,255))
for i,tl in enumerate(tiles): sheet.paste(tl,(g+(i%cols)*(W+g),g+(i//cols)*(H+60+g)))
sheet.save('/home/user/hemil578/polaroids/background_options.jpg',quality=95); print(sheet.size)
