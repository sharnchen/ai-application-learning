"""Original mechanically reconfiguring robot/car demo. CPU-rendered 3D geometry.
No franchise characters, marks, models or footage. Requires numpy/scipy/Pillow/FFmpeg.
"""
from pathlib import Path
from PIL import Image,ImageDraw,ImageFont
from scipy.spatial.transform import Rotation,Slerp
import numpy as np, math, subprocess, sys
ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/'assets/transform-practice';OUT.mkdir(exist_ok=True)
W,H=960,540; FPS=24; D=20
TEAL=(38,151,156); LIGHT=(91,210,203); GOLD=(238,158,53); DARK=(30,51,68); GRAY=(96,120,134); GLASS=(59,103,132); TIRE=(23,31,39); METAL=(157,189,194)
def smooth(t):t=np.clip(t,0,1);return t*t*(3-2*t)
def rot(x=0,y=0,z=0):return Rotation.from_euler('xyz',[x,y,z],degrees=True)
# Same physical components in both poses. Geometry dimensions are invariant.
parts=[]
def add(name,size,robot,car,color,r0=(0,0,0),r1=(0,0,0),shape='box'):
    parts.append((name,np.array(size),np.array(robot),np.array(car),color,Slerp([0,1],Rotation.from_euler('xyz',[r0,r1],degrees=True)),shape))
add('structural-spine',(1.22,2.6,.24),(0,-.21,1.77),(0,0,.58),DARK,(90,0,0))
add('hood',(1.54,1.11,.34),(0,.36,2.30),(0,1.06,.86),TEAL,(90,0,0))
add('front bumper',(1.72,.28,.34),(0,.39,1.60),(0,1.73,.57),DARK)
add('front light bar',(1.42,.08,.13),(0,.57,2.53),(0,1.89,.80),LIGHT)
add('windscreen',(1.40,.67,.13),(0,.56,2.02),(0,.35,1.13),GLASS,(90,0,0),(-37,0,0))
add('roof',(1.38,1.08,.19),(0,-.39,2.43),(0,-.39,1.40),TEAL,(90,0,0))
add('backlight',(1.37,.48,.14),(0,-.45,1.75),(0,-1.01,1.16),GLASS,(90,0,0),(37,0,0))
add('rear deck',(1.52,.69,.26),(0,-.35,1.10),(0,-1.40,.86),TEAL,(90,0,0))
add('head',(0.49,.46,.47),(0,.03,3.03),(0,-.36,1.10),DARK)
add('head face',(0.39,.08,.24),(0,.29,3.04),(0,-.11,1.11),GOLD)
add('visor band',(.39,.085,.07),(0,.34,3.12),(0,-.06,1.18),LIGHT)
for s in (-1,1):
    add('shoulder',(.48,.63,.43),(s*1.01,0,2.44),(s*.92,1.22,.92),TEAL)
    add('upper arm',(.31,.76,.35),(s*1.12,.02,1.95),(s*.86,.51,.84),GRAY,(90,0,0))
    add('forearm',(.37,.86,.30),(s*1.16,.08,1.33),(s*.77,-.32,1.08),TEAL,(90,0,0))
    add('hand / sill',(.28,.49,.25),(s*1.17,.11,.94),(s*.83,-.96,.60),DARK,(90,0,0))
    add('thigh',(.43,.75,.43),(s*.38,0,1.25),(s*.54,-.88,.70),DARK,(90,0,0))
    add('shin',(.48,.91,.40),(s*.39,.04,.61),(s*.80,-1.34,.83),TEAL,(90,0,0))
    add('foot',(.51,.69,.24),(s*.40,.23,.16),(s*.46,-1.77,.58),GRAY)
    add('shin accent',(.17,.10,.58),(s*.39,.29,.59),(s*.85,-1.55,1.00),GOLD,(0,0,0),(90,0,0))
    for y,rz in [(1.15,2.38),(-1.18,.48)]:
        add('wheel',(.435,.435,.25),(s*(1.12 if y>0 else .59),-.18,rz),(s*.98,y,.49),TIRE,shape='wheel')
# box mesh face normals follow winding
CORNERS=np.array([[-1,-1,-1],[1,-1,-1],[1,1,-1],[-1,1,-1],[-1,-1,1],[1,-1,1],[1,1,1],[-1,1,1]],float)
FACES=[(0,3,2,1),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)]
LIGHTDIR=np.array([-.45,.30,.85]);LIGHTDIR/=np.linalg.norm(LIGHTDIR)
def colorize(col,normal):
    lux=.60+.39*max(0,float(np.dot(normal,LIGHTDIR)))
    return tuple(int(np.clip(c*lux+7,0,255)) for c in col)
def camera(eye,target):
    e=np.asarray(eye); f=np.asarray(target)-e;f=f/np.linalg.norm(f);r=np.cross(f,[0,0,1.]);r=r/np.linalg.norm(r);up=np.cross(r,f)
    return e,np.stack([r,up,f])
def project(v,cam):
    e,M=cam;q=(v-e)@M.T; z=q[:,2]; xy=np.stack([W/2+760*q[:,0]/np.maximum(z,.1),H*.51-760*q[:,1]/np.maximum(z,.1)],axis=-1)
    return xy,z
def mesh_faces(v,faces,col,cam,drawlist,outline=True):
    xy,depth=project(v,cam)
    for f in faces:
        ix=np.asarray(f); zz=depth[ix]
        if min(zz)<.3:continue
        vv=v[ix]; norm=np.cross(vv[1]-vv[0],vv[2]-vv[0]);mag=np.linalg.norm(norm)
        if mag<1e-8:continue
        norm/=mag
        if np.dot(norm,cam[0]-vv.mean(axis=0))<=0:continue
        pts=[tuple(p) for p in xy[ix]]
        if max(x for x,y in pts)<-10 or min(x for x,y in pts)>W+10 or max(y for x,y in pts)<-10 or min(y for x,y in pts)>H+10:continue
        drawlist.append((float(zz.mean()),pts,colorize(col,norm),outline))
def box(pos,dim,R,col,cam,dl,outline=True):
    v=R.apply(CORNERS*np.array(dim)/2)+pos;mesh_faces(v,FACES,col,cam,dl,outline)
def wheel(pos,r,thick,theta,cam,dl):
    n=16; angles=np.arange(n)*2*math.pi/n+theta
    v=np.array([[x,math.cos(a)*r,math.sin(a)*r] for x in (-thick/2,thick/2) for a in angles])+pos
    for i in range(n):
        j=(i+1)%n;mesh_faces(v,[(i,j,j+n,i+n)],TIRE,cam,dl)
    # outward-facing discs, hub and radial spokes; cylinders aligned along X.
    mesh_faces(v,[tuple(range(n-1,-1,-1)),tuple(range(n,2*n))],TIRE,cam,dl)
    for side in (-1,1):
        x=pos[0]+side*(thick/2+.007)
        vv=np.array([[x,pos[1]+math.cos(a)*r*.66,pos[2]+math.sin(a)*r*.66] for a in angles])
        mesh_faces(vv,[tuple(range(n)) if side>0 else tuple(range(n-1,-1,-1))],METAL,cam,dl)
        for a in angles[::4]:
            o=np.array([x+side*.009,pos[1]+math.cos(a)*r*.38,pos[2]+math.sin(a)*r*.38])
            box(o,[.03,.09,r*.53],rot(math.degrees(a)-90,0,0),DARK,cam,dl)
# Road and architecture (fictional) are static original procedural geometry.
sky=Image.new('RGB',(W,H))
a=np.empty((H,W,3),dtype=np.uint8)
for y in range(H):
    u=y/H;a[y]=np.array([33,55,88])*(1-u)+np.array([166,196,205])*u
sky=Image.fromarray(a)
font=ImageFont.truetype('/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc',24,index=3)
small=ImageFont.truetype('/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc',19,index=3)
rng=np.random.default_rng(51)
buildings=[]
for side in (-1,):
 for y in range(-14,58,7):
    x=side*(6.3+float(rng.uniform(0,2))); z=float(rng.uniform(2.5,5.6))
    buildings.append((np.array([x,y,z/2]),[3.8,4.1,z],tuple(int(k) for k in rng.integers([65,83,101],[108,140,154]))))
def world(t):
    # 0–2 robot, 2–6 transform, 6–13 drive, 13–14 stop, 14–18 transform back.
    if t<2:u=0
    elif t<6:u=float(smooth((t-2)/4))
    elif t<14:u=1
    elif t<18:u=1-float(smooth((t-14)/4))
    else:u=0
    travel=34*float(smooth((t-6)/7.5))
    return u,travel
def frame(t,clean=False,view=None):
    u,travel=world(t)
    yaw=0.75+.91*float(smooth((t-6)/2.8))-1.22*float(smooth((t-12.4)/2.2))
    # during departure, the camera lags behind, then catches up at the destination
    lag=2.3*math.sin(math.pi*float(np.clip((t-6)/7.5,0,1)))
    target=np.array([0,travel-lag,1.25-0.53*u]);distance=8.0+2.1*math.sin(math.pi*float(np.clip((t-6)/7.5,0,1)))
    if view=='robot':u=0;travel=0;target=np.array([0,0,1.5]);yaw=.75;distance=6.2
    if view=='car':u=1;travel=0;target=np.array([0,0,.85]);yaw=.75;distance=6.2
    eye=target+np.array([math.sin(yaw)*distance,math.cos(yaw)*distance,3.2-1.15*u])
    cam=camera(eye,target); dl=[]; im=sky.copy();d=ImageDraw.Draw(im)
    # broad ground quadrilateral, clipping by horizon row; road rendered as segments.
    d.rectangle((0,int(H*.49),W,H),fill=(65,80,94))
    for y in range(-24,68,4):
        pos=np.array([0,y,0.0]); box(pos,[6.0,4,.04],rot(),(51,63,75),cam,dl,False)
        for side in (-1,1):
            box(np.array([side*3.9,y,.025]),[1.7,4,.09],rot(),(109,131,143),cam,dl,False)
            box(np.array([side*2.9,y,.035]),[.08,4,.02],rot(),(209,225,224),cam,dl,False)
        box(np.array([0,y+.2,.039]),[.09,1.5,.02],rot(),(235,182,77),cam,dl,False)
    for pos,dim,col in buildings:
        box(pos,dim,rot(),col,cam,dl)
        for zz in np.arange(.8,dim[2]-.25,.85):
            for yy in (-1.15,0,1.15):
                inset=np.sign(pos[0])*(-dim[0]/2-.012)
                box(np.array([pos[0]+inset,pos[1]+yy,zz]),[.035,.62,.39],rot(),(57,91,119),cam,dl,False)
    # destination station gate, clearly visible at end
    for side in (-1,1):
        box(np.array([side*2.4,34,2.02]),[.38,.69,4.04],rot(),GRAY,cam,dl)
        box(np.array([side*2.4,34.38,2.05]),[.17,.05,2.75],rot(),LIGHT,cam,dl)
    box(np.array([0,34,4.12]),[5.2,.70,.48],rot(),DARK,cam,dl)
    box(np.array([0,34.39,4.12]),[2.8,.05,.15],rot(),GOLD,cam,dl)
    # Stage shadow placed as ground plane beneath the moving asset.
    box(np.array([0,travel,.052]),[2.55,3.7 if u>.65 else 1.5,.009],rot(),(34,44,54),cam,dl,False)
    for k,(name,dim,robot,car,col,r,shape) in enumerate(parts):
        # slightly stagger component travel, without swapping or teleporting parts
        if 0<u<1:
            delay=(k%5-2)*.15; uu=float(np.clip(u+delay*math.sin(math.pi*u),0,1))
        else:uu=u
        pos=robot*(1-uu)+car*uu
        # A small outward folding arc lets shoulders and panels clear the central body.
        if abs(robot[0])>.48:pos[0]+=math.copysign(.20*math.sin(math.pi*uu),robot[0])
        pos[1]+=travel;pos[2]+=.05*math.sin(math.pi*uu)
        if shape=='wheel':wheel(pos,dim[0],dim[2],travel*2.3,cam,dl)
        else:box(pos,dim,r([uu])[0],col,cam,dl)
    for _,pts,col,outline in sorted(dl,key=lambda x:x[0],reverse=True):
        d.polygon(pts,fill=col)
        if outline:d.line(pts+[pts[0]],fill=tuple(max(0,int(c*.73)) for c in col),width=1)
    if not clean:
        stage='機器人待命' if t<2 else '零件折疊：機器人 → 車輛' if t<6 else '車輛疾駛前往目的地' if t<13.5 else '抵達轉換站' if t<14 else '展開零件：車輛 → 機器人' if t<18 else '機器人抵達目的地'
        layer=Image.new('RGBA',(W,H));dd=ImageDraw.Draw(layer);dd.rounded_rectangle((20,18,332,63),8,fill=(13,31,49,225));dd.text((33,25),'ORION-51 | 原創機械角色',font=small,fill='white')
        dd.rectangle((0,H-53,W,H),fill=(13,31,49,220));dd.text((W/2,H-40),stage,font=font,fill='white',anchor='mt')
        dd.rectangle((0,H-3,int(W*t/D),H),fill=LIGHT)
        im=Image.alpha_composite(im.convert('RGBA'),layer).convert('RGB')
    return im
def run():
    frame(0,True,'robot').save(OUT/'robot-reference.jpg',quality=92)
    frame(7,True,'car').save(OUT/'vehicle-reference.jpg',quality=92)
    # Extract four distinct phases as a planning sheet.
    times=[0.8,4,9.5,18.7]; sheet=Image.new('RGB',(W, H));draw=ImageDraw.Draw(sheet)
    for i,t in enumerate(times):
        im=frame(t,True).resize((W//2,H//2),Image.Resampling.LANCZOS);sheet.paste(im,((i%2)*W//2,(i//2)*H//2))
        x=(i%2)*W//2;y=(i//2)*H//2;draw.rectangle((x,y,x+170,y+29),fill=(14,31,49));draw.text((x+8,y+2),['01 機器人','02 變形過程','03 行駛','04 抵達'][i],font=small,fill='white')
    sheet.save(OUT/'storyboard.jpg',quality=91)
    args=['ffmpeg','-y','-v','error','-f','rawvideo','-pix_fmt','rgb24','-s',f'{W}x{H}','-r',str(FPS),'-i','pipe:0','-c:v','libx264','-preset','fast','-crf','23','-pix_fmt','yuv420p','-movflags','+faststart','-threads','3',str(OUT/'lesson-51-demo.mp4')]
    proc=subprocess.Popen(args,stdin=subprocess.PIPE)
    try:
        for k in range(D*FPS):
            proc.stdin.write(frame(k/FPS).tobytes())
            if k%120==0:print(k,flush=True)
        proc.stdin.close()
        if proc.wait()!=0: raise RuntimeError('ffmpeg failed')
    except BaseException:proc.kill();proc.wait();raise
if __name__=='__main__':run()
