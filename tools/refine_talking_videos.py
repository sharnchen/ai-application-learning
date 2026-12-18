"""Phoneme-timed, smoothly interpolated portrait animations for lessons 31 and 32.
Linux requirements: Python, numpy, scipy, Pillow, FFmpeg, libflite + cmu_us_slt.
This is a 2-D teaching approximation, not a generative talking-head model.
"""
from pathlib import Path
import ctypes as C
from functools import lru_cache
import math, subprocess, tempfile, sys
from PIL import Image, ImageDraw, ImageFont
import numpy as np
from scipy.io import wavfile
from scipy.ndimage import gaussian_filter1d, map_coordinates

ROOT=Path(__file__).resolve().parents[1]
ASSET=ROOT/'assets/visual-practice'; OUT=ROOT/'assets/video-practice'
N=720; FPS=30; SR=24000
SELECT={int(x) for x in sys.argv[1:]} or {31,32}
P=C.c_void_p; S=C.c_char_p
lib=C.CDLL('libflite.so.1'); vlib=C.CDLL('libflite_cmu_us_slt.so.1')
def fn(lib,n,r,a):
    f=getattr(lib,n);f.restype=r;f.argtypes=a;return f
fn(lib,'flite_init',C.c_int,[])()
voice=fn(vlib,'register_cmu_us_slt',P,[S])(None)
synth=fn(lib,'flite_synth_text',P,[S,P])
relation=fn(lib,'utt_relation',P,[P,S]); head=fn(lib,'relation_head',P,[P])
nxt=fn(lib,'item_next',P,[P]); string=fn(lib,'item_feat_string',S,[P,S]); feat=fn(lib,'item_feat_float',C.c_float,[P,S])
wave=fn(lib,'utt_wave',P,[P]); save=fn(lib,'cst_wave_save_riff',C.c_int,[P,S])
delete=fn(lib,'delete_utterance',None,[P])

LINES={
31:[
('歡迎收看校園快訊，今天一起認識圖書館。','Welcome to Campus News. Today, let us explore our school library.'),
('二樓有安靜的自習區，可供閱讀和複習。','On the second floor, students can read and review lessons in a quiet study area.'),
('也可以查找書籍，善用各種學習資源。','You can find books and use the resources available to support your learning.'),
('借閱或查找資料遇到問題，請詢問服務台。','If you need help borrowing books or finding information, please ask the information desk.'),
('感謝收看，祝學習愉快，我們下次見。','Thank you for watching. Enjoy your time at the library. See you next time.')],
32:[
('歡迎來到我們的校園，讓我帶你參觀。','Welcome to our campus. Let me show you around.'),
('這裡是學校圖書館前方的步道。','This is the path in front of our school library.'),
('一起探索讓同學們安心學習的空間。','Let us explore the quiet spaces where students can learn together.')]
}

# The mouth targets (opening, width) follow actual Flite phone categories.
def viseme(p):
    if p in ('pau','sil','m','b','p'): return (.03,.92)
    if p in ('uw','uh','w','ow','oy'): return (.56,.74)
    if p in ('aa','ae','ah','ao','aw','ay'): return (.93,1.04)
    if p in ('eh','er','ey'): return (.71,1.02)
    if p in ('ih','iy','y'): return (.39,1.09)
    if p in ('f','v'): return (.16,.96)
    if p in ('s','z','sh','zh','ch','jh'): return (.28,.86 if p in ('sh','zh','ch','jh') else 1.04)
    if p in ('l','r','n','ng','t','d','th','dh','k','g'):return (.37,.97)
    return (.45,.98)

def make_audio(n,duration,td):
    raw=[]
    for i,(cn,en) in enumerate(LINES[n]):
        text=en.encode('ascii')
        u=synth(text,voice)
        it=head(relation(u,b'Segment')); last=0; phones=[]
        while it:
            end=float(feat(it,b'end')); phones.append((last,end,string(it,b'name').decode())); last=end;it=nxt(it)
        path=Path(td)/f'{i}.wav';save(wave(u),str(path).encode());delete(u)
        rate,samples=wavfile.read(path)
        first=next((a for a,b,p in phones if p!='pau'),0)
        end=next((b for a,b,p in phones[::-1] if p!='pau'),len(samples)/rate)
        lo=max(0,first-.055);hi=min(len(samples)/rate,end+.085)
        # trim only excessive leading and trailing padding; preserve internal pauses
        raw.append((path,lo,hi,phones))
    gap=.30 if n==31 else .28
    start_pad=.20; end_pad=.32
    speech_seconds=sum(hi-lo for _,lo,hi,_ in raw)
    available=duration-start_pad-end_pad-gap*(len(raw)-1)
    rate=speech_seconds/available
    print('lesson',n,'raw speech',round(speech_seconds,2),'tempo',round(rate,3),flush=True)
    # tempo adjustment preserves pitch, and the phone timing is scaled identically.
    audio=np.zeros(round(duration*SR),dtype=np.float32)
    knots=[(0,.03,.92)]; cues=[]; cursor=start_pad
    for i,(path,lo,hi,phones) in enumerate(raw):
        out=Path(td)/f'fit{i}.wav'
        subprocess.run(['ffmpeg','-y','-v','error','-i',str(path),'-af',f'atrim=start={lo}:end={hi},asetpts=PTS-STARTPTS,atempo={rate},aresample={SR}','-ar',str(SR),'-ac','1',str(out)],check=True)
        _,a=wavfile.read(out); a=a.astype(np.float32)/32768
        desired=(hi-lo)/rate
        # accommodate slight library rounding while preserving the planned timeline
        nfit=min(len(a),max(0,round(desired*SR)),len(audio)-round(cursor*SR));pos=round(cursor*SR)
        a=a[:nfit];fade=min(96,len(a)//2)
        if fade:a[:fade]*=np.linspace(0,1,fade);a[-fade:]*=np.linspace(1,0,fade)
        audio[pos:pos+len(a)]=a*.78
        knots.append((cursor,.03,.92))
        for start,end,p in phones:
            start=max(start,lo);end=min(end,hi)
            if end<=start:continue
            t=cursor+((start+end)/2-lo)/rate
            knots.append((t,*viseme(p)))
        end=cursor+desired
        knots.append((end,.03,.92));cues.append((cursor,end,LINES[n][i]))
        cursor=end+gap
    knots.append((duration,.03,.92));knots.sort()
    arr=np.asarray(knots); t=np.arange(round(duration*FPS))/FPS
    opening=gaussian_filter1d(np.interp(t,arr[:,0],arr[:,1]),.83,mode='nearest')
    width=gaussian_filter1d(np.interp(t,arr[:,0],arr[:,2]),.83,mode='nearest')
    # Mouth opens at vowels and gently closes for bilabials and natural pauses.
    return audio,opening,width,cues

def image(n,kind='sample'):
    return Image.open(ASSET/f'lesson-{n}-{kind}.jpg').convert('RGB').resize((N,N),Image.Resampling.LANCZOS)
def grid(b):
    x0,y0,x1,y1=b;y,x=np.indices((y1-y0,x1-x0),dtype=np.float32)
    return x+x0,y+y0
def inverse_delta(z,inner,outer,scale):
    a=np.abs(z); d=inner*scale
    transformed=np.where(a<d,a/max(scale,.06),np.where(a<outer,inner+(a-d)*(outer-inner)/max(outer-d,.1),a))
    return np.sign(z)*(transformed-a)
def deform(src,b,cx,cy,sx,sy,innerx,innery,outerx,outery,shift_y=0):
    X,Y=grid(b)
    # Compact smooth feather prevents distortion outside the feature.
    wx=np.clip(1-(abs(X-cx)/outerx)**4,0,1)
    wy=np.clip(1-(abs(Y-cy)/outery)**4,0,1)
    xx=X+inverse_delta(X-cx,innerx,outerx,sx)*wy
    yy=Y+inverse_delta(Y-cy,innery,outery,sy)*wx-shift_y*wx*wy
    return np.stack([map_coordinates(src[:,:,c],[yy,xx],order=1,mode='nearest') for c in range(3)],axis=-1)

def feather(b,cx,cy,rx,ry):
    X,Y=grid(b); radius=((X-cx)/rx)**2+((Y-cy)/ry)**2
    return np.clip((1-radius)/.38,0,1)[...,None]

def blink_at(t,times):
    return max([math.exp(-.5*((t-k)/.067)**2) for k in times]+[0])

@lru_cache(maxsize=32)
def font(s,bold=False):
    path='/usr/share/fonts/opentype/noto/NotoSansCJK-'+('Bold' if bold else 'Regular')+'.ttc'
    return ImageFont.truetype(path,s,index=3)

def caption_layer(cn,en,n):
    lay=Image.new('RGBA',(N,N));d=ImageDraw.Draw(lay)
    title='校園快訊｜虛構主播' if n==31 else '校園導覽｜英文配音'
    d.rounded_rectangle((20,20,700,67),8,fill=(16,38,68,219))
    d.text((34,28),title,font=font(23,True),fill='white')
    d.text((683,33),'教學示範',font=font(17),anchor='ra',fill=(216,232,242))
    # wrap English at word boundaries rather than squeezing very small type.
    words=en.split(); lines=[];cur=''
    for word in words:
        candidate=(cur+' '+word).strip()
        if cur and d.textlength(candidate,font=font(20))>670:lines.append(cur);cur=word
        else:cur=candidate
    if cur:lines.append(cur)
    hh=87+24*(len(lines)-1)
    d.rectangle((0,N-hh,N,N),fill=(11,25,38,222))
    sz=26
    while d.textlength(cn,font=font(sz,True))>685:sz-=1
    d.text((N/2,N-hh+11),cn,font=font(sz,True),fill='white',anchor='mt')
    for j,line in enumerate(lines):
        d.text((N/2,N-hh+43+24*j),line,font=font(20),fill=(230,239,246),anchor='mt')
    return lay

def timestamp(t):
    ms=round(t*1000);return f'{ms//3600000:02}:{ms//60000%60:02}:{ms//1000%60:02}.{ms%1000:03}'
def render(n):
    duration=30 if n==31 else 15
    src=np.asarray(image(n),dtype=np.float32)
    # Frame 31 ideal image contains a different mouth pose; use just the local face region.
    alt=np.asarray(image(31,'ideal'),dtype=np.float32) if n==31 else src
    if n==31:
        mouth=(301,258,435,338);cx,cy=367,296; rx,ry=58,36
        eyes=[(317,195),(416,195)]; blink_times=[3.2,7.8,12.1,16.9,22.1,27.3]
        head_center=(360,190); head_radius=(169,180)
    else:
        mouth=(306,185,424,260);cx,cy=365,220;rx,ry=56,33
        eyes=[(325,177),(392,173)];blink_times=[3.4,7.9,11.6]
        head_center=(360,175);head_radius=(137,153)
    x0,y0,x1,y1=mouth
    msk=feather(mouth,cx,cy,rx,ry)
    # head patch subtle rigid motion; feathering avoids warping the background.
    hx,hy=head_center;hrx,hry=head_radius
    hb=(max(0,hx-hrx-12),max(0,hy-hry-12),min(N,hx+hrx+12),min(N,hy+hry+12))
    hmask=Image.fromarray(np.uint8(feather(hb,hx,hy,hrx,hry)[:,:,0]*255))
    layers=[caption_layer(cn,en,n) for cn,en in LINES[n]]
    with tempfile.TemporaryDirectory() as td:
        audio,opening,width,cues=make_audio(n,duration,td)
        audio_path=Path(td)/'audio.wav';wavfile.write(audio_path,SR,np.int16(np.clip(audio,-1,1)*32767))
        dst=OUT/f'lesson-{n}-demo.mp4'
        args=['ffmpeg','-y','-v','error','-f','rawvideo','-pix_fmt','rgb24','-s',f'{N}x{N}','-r',str(FPS),'-i','pipe:0','-i',str(audio_path),'-t',str(duration),'-c:v','libx264','-preset','fast','-crf','21','-pix_fmt','yuv420p','-r',str(FPS),'-c:a','aac','-b:a','112k','-movflags','+faststart','-threads','3',str(dst)]
        proc=subprocess.Popen(args,stdin=subprocess.PIPE)
        try:
            for k in range(duration*FPS):
                t=k/FPS;a=float(opening[k]);w=float(width[k]); frame=src.copy()
                if n==31:
                    # Closed actual mouth and open actual mouth are geometry-aligned
                    # before blending, reducing doubled lips and teeth.
                    closed=deform(src,mouth,cx,cy-4,w,1+.28*a,29,11,54,33,shift_y=a*2.5)
                    op=deform(alt,mouth,cx,cy,w,.29+.77*a,29,14,54,34,shift_y=-3*(1-a))
                    mix=np.clip((a-.09)/.66,0,1);mix=mix*mix*(3-2*mix)
                    patch=closed*(1-mix)+op*mix
                else:
                    patch=deform(src,mouth,cx,cy,w,.24+.86*a,28,13,52,32,shift_y=-1.2*(1-a))
                frame[y0:y1,x0:x1]=frame[y0:y1,x0:x1]*(1-msk)+patch*msk
                b=blink_at(t,blink_times)
                if b>.01:
                    for ex,ey in eyes:
                        box=(ex-26,ey-17,ex+26,ey+17);bx,by,bx1,by1=box
                        ep=deform(src,box,ex,ey,1,1-.86*b,18,5,25,16)
                        em=feather(box,ex,ey,25,16)
                        frame[by:by1,bx:bx1]=frame[by:by1,bx:bx1]*(1-em)+ep*em
                im=Image.fromarray(np.uint8(np.clip(frame,0,255)))
                # Small aperiodic-looking nod and lateral movement, smooth across every frame.
                dx=1.65*math.sin(t*1.19)+.7*math.sin(t*.47)
                dy=1.55*math.sin(t*1.54+.4)+.65*math.sin(t*.6)
                patch=im.crop(hb).transform((hb[2]-hb[0],hb[3]-hb[1]),Image.Transform.AFFINE,(1,0,-dx,0,1,-dy),Image.Resampling.BICUBIC)
                im.paste(patch,(hb[0],hb[1]),hmask)
                # A restrained sub-pixel camera drift for the outdoor clip and breathing
                # in both clips; subtitles stay in a stable screen position.
                zoom=1.018+(.018 if n==32 else .007)*(.5-.5*math.cos(t*.35))
                c=N/2; tx=c-c/zoom+1.3*math.sin(t*.52)
                ty=c-c/zoom+.65*math.sin(t*.92)
                im=im.transform((N,N),Image.Transform.AFFINE,(1/zoom,0,tx,0,1/zoom,ty),Image.Resampling.BICUBIC)
                ix=0
                for j,(start,end,_) in enumerate(cues):
                    if t>=start-.10:ix=j
                im=Image.alpha_composite(im.convert('RGBA'),layers[ix]).convert('RGB')
                proc.stdin.write(im.tobytes())
            proc.stdin.close()
            if proc.wait()!=0:raise RuntimeError('ffmpeg failed')
        except BaseException:
            proc.kill();proc.wait();raise
        # Captions use the exact calibrated start and next-clause boundary.
        parts=['WEBVTT','']
        for i,(start,end,(cn,en)) in enumerate(cues):
            finish=cues[i+1][0]-.08 if i+1<len(cues) else min(duration,end+.25)
            parts.extend([f'{timestamp(start)} --> {timestamp(finish)}',en,''])
        (OUT/f'lesson-{n}-en.vtt').write_text('\n'.join(parts).rstrip()+'\n')
        print(dst.name,dst.stat().st_size,'cues',[(round(a,2),round(b,2)) for a,b,_ in cues],flush=True)
for n in sorted(SELECT):render(n)
