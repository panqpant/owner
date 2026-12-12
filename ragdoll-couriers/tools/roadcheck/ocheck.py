"""Checks the real output of world_roads.build (every top face it emits), not a reconstruction:
holes and steps along every road, flickering coplanar faces, pavement on roads, notches in pavements."""
import sys, os, math, time
sys.argv=['x']; sys.path.insert(0,'.')
import world_streets as ws, world_roads as wr
from collections import Counter, defaultdict
from PIL import Image, ImageDraw
OUT='C:/Users/Ellis/AppData/Local/Temp/claude/8b3de19cb4b02cb0/c2f47e52-ebf0-4a7a-83a6-737601a5eede/scratchpad/'
TOPS=[]  # (tri plan [(x,y,z)*3], colour, piece id)
PIECE=[0]
def back(p): return (p[0], p[2], -p[1])
class Rec:
    def __init__(self,name): self.name=name
    def strip(self,left,right,colour,thickness=1.0):
        PIECE[0]+=1
        for k in range(len(left)-1):
            a,b,c,d=back(left[k]),back(left[k+1]),back(right[k+1]),back(right[k])
            TOPS.append(([a,b,c],colour,PIECE[0])); TOPS.append(([a,c,d],colour,PIECE[0]))
    def sheet(self,tris,rings,colour,thickness=1.0):
        PIECE[0]+=1
        for t in tris: TOPS.append(([back(p) for p in t],colour,PIECE[0]))
    def cap(self,*a,**k): PIECE[0]+=1
    def box(self,*a,**k): pass
    def cyl(self,*a,**k): pass
    def prism(self,*a,**k): pass
    def __getattr__(self,n): return lambda *a,**k: None
wr.lib.Mesh=Rec
t0=time.time()
plan=wr.load_plan(); ground=wr.load_terrain(plan)
_J=[]; _junc=wr.junctions
def _rec(*a):
    out=_junc(*a); _J.append(out); return out
wr.junctions=_rec  # the build's own junctions (a second call on the same plan differs)
ch,stats=wr.build(plan,ground)
CUTS=_J[0][0]; CORNERS=_J[0][2]; _ix=wr.Index([wr.Road(i,r) for i,r in enumerate(plan['roads'])])
print('built',round(time.time()-t0),'s',len(TOPS),'top tris',stats)
grid=defaultdict(list)
for i,(t,c,pid) in enumerate(TOPS):
    xs=[p[0] for p in t]; zs=[p[2] for p in t]
    for gx in range(int(min(xs)//16),int(max(xs)//16)+1):
        for gz in range(int(min(zs)//16),int(max(zs)//16)+1): grid[(gx,gz)].append(i)
def at(x,z):
    out=[]
    for i in grid.get((int(x//16),int(z//16)),()):
        (x1,y1,z1),(x2,y2,z2),(x3,y3,z3)=TOPS[i][0]
        den=(z2-z3)*(x1-x3)+(x3-x2)*(z1-z3)
        if abs(den)<1e-9: continue
        a=((z2-z3)*(x-x3)+(x3-x2)*(z-z3))/den; b=((z3-z1)*(x-x3)+(x1-x3)*(z-z3))/den
        if a>=-1e-6 and b>=-1e-6 and a+b<=1+1e-6: out.append((a*y1+b*y2+(1-a-b)*y3,TOPS[i][1],TOPS[i][2]))
    return out
ROADC={'asphalt','stone','tan','white','yellow'}
roads=[wr.Road(i,r) for i,r in enumerate(plan['roads'])]
gaps=[];steps=[];flick=[];paveon=[];notch=[]
for r in roads:
    n=len(r.pts); prev={}
    for k in range(n-1):
        for d in (0,0.8*r.hw,-0.8*r.hw):
            a_,b_=r.off([k],d)[0],r.off([k+1],d)[0]; x,y,z=[(a_[i]+b_[i])/2 for i in range(3)]
            h=[s for s in at(x,z) if abs(s[0]-y)<3]
            if not h: gaps.append((x,z,r.name)); prev.pop(d,None); continue
            top=max(h,key=lambda s:s[0])
            if top[1]=='concrete' or top[1]=='lightgrey': paveon.append((x,z,r.name))
            if d in prev and abs(top[0]-prev[d])>1.0: steps.append((x,z,r.name,round(top[0]-prev[d],2)))
            prev[d]=top[0]
            hs=sorted(q for q in h if q[0]>=top[0]-0.3)  # only what can be seen from above
            for u,v in zip(hs,hs[1:]):
                if v[0]-u[0]<0.07 and u[2]!=v[2] and not (u[1] in ('white','yellow') or v[1] in ('white','yellow')): flick.append((x,z,r.name,u[1],v[1])); break
        if r.town and r.kind!='trail' and k not in CUTS.get(r.idx,()) and k+1 not in CUTS.get(r.idx,()):
            for side in (1,-1):
                a_,b_=r.off([k],side*(r.hw+2.5))[0],r.off([k+1],side*(r.hw+2.5))[0]; x,y,z=[(a_[i]+b_[i])/2 for i in range(3)]
                h=[s for s in at(x,z) if abs(s[0]-y)<3]
                if not h: notch.append((x,z,r.name))
                else:
                    tp=max(q[0] for q in h); hs=sorted(q for q in h if q[0]>=tp-0.3)
                    for u,v in zip(hs,hs[1:]):
                        if v[0]-u[0]<0.07 and u[2]!=v[2] and not (u[1] in ('white','yellow') or v[1] in ('white','yellow')): flick.append((x,z,r.name,u[1],v[1])); break
bare=[];buried=[]
from shapely import Polygon as _P, Point as _Pt
PLAZAS=[_P(list(zip(q['p'][0::2],q['p'][1::2]))).buffer(1.5) for q in plan['plazas']]
for shape,town,pts in CORNERS:
    if not town: continue
    ring=shape.buffer(2.5)
    for rg in [g.exterior for g in getattr(ring,'geoms',[ring])]:
        L=rg.length; m=int(L//2)
        for i in range(m):
            pt=rg.interpolate(i*2.0); x,z=pt.x,pt.y
            y=min(pts,key=lambda p:(p[0]-x)**2+(p[2]-z)**2)[1]
            if not [s_ for s_ in at(x,z) if abs(s_[0]-y)<3] and not any(q.contains(_Pt(x,z)) for q in PLAZAS): bare.append((x,z,'junction edge'))
grassy=[]
for i,(t,c,pid) in enumerate(TOPS):
    if c not in ('grass','darkgreen','sand','white_verge'): continue  # verge colours (stone, tan, white are also road/shoulder/marking colours)
    x=sum(p[0] for p in t)/3; y=sum(p[1] for p in t)/3; z=sum(p[2] for p in t)/3
    if any(s_[1]=='asphalt' and y-0.1<s_[0]<y+0.3 for s_ in at(x,z)): grassy.append((x,z,c))
for i,(t,c,pid) in enumerate(TOPS):
    if c not in ('white','yellow'): continue
    x=sum(p[0] for p in t)/3; y=sum(p[1] for p in t)/3; z=sum(p[2] for p in t)/3
    if any(s_[1] not in ('white','yellow') and y+0.005<s_[0]<y+0.1 for s_ in at(x,z)): buried.append((x,z,c,[s_[1] for s_ in at(x,z) if y+0.005<s_[0]<y+0.1 and s_[1] not in ('white','yellow')][0]))
def cl(pts,dist=40):
    c=[]
    for g in pts:
        for q in c:
            if math.dist(q[0][:2],g[:2])<dist: q.append(g); break
        else: c.append([g])
    return c
for name,lst in (('HOLES',gaps),('STEPS',steps),('FLICKER',flick),('PAVEMENT ON ROAD',paveon),('PAVEMENT NOTCH (no pavement, no road)',notch),('BARE JUNCTION EDGE',bare),('BURIED MARKING',buried),('VERGE ON ROAD',grassy)):
    c=cl(lst); print(name,len(lst),'in',len(c),'places')
    for q in c[:int(os.environ.get('NP','8'))]: print('   ',len(q),tuple(round(v) if isinstance(v,float) else v for v in (q[0][0]+7000,q[0][1]-3000)+tuple(q[0][2:])))
COL={'grass':(110,170,80),'sand':(230,210,150),'brown':(140,110,80),'rock':(130,125,120),'snow':(250,250,250),'asphalt':(60,62,70),'stone':(150,140,130),'tan':(190,160,110),'concrete':(205,205,200),'lightgrey':(230,230,230),'white':(255,255,255),'yellow':(240,200,0),'steel':(120,120,140)}
views=os.environ.get('VIEWS')
if views:
    for vi,v in enumerate(views.split(';')):
        x0,z0=map(float,v.split(',')); x0-=7000; z0+=3000; S=4; W=160
        im=Image.new('RGB',(W*S,W*S),(120,190,90)); d=ImageDraw.Draw(im)
        tr=lambda x,z:((x-x0+W/2)*S,(z-z0+W/2)*S)
        idx=set()
        for gx in range(int((x0-W)//16),int((x0+W)//16)+1):
            for gz in range(int((z0-W)//16),int((z0+W)//16)+1): idx.update(grid.get((gx,gz),()))
        for i in sorted(idx,key=lambda i:sum(p[1] for p in TOPS[i][0])):
            d.polygon([tr(p[0],p[2]) for p in TOPS[i][0]],fill=COL.get(TOPS[i][1],(255,0,255)))
        for lst,col in ((gaps,(255,0,0)),(steps,(0,120,255)),(flick,(255,0,255)),(bare,(255,0,0)),(buried,(160,0,255)),(paveon,(255,140,0)),(notch,(0,255,255))):
            for g in lst:
                if abs(g[0]-x0)<W/2 and abs(g[1]-z0)<W/2:
                    cx,cy=tr(g[0],g[1]); d.ellipse([cx-4,cy-4,cx+4,cy+4],fill=col)
        im.save(OUT+f'o_v{vi}.png')
