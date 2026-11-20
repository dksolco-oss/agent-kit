"""Spike C: layered CAD PDF -> take the door layer, cluster its paths into door instances (no CV at all)."""
import sys, json, numpy as np, pymupdf, cv2
pdf, pno, layer_sub, out = sys.argv[1], int(sys.argv[2]), sys.argv[3].upper(), sys.argv[4]
page = pymupdf.open(pdf)[pno-1]; R = page.rotation_matrix
rects = [d["rect"] for d in page.get_drawings() if d.get("layer") and layer_sub in d["layer"].upper()]
print(f"page {pno}: {len(rects)} paths on layers containing '{layer_sub}'")
# union-find by rect proximity (gap <= tol pt)
tol = 3.0; parent = list(range(len(rects)))
def find(i):
    while parent[i] != i: parent[i] = parent[parent[i]]; i = parent[i]
    return i
grown = [pymupdf.Rect(r.x0-tol, r.y0-tol, r.x1+tol, r.y1+tol) for r in rects]
for i in range(len(rects)):
    for j in range(i+1, len(rects)):
        if grown[i].intersects(rects[j]): parent[find(i)] = find(j)
groups = {}
for i, r in enumerate(rects): groups.setdefault(find(i), []).append(r)
clusters = []
for g in groups.values():
    u = pymupdf.Rect(g[0])
    for r in g[1:]: u |= r
    clusters.append(dict(x0=u.x0, y0=u.y0, x1=u.x1, y1=u.y1, w=u.width, h=u.height, n=len(g)))
sizes = sorted(round(max(c["w"], c["h"]), 1) for c in clusters)
print(f"clusters: {len(clusters)}; size (pt) min/median/max: {sizes[0]}/{sizes[len(sizes)//2]}/{sizes[-1]}")
json.dump(clusters, open(out + ".json", "w"), indent=1)
# tile the first 16 clusters for a visual check
tiles = []
for c in clusters[:16]:
    u = pymupdf.Rect(c["x0"], c["y0"], c["x1"], c["y1"]) * R; u.normalize()
    cx, cy = (u.x0+u.x1)/2, (u.y0+u.y1)/2; half = max(u.width, u.height)/2 + 25
    clip = pymupdf.Rect(cx-half, cy-half, cx+half, cy+half) & page.rect
    pix = page.get_pixmap(dpi=300, clip=clip)
    img = cv2.cvtColor(np.frombuffer(pix.samples, np.uint8).reshape(pix.h, pix.w, pix.n).copy(), cv2.COLOR_RGB2BGR)
    img = cv2.resize(img, (300, 300)); s = 300/(2*half)
    cv2.rectangle(img, (int((u.x0-clip.x0)*s), int((u.y0-clip.y0)*s)), (int((u.x1-clip.x0)*s), int((u.y1-clip.y0)*s)), (0,0,255), 2)
    tiles.append(img)
while len(tiles) % 4: tiles.append(np.full((300,300,3), 255, np.uint8))
cv2.imwrite(out, np.vstack([np.hstack(tiles[i:i+4]) for i in range(0, len(tiles), 4)])); print(out)
