import sys, pymupdf
doc = pymupdf.open(sys.argv[1]); page = doc[int(sys.argv[2])-1]
x0,y0,x1,y1 = [float(v)*72 for v in sys.argv[3:7]]   # inches -> points
dpi = int(sys.argv[7]); out = sys.argv[8]
pix = page.get_pixmap(dpi=dpi, clip=pymupdf.Rect(x0,y0,x1,y1))
pix.save(out); print(out, pix.width, pix.height)
