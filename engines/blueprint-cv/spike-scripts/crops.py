import sys, json, numpy as np, pymupdf, cv2
pdf, pno, js, which, n, out = sys.argv[1], int(sys.argv[2]), sys.argv[3], sys.argv[4], int(sys.argv[5]), sys.argv[6]
page = pymupdf.open(pdf)[pno-1]; R = page.rotation_matrix; dpi = 200; half = 1.25*72
items = json.load(open(js))[which][:n]; tiles = []
for c in items:
    h = pymupdf.Point(c["cx"], c["cy"]) * R
    clip = pymupdf.Rect(h.x-half, h.y-half, h.x+half, h.y+half) & page.rect
    pix = page.get_pixmap(dpi=dpi, clip=clip)
    img = cv2.cvtColor(np.frombuffer(pix.samples, np.uint8).reshape(pix.h, pix.w, pix.n).copy(), cv2.COLOR_RGB2BGR)
    img = cv2.resize(img, (500, 500)); s = 500/(2*half)
    cv2.circle(img, (250, 250), int(c["r"]*s), (0, 0, 255), 2)
    cv2.putText(img, f"r={c['r']:.1f}pt leaf={c['leaf']}", (5, 20), cv2.FONT_HERSHEY_SIMPLEX, 0.55, (0, 0, 255), 2)
    print(f"{which}: hinge at ({h.x/72:.2f} in, {h.y/72:.2f} in) r={c['r']:.1f} leaf={c['leaf']} sweep={c['sweep']:.0f}")
    tiles.append(img)
while len(tiles) % 4: tiles.append(np.full((500, 500, 3), 255, np.uint8))
rows = [np.hstack(tiles[i:i+4]) for i in range(0, len(tiles), 4)]
cv2.imwrite(out, np.vstack(rows)); print(out)
