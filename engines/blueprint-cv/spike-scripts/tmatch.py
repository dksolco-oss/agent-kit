"""Spike B: classic legend/template matching (OpenCV) on the rendered sheet with 8 orientations."""
import sys, time, cv2, numpy as np, pymupdf
pdf, pno = sys.argv[1], int(sys.argv[2]); tx0, ty0, tx1, ty1 = map(float, sys.argv[3:7]); out_png = sys.argv[7]
dpi = 200; t0 = time.time()
page = pymupdf.open(pdf)[pno - 1]
pix = page.get_pixmap(dpi=dpi, colorspace=pymupdf.csGRAY)
gray = np.frombuffer(pix.samples, np.uint8).reshape(pix.h, pix.w)
tpl = gray[int(ty0 * dpi):int(ty1 * dpi), int(tx0 * dpi):int(tx1 * dpi)]
cv2.imwrite(out_png.replace(".png", "_template.png"), tpl)
variants = []
for k in range(4):
    v = np.rot90(tpl, k); variants.append(v); variants.append(np.fliplr(v))
print(f"sheet {gray.shape} template {tpl.shape} render {time.time() - t0:.1f}s")
def nms(boxes, iou=0.3):
    boxes = sorted(boxes, key=lambda b: -b[4]); keep = []
    for b in boxes:
        ok = True
        for k in keep:
            ix = max(0, min(b[2], k[2]) - max(b[0], k[0])); iy = max(0, min(b[3], k[3]) - max(b[1], k[1]))
            inter = ix * iy; union = (b[2] - b[0]) * (b[3] - b[1]) + (k[2] - k[0]) * (k[3] - k[1]) - inter
            if union > 0 and inter / union > iou: ok = False; break
        if ok: keep.append(b)
    return keep
t1 = time.time(); allhits = []
for vi, v in enumerate(variants):
    res = cv2.matchTemplate(gray, v, cv2.TM_CCOEFF_NORMED)
    ys, xs = np.where(res >= 0.45)
    h, w = v.shape
    allhits += [(int(x), int(y), int(x + w), int(y + h), float(res[y, x]), vi) for y, x in zip(ys, xs)]
print(f"8 variants matched in {time.time() - t1:.1f}s; raw hits>=0.45: {len(allhits)}")
for thr in (0.45, 0.5, 0.55, 0.6, 0.65, 0.7, 0.75, 0.8):
    print(f"  thr {thr}: {len(nms([b for b in allhits if b[4] >= thr]))} boxes after NMS")
thr = float(sys.argv[8]) if len(sys.argv) > 8 else 0.6
keep = nms([b for b in allhits if b[4] >= thr])
img = cv2.cvtColor(gray, cv2.COLOR_GRAY2BGR)
for (x0, y0, x1, y1, sc, vi) in keep:
    cv2.rectangle(img, (x0, y0), (x1, y1), (0, 0, 255), 4); cv2.putText(img, f"{sc:.2f}", (x0, y0 - 6), cv2.FONT_HERSHEY_SIMPLEX, 0.9, (0, 0, 255), 2)
small = cv2.resize(img, None, fx=0.5, fy=0.5, interpolation=cv2.INTER_AREA)
cv2.imwrite(out_png, small); print(f"overlay at thr {thr}: {len(keep)} boxes -> {out_png}; total {time.time() - t0:.1f}s")
