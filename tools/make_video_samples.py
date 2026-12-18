"""Original teaching video previews composited from the lesson's existing image pairs.
Requires Pillow, numpy, scipy and FFmpeg with libflite. Not an AI video model."""
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont, ImageFilter
import numpy as np
from scipy.ndimage import gaussian_filter, map_coordinates
from scipy.io import wavfile
import subprocess, tempfile, math, json, sys
from functools import lru_cache
ONLY={int(x) for x in sys.argv[1:]}
ROOT=Path(__file__).resolve().parents[1]
ASSET=ROOT/'assets/visual-practice'
OUT=ROOT/'assets/video-practice'
OUT.mkdir(exist_ok=True)
FPS=24; SR=24000; N=720
FONT='/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc'
BOLD='/usr/share/fonts/opentype/noto/NotoSansCJK-Bold.ttc'
@lru_cache(maxsize=32)
def font(size,bold=False): return ImageFont.truetype(BOLD if bold else FONT,size,index=3)
def pic(n,kind='ideal'): return Image.open(ASSET/f'lesson-{n:02}-{kind}.jpg').convert('RGB')
def resize(im,w=N,h=N): return im.resize((w,h),Image.Resampling.LANCZOS)
def ease(t): return (1-math.cos(math.pi*max(0,min(1,t))))/2
def crop_zoom(im,w,h,zoom=1.0,cx=.5,cy=.5):
    scale=max(w/im.width,h/im.height)*zoom; cw=w/scale; ch=h/scale
    x=max(0,min(im.width-cw,im.width*cx-cw/2)); y=max(0,min(im.height-ch,im.height*cy-ch/2))
    return im.crop((x,y,x+cw,y+ch)).resize((w,h),Image.Resampling.BICUBIC)
def fit_blur(im,w,h,zoom=1):
    bg=crop_zoom(im,w,h,1.08).filter(ImageFilter.GaussianBlur(28))
    bg=Image.blend(bg,Image.new('RGB',(w,h),(17,24,31)),.4)
    scale=min(w/im.width,h/im.height)*zoom
    fg=im.resize((int(im.width*scale),int(im.height*scale)),Image.Resampling.BICUBIC)
    bg.paste(fg,((w-fg.width)//2,(h-fg.height)//2))
    return bg
def label(im,cn='',en='',top=None,tag=None):
    w,h=im.size; layer=Image.new('RGBA',im.size); d=ImageDraw.Draw(layer)
    if top:
        d.rounded_rectangle((18,18,w-18,70),radius=8,fill=(17,40,73,220))
        d.text((34,26),top,font=font(24,True),fill='white')
    if tag:
        f=font(17); ww=d.textlength(tag,font=f)
        d.rounded_rectangle((w-ww-34,18,w-12,50),radius=6,fill=(0,0,0,165))
        d.text((w-ww-22,19),tag,font=f,fill='white')
    if cn or en:
        hh=104 if en else 69
        d.rectangle((0,h-hh,w,h),fill=(12,23,32,216))
        if cn:d.text((w/2,h-hh+12),cn,font=font(27,True),fill='white',anchor='mt')
        if en:
            size=19
            while size>13 and d.textlength(en,font=font(size))>w-30:size-=1
            d.text((w/2,h-36),en,font=font(size),fill=(224,236,245),anchor='mt')
    return Image.alpha_composite(im.convert('RGBA'),layer).convert('RGB')
def write_video(n,duration,frame,audio=None,w=N,h=N):
    if ONLY and n not in ONLY: return
    path=OUT/f'lesson-{n:02}-demo.mp4'
    with tempfile.TemporaryDirectory() as td:
        args=['ffmpeg','-y','-v','error','-f','rawvideo','-pix_fmt','rgb24','-s',f'{w}x{h}','-r',str(FPS),'-i','pipe:0']
        if audio is not None:
            ap=Path(td)/'audio.wav'; wavfile.write(ap,SR,np.int16(np.clip(audio,-1,1)*32767)); args+=['-i',str(ap),'-c:a','aac','-b:a','96k']
        args+=['-t',str(duration),'-c:v','libx264','-preset','fast','-crf','23','-pix_fmt','yuv420p','-movflags','+faststart','-threads','3',str(path)]
        proc=subprocess.Popen(args,stdin=subprocess.PIPE)
        try:
            for k in range(round(duration*FPS)):
                im=frame(k/FPS); proc.stdin.write(np.asarray(im.convert('RGB'),dtype=np.uint8).tobytes())
            proc.stdin.close()
            if proc.wait()!=0: raise RuntimeError(f'ffmpeg failed for {n}')
        except BaseException:
            proc.kill();proc.wait();raise
    print(n, path.stat().st_size,flush=True)
def voice(text):
    # English local voice, original script; Chinese captions are manually written.
    with tempfile.TemporaryDirectory() as td:
        p=Path(td)/'v.wav'; txt=Path(td)/'text.txt';txt.write_text(text)
        subprocess.run(['ffmpeg','-y','-v','error','-f','lavfi','-i',f'flite=textfile={txt}:voice=slt','-af','atempo=0.88','-ar',str(SR),'-ac','1',str(p)],check=True)
        _,a=wavfile.read(p)
    return a.astype(np.float32)/32768
def narration(lines,durations,ambient=None):
    total=int(sum(durations)*SR); out=np.zeros(total,np.float32); speech=np.zeros_like(out)
    start=0
    for text,dur in zip(lines,durations):
        a=voice(text)
        gap=int(.35*SR); lim=int(dur*SR)-gap*2
        if len(a)>lim: # avoid truncation: speed adjustment only if necessary
            from scipy.signal import resample
            a=resample(a,lim)
        pos=int(start*SR)+gap
        speech[pos:pos+len(a)]=a*.72
        start+=dur
    out+=speech
    if ambient is not None:out+=ambient
    return out,speech
def ambience(sec,kind='sea'):
    rng=np.random.default_rng(2026); x=rng.normal(0,1,int(sec*SR))
    x=gaussian_filter(x,5 if kind=='sea' else 1.4)
    x=x/(np.max(np.abs(x))+1e-9)
    t=np.arange(len(x))/SR
    amp=(.052+.025*np.sin(2*np.pi*t/2.7)) if kind=='sea' else .035
    return (x*amp*np.minimum(1,t/.4)*np.minimum(1,(sec-t)/.4)).astype(np.float32)
# 29: static shore and horizon, glow/sun lifted and water subtly displaced.
base=np.asarray(resize(pic(29)),dtype=np.float32)
Y,X=np.indices((N,N),dtype=np.float32)
cx,cy=389,332
r=np.sqrt((X-cx)**2+(Y-cy)**2)
mask=np.clip((18-r)/5,0,1)
# Fill disc with surrounding orange glow interpolated from rows beside it.
fill=(base[:,max(0,cx-28):cx-17,:].mean(axis=1)+base[:,cx+17:cx+28,:].mean(axis=1))/2
clean=base*(1-mask[...,None])+fill[:,None,:]*mask[...,None]
wave=(np.clip((Y-343)/30,0,1)*np.clip((498-Y)/30,0,1))
def sunrise(t):
    u=t/5; arr=clean.copy(); yy=Y+wave*(1.8*np.sin(X/23-t*2.0)+1.2*np.sin(Y/9-t*3.1))
    xx=X+wave*1.4*np.sin(Y/12+t*2.5)
    for c in range(3):arr[:,:,c]=map_coordinates(arr[:,:,c],[yy,xx],order=1,mode='nearest')
    sy=cy+5-18*ease(u); dist=np.sqrt((X-cx)**2+(Y-sy)**2); sun=np.clip((10.8-dist)/1.8,0,1)*(Y<342); glow=np.exp(-dist**2/(2*31**2))*(Y<342)*.10
    arr=arr*(1-glow[...,None])+np.array([255,176,66])*glow[...,None]
    arr=arr*(1-sun[...,None])+np.array([255,249,191])*sun[...,None]
    # fixed geometry, subtle gradual warming only
    arr*=np.array([.96+.04*u,.96+.04*u,1.01-.015*u])
    return Image.fromarray(np.uint8(np.clip(arr,0,255)))
write_video(29,5,sunrise,ambience(5))
# 30: extract clouds from blue sky; only cloud regions shift. Preserve all land/tree pixels.
source30=pic(30,'sample'); source30=source30.crop((5,5,source30.width-5,source30.height-5))
b=np.asarray(resize(source30),dtype=np.float32)
# Shift the sky plate, cross-fading below the lowest clouds but above the foreground.
# The left boundary is higher to protect the tree crown.
cut=276+82*np.clip((X-270)/70,0,1)
sky_mask=np.clip((cut-Y)/12,0,1)
edge_sky=np.zeros((N,3),dtype=np.float32)
for y in range(N):
    clear=b[y,(b[y,:,2]>b[y,:,0]*1.5)&(b[y,:,2]>b[y,:,1]*1.18)]
    edge_sky[y]=np.median(clear,axis=0) if len(clear)>5 else b[y,0]
edge_sky=gaussian_filter(edge_sky,(5,0))
def cloudmove(t):
    shift=38*ease(t/5)
    warped=np.stack([map_coordinates(b[:,:,c],[Y,X-shift],order=1,mode='nearest') for c in range(3)],axis=-1)
    edge=np.clip((shift-X)/4,0,1)[...,None]
    warped=warped*(1-edge)+edge_sky[:,None,:]*edge
    arr=b*(1-sky_mask[...,None])+warped*sky_mask[...,None]
    return Image.fromarray(np.uint8(np.clip(arr,0,255)))
write_video(30,5,cloudmove)
# 31: audio envelope driven two-pose mouth composite, marked as approximation.
closed=np.asarray(resize(pic(31,'sample')),dtype=np.float32)
opened=np.asarray(resize(pic(31)),dtype=np.float32)
mouth=np.exp(-(((X-367)/48)**2+((Y-296)/30)**2)*2.0)
mouth=np.clip((mouth-.06)/.7,0,1)[...,None]
lines31=[
('歡迎收看校園快訊。','Welcome to Campus News.'),
('今天介紹圖書館的學習資源。','Today we explore our library and its learning resources.'),
('自習區適合安靜閱讀與複習。','The study area is a quiet place to read and review your lessons.'),
('遇到問題時，請詢問服務台。','If you need help, please ask the information desk.'),
('感謝收看，我們下次見。','Thank you for watching. See you next time.')]
audio,speech=narration([x[1] for x in lines31],[6]*5)
def anchor(t):
    at=int(t*SR); a=speech[max(0,at-700):at+700]; energy=np.sqrt(np.mean(a*a)) if len(a) else 0
    amount=np.clip(energy*15,0,1)*(.68+.32*math.sin(2*math.pi*t*5)**2)
    ar=closed+(opened-closed)*mouth*amount
    im=Image.fromarray(np.uint8(np.clip(ar,0,255))); cn,en=lines31[min(4,int(t/6))]
    # Keep English caption readable; shorter secondary caption where needed.
    short=['Welcome to Campus News.','Explore our library resources.','A quiet space for study.','Ask the information desk for help.','Thank you for watching.'][min(4,int(t/6))]
    return label(im,cn,en,top='校園快訊｜虛構主播',tag='AI 示範')
write_video(31,30,anchor,audio)
# 32: timed English dubbing and matching bilingual subtitles, campus reference image.
lines32=[('歡迎來到我們的校園。','Welcome to our campus.'),('這裡是圖書館前方的步道。','This is the path in front of the library.'),('一起探索適合學習的空間。','Let’s explore places to learn together.')]
a,_=narration([e for _,e in lines32],[5]*3)
im32=pic(32,'sample')
def dubbing(t):
    i=min(2,int(t/5)); return label(crop_zoom(im32,N,N,1+.022*ease(t/15)),*lines32[i],tag='英文配音')
write_video(32,15,dubbing,a)
# 33: three distinct scenes, actual edit of product photo and matching panels.
im33=pic(33); ww,hh=im33.size
panels33=[pic(33,'sample'),im33.crop((int(ww/3)+3,4,int(ww*2/3)-3,hh-4)),im33.crop((int(ww*2/3)+3,4,ww-4,hh-4))]
lines33=[('簡約外型，青綠日常。','A simple design for every day.'),('帶著它，一起探索戶外。','Take it along on your adventures.'),('從戶外回到書桌。','From the trail to your desk.')]
a,_=narration([e for _,e in lines33],[5]*3)
def product(t):
    i=min(2,int(t/5)); u=(t-i*5)/5
    im=fit_blur(panels33[i],N,N,.88+.09*ease(u))
    return label(im,*lines33[i],tag='虛構商品')
write_video(33,15,product,a)
# 34: six filmed-storyboard views (wide and close), 60 seconds.
im34=pic(34); W,H=im34.size
panels34=[im34.crop((4,4,W-4,346)),im34.crop((4,352,W-4,618)),im34.crop((4,625,W-4,H-4))]
# panel boundaries refined to preserve images.
lines34=[('小安在圖書館發現一本筆記本。','A student notices a notebook on the library floor.'),
('他拾起筆記本，確認不是自己的。','He picks it up and checks that it is not his.'),
('他走向圖書館服務台。','He heads to the library information desk.'),
('他告訴館員失物的發現地點。','He tells the librarian where he found it.'),
('館員接過筆記本，準備協助尋找失主。','The librarian accepts the notebook to help find its owner.'),
('兩人微笑，筆記本有機會回到主人身邊。','They smile, glad the notebook may find its way home.')]
a,_=narration([e for _,e in lines34],[10]*6)
wide34=[fit_blur(p,960,540,.99) for p in panels34]
def film(t):
    i=min(5,int(t/10)); u=(t-i*10)/10; src=panels34[i//2]
    # wide then closer crop, no fabricated body motion.
    if i%2==0: im=wide34[i//2].copy()
    else: im=crop_zoom(src,960,540,1.0+.08*ease(u),cx=[.48,.55,.55][i//2],cy=.5)
    return label(im,lines34[i][0],tag=f'鏡頭 {i+1}/6')
write_video(34,60,film,a,w=960,h=540)
# 35: separate illustrated panels with gentle pan / light rain motion.
im35=pic(35); W,H=im35.size
panels35=[im35.crop((6,6,W//2-3,H//2-3)),im35.crop((W//2+3,6,W-6,H//2-3)),im35.crop((6,H//2+3,W//2-3,H-6)),im35.crop((W//2+3,H//2+3,W-6,H-6))]
lines35=[('下雨了，小狐狸發現一把藍雨傘。','On a rainy day, Fox found a blue umbrella.'),
('小狐狸撐開雨傘，不再淋雨。','Fox opened the umbrella and stayed dry.'),
('牠邀請小兔子一起撐傘。','Fox invited Rabbit to share the umbrella.'),
('兩個好朋友在雨中一起回家。','The two friends walked home together in the rain.')]
a,_=narration([e for _,e in lines35],[6]*4,ambience(24,'rain'))
rng=np.random.default_rng(35); rain=rng.uniform(0,N,(70,2))
def book(t):
    i=min(3,int(t/6)); u=(t-i*6)/6; im=crop_zoom(panels35[i],N,N,1.01+.045*ease(u))
    layer=Image.new('RGBA',(N,N));d=ImageDraw.Draw(layer)
    for x,y in rain:
        yy=(y+t*115)%N; xx=(x-t*22)%N; d.line((xx,yy,xx-3,yy+12),fill=(215,235,250,32),width=1)
    im=Image.alpha_composite(im.convert('RGBA'),layer).convert('RGB')
    return label(im,*lines35[i],tag=f'第 {i+1} 頁')
write_video(35,24,book,a)
