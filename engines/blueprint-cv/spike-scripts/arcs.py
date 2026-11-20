"""Spike A: find door swings in a VECTOR pdf page by geometry alone (no training, no raster).
Chains line segments by shared endpoints, fits circles, keeps ~quarter arcs with a leaf line from the hinge."""
import sys, json, math, time
import numpy as np, pymupdf, cv2

pdf, pno, out_png, out_json = sys.argv[1], int(sys.argv[2]), sys.argv[3], sys.argv[4]
RMIN, RMAX = float(sys.argv[5]) if len(sys.argv) > 5 else 15.0, float(sys.argv[6]) if len(sys.argv) > 6 else 80.0  # radius in PDF points
t0 = time.time()
doc = pymupdf.open(pdf); page = doc[pno - 1]
segs = []
for d in page.get_drawings():
    for it in d["items"]:
        if it[0] == "l":
            p1, p2 = it[1], it[2]
            if (p1.x - p2.x) ** 2 + (p1.y - p2.y) ** 2 > 1e-6:
                segs.append((p1.x, p1.y, p2.x, p2.y))
        elif it[0] == "c":  # cubic bezier: sample into 8 chained segments so true arcs chain like flattened ones
            P0, P1, P2, P3 = it[1], it[2], it[3], it[4]
            prev = (P0.x, P0.y)
            for k in range(1, 9):
                t = k / 8.0
                x = (1-t)**3*P0.x + 3*(1-t)**2*t*P1.x + 3*(1-t)*t**2*P2.x + t**3*P3.x
                y = (1-t)**3*P0.y + 3*(1-t)**2*t*P1.y + 3*(1-t)*t**2*P2.y + t**3*P3.y
                segs.append((prev[0], prev[1], x, y)); prev = (x, y)
t1 = time.time()
print(f"segments {len(segs)} loaded in {t1 - t0:.1f}s")

def key(x, y): return (round(x * 20), round(y * 20))  # 0.05 pt buckets
adj = {}
for i, (x1, y1, x2, y2) in enumerate(segs):
    adj.setdefault(key(x1, y1), []).append(i)
    adj.setdefault(key(x2, y2), []).append(i)

# walk chains through degree-2 nodes
used = [False] * len(segs)
chains = []
def other_end(i, k):
    x1, y1, x2, y2 = segs[i]
    return (x2, y2) if key(x1, y1) == k else (x1, y1)
for i in range(len(segs)):
    if used[i]: continue
    x1, y1, x2, y2 = segs[i]
    pts = [(x1, y1), (x2, y2)]; used[i] = True
    for direction in (0, 1):
        cur = pts[-1] if direction == 0 else pts[0]
        while True:
            k = key(*cur); nb = [j for j in adj.get(k, []) if not used[j]]
            if len(adj.get(k, [])) != 2 or len(nb) != 1: break
            j = nb[0]; used[j] = True
            nxt = other_end(j, k)
            if direction == 0: pts.append(nxt)
            else: pts.insert(0, nxt)
            cur = nxt
    if len(pts) >= 5: chains.append(pts)
t2 = time.time()
print(f"chains with >=4 segments: {len(chains)} ({t2 - t1:.1f}s)")

def fit_circle(P):
    x, y = P[:, 0], P[:, 1]
    A = np.c_[2 * x, 2 * y, np.ones(len(x))]; b = x ** 2 + y ** 2
    sol, *_ = np.linalg.lstsq(A, b, rcond=None)
    cx, cy = sol[0], sol[1]; r = math.sqrt(max(sol[2] + cx ** 2 + cy ** 2, 0))
    res = np.sqrt((x - cx) ** 2 + (y - cy) ** 2) - r
    return cx, cy, r, float(np.sqrt(np.mean(res ** 2)))

cands = []
for pts in chains:
    P = np.array(pts)
    cx, cy, r, rms = fit_circle(P)
    if not (RMIN <= r <= RMAX) or rms > 0.03 * r: continue
    ang = np.unwrap(np.arctan2(P[:, 1] - cy, P[:, 0] - cx))
    sweep = abs(math.degrees(ang[-1] - ang[0]))
    if not (70 <= sweep <= 110): continue
    # leaf line: a segment from the hinge (center) to one arc endpoint
    e1, e2 = pts[0], pts[-1]
    leaf = None
    for (x1, y1, x2, y2) in segs:
        for (ax, ay), (bx, by) in (((x1, y1), (x2, y2)), ((x2, y2), (x1, y1))):
            if (ax - cx) ** 2 + (ay - cy) ** 2 <= (0.08 * r) ** 2:
                for e in (e1, e2):
                    if (bx - e[0]) ** 2 + (by - e[1]) ** 2 <= (0.08 * r) ** 2:
                        leaf = (ax, ay, bx, by)
        if leaf: break
    cands.append(dict(cx=cx, cy=cy, r=r, rms=rms, sweep=sweep, leaf=bool(leaf), n=len(pts),
                      bbox=[float(min(cx - r, P[:, 0].min())), float(min(cy - r, P[:, 1].min())),
                            float(max(cx + r, P[:, 0].max())), float(max(cy + r, P[:, 1].max()))]))
t3 = time.time()
with_leaf = [c for c in cands if c["leaf"]]
print(f"quarter arcs r in [{RMIN},{RMAX}]pt: {len(cands)}; with hinge-leaf line: {len(with_leaf)} ({t3 - t2:.1f}s)")
# dedupe (pairs of arcs sharing a center within 1pt = same door drawn twice)
final = []
for c in sorted(with_leaf, key=lambda c: -c["n"]):
    if all((c["cx"] - f["cx"]) ** 2 + (c["cy"] - f["cy"]) ** 2 > 4 for f in final): final.append(c)
print(f"distinct hinge points: {len(final)}")
for c in final: print(f"  hinge=({c['cx']:.0f},{c['cy']:.0f}) r={c['r']:.1f}pt ~{c['r']/9:.1f}ft@1/8in  sweep={c['sweep']:.0f}")
json.dump(dict(page=pno, candidates=final, quarter_arcs=cands, all_quarter_arcs=len(cands), seconds=t3 - t0), open(out_json, "w"), indent=1)
dpi = 100; s = dpi / 72
pix = page.get_pixmap(dpi=dpi); img = np.frombuffer(pix.samples, np.uint8).reshape(pix.h, pix.w, pix.n).copy()
img = cv2.cvtColor(img, cv2.COLOR_RGB2BGR)
for c in cands:
    x0, y0, x1, y1 = [int(v * s) for v in c["bbox"]]
    cv2.rectangle(img, (x0, y0), (x1, y1), (0, 200, 0) if c["leaf"] else (0, 140, 255), 3)
cv2.imwrite(out_png, img); print("overlay", out_png, f"total {time.time() - t0:.1f}s")
