import sys, json, numpy as np, pymupdf, cv2
pdf, pno, js, out = sys.argv[1], int(sys.argv[2]), sys.argv[3], sys.argv[4]
x0i, y0i, x1i, y1i = map(float, sys.argv[5:9]); dpi = int(sys.argv[9])
page = pymupdf.open(pdf)[pno-1]; R = page.rotation_matrix
clip = pymupdf.Rect(x0i*72, y0i*72, x1i*72, y1i*72)
pix = page.get_pixmap(dpi=dpi, clip=clip)
img = cv2.cvtColor(np.frombuffer(pix.samples, np.uint8).reshape(pix.h, pix.w, pix.n).copy(), cv2.COLOR_RGB2BGR)
s = dpi/72
data = json.load(open(js))
for i, c in enumerate(data["candidates"], 1):
    hinge = pymupdf.Point(c["cx"], c["cy"]) * R
    r = c["r"]
    x0, y0, x1, y1 = (hinge.x - r - clip.x0)*s, (hinge.y - r - clip.y0)*s, (hinge.x + r - clip.x0)*s, (hinge.y + r - clip.y0)*s
    cv2.rectangle(img, (int(x0), int(y0)), (int(x1), int(y1)), (0, 170, 0), 2)
    cv2.putText(img, str(i), (int(x0), int(y0)-4), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 0, 255), 2)
cv2.imwrite(out, img); print(out, img.shape)
