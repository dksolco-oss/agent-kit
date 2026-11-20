import sys, fitz
path = sys.argv[1]
doc = fitz.open(path)
print("pages", len(doc))
rows = []
for i, page in enumerate(doc):
    txt = page.get_text("text")
    imgs = page.get_images(full=True)
    try:
        ndraw = len(page.get_drawings())
    except Exception as e:
        ndraw = -1
    r = page.rect
    first = txt.strip().splitlines()[:1]
    # sheet number guess: tokens like A-100, S200, M1.1, E3.1
    import re
    m = re.findall(r"\b([A-Z]{1,2}-?\d{1,3}(?:\.\d)?)\b", txt)
    rows.append((i+1, int(r.width), int(r.height), len(txt), len(imgs), ndraw))
    if len(sys.argv) > 2 and sys.argv[2] == "verbose":
        print(i+1, int(r.width), int(r.height), "chars", len(txt), "imgs", len(imgs), "draw", ndraw, "| door hits", txt.upper().count("DOOR"), "legend", txt.upper().count("LEGEND"), "schedule", txt.upper().count("SCHEDULE"))
tot_chars = sum(r[3] for r in rows); tot_imgs = sum(r[4] for r in rows); tot_draw = sum(r[5] for r in rows)
print("total chars", tot_chars, "total images", tot_imgs, "total vector paths", tot_draw)
print("pages with <50 chars:", [r[0] for r in rows if r[3] < 50])
