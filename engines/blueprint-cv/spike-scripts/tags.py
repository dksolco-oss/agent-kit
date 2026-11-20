"""Spike D: door TAG bubbles (stadium = two 180-degree semicircles + two lines) on an outlined-text vector sheet."""
import sys, math, json, numpy as np, pymupdf, cv2
pdf, pno, out = sys.argv[1], int(sys.argv[2]), sys.argv[3]
RMIN, RMAX = 3.0, 9.0
page = pymupdf.open(pdf)[pno-1]; R = page.rotation_matrix
segs = []
for d in page.get_drawings():
    for it in d["items"]:
        if it[0] == "l" and abs(it[1]-it[2]) > 1e-3: segs.append((it[1].x, it[1].y, it[2].x, it[2].y))
        elif it[0] == "c":
            P0,P1,P2,P3 = it[1:5]; prev=(P0.x,P0.y)
            for k in range(1,9):
                t=k/8; x=(1-t)**3*P0.x+3*(1-t)**2*t*P1.x+3*(1-t)*t**2*P2.x+t**3*P3.x; y=(1-t)**3*P0.y+3*(1-t)**2*t*P1.y+3*(1-t)*t**2*P2.y+t**3*P3.y
                segs.append((prev[0],prev[1],x,y)); prev=(x,y)
def key(x,y): return (round(x*20), round(y*20))
adj={}
for i,(x1,y1,x2,y2) in enumerate(segs): adj.setdefault(key(x1,y1),[]).append(i); adj.setdefault(key(x2,y2),[]).append(i)
used=[False]*len(segs); chains=[]
def other(i,k):
    x1,y1,x2,y2=segs[i]; return (x2,y2) if key(x1,y1)==k else (x1,y1)
for i in range(len(segs)):
    if used[i]: continue
    x1,y1,x2,y2=segs[i]; pts=[(x1,y1),(x2,y2)]; used[i]=True
    for direction in (0,1):
        cur = pts[-1] if direction==0 else pts[0]
        while True:
            k=key(*cur); nb=[j for j in adj.get(k,[]) if not used[j]]
            if len(adj.get(k,[]))!=2 or len(nb)!=1: break
            j=nb[0]; used[j]=True; nxt=other(j,k)
            pts.append(nxt) if direction==0 else pts.insert(0,nxt); cur=nxt
    if len(pts)>=5: chains.append(pts)
semis=[]
for pts in chains:
    P=np.array(pts); x,y=P[:,0],P[:,1]
    A=np.c_[2*x,2*y,np.ones(len(x))]; b=x**2+y**2; sol,*_=np.linalg.lstsq(A,b,rcond=None)
    cx,cy=sol[0],sol[1]; r=math.sqrt(max(sol[2]+cx**2+cy**2,0))
    if not (RMIN<=r<=RMAX): continue
    res=np.sqrt((x-cx)**2+(y-cy)**2)-r
    if np.sqrt(np.mean(res**2))>0.05*r: continue
    ang=np.unwrap(np.arctan2(y-cy,x-cx)); sweep=abs(math.degrees(ang[-1]-ang[0]))
    if 160<=sweep<=200: semis.append((cx,cy,r))
print(f"semicircles r in [{RMIN},{RMAX}]: {len(semis)}")
# pair semicircles of equal radius whose centers are 1.5r..8r apart -> stadium tags
tags=[]; usedS=set()
for i,(ax,ay,ar) in enumerate(semis):
    if i in usedS: continue
    best=None
    for j,(bx,by,br) in enumerate(semis):
        if j<=i or j in usedS or abs(ar-br)>0.15*ar: continue
        d=math.hypot(ax-bx,ay-by)
        if 1.5*ar<=d<=8*ar and (best is None or d<best[0]): best=(d,j)
    if best:
        j=best[1]; usedS.update((i,j)); bx,by,br=semis[j]
        tags.append(dict(cx=(ax+bx)/2, cy=(ay+by)/2, r=ar, length=best[0]))
print(f"stadium tags (paired semicircles): {len(tags)}")
json.dump(tags, open(out+".json","w"), indent=1)
dpi=100; s=dpi/72; pix=page.get_pixmap(dpi=dpi)
img=cv2.cvtColor(np.frombuffer(pix.samples,np.uint8).reshape(pix.h,pix.w,pix.n).copy(),cv2.COLOR_RGB2BGR)
for t in tags:
    c=pymupdf.Point(t["cx"],t["cy"])*R; h=t["length"]/2+t["r"]+4
    cv2.rectangle(img,(int((c.x-h)*s),int((c.y-h)*s)),(int((c.x+h)*s),int((c.y+h)*s)),(0,0,255),3)
cv2.imwrite(out,img); print(out)
