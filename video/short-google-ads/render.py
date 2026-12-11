#!/usr/bin/env python3
"""Short vertical 1080×1920 : écran Google Ads (16:9) recadré/zoomé + sous-titres + repères animés.
Usage : render.py <source.mp4> <sortie_sans_son.mp4>        (rendu complet)
        render.py <source.mp4> --stills t1,t2,... <dossier>  (images de contrôle)"""
import sys, math, subprocess, os
import numpy as np, cv2
from PIL import Image, ImageDraw, ImageFont, ImageFilter
import scenario as sc

W, H, FPS = 1080, 1920, 30
PX, PY, PW, PH = 24, 250, 1032, 1000          # fenêtre vidéo
RED, YEL, WHITE, INK = (255, 59, 48), (255, 214, 10), (255, 255, 255), (12, 16, 36)
FB = "/usr/share/fonts/opentype/inter/Inter-ExtraBold.otf"
FM = "/usr/share/fonts/opentype/inter/Inter-Bold.otf"
_fc = {}
def font(path, size):
    k = (path, size)
    if k not in _fc: _fc[k] = ImageFont.truetype(path, size)
    return _fc[k]
def clamp(x, a=0.0, b=1.0): return max(a, min(b, x))
def smooth(x): x = clamp(x); return x*x*(3-2*x)
def out_cubic(x): x = clamp(x); return 1-(1-x)**3
def out_back(x):
    x = clamp(x); c1 = 1.70158; c3 = c1+1
    return 1 + c3*(x-1)**3 + c1*(x-1)**2

# ---------- fond fixe ----------
def make_bg():
    y = np.linspace(0, 1, H)[:, None, None]
    top = np.array([10, 14, 36]); bot = np.array([22, 30, 72])
    bg = (top*(1-y) + bot*y) * np.ones((1, W, 3))
    xx, yy = np.meshgrid(np.arange(W), np.arange(H))
    stripes = ((xx + yy) % 90 < 2).astype(float)[..., None] * 6
    bg = np.clip(bg + stripes, 0, 255).astype(np.uint8)
    im = Image.fromarray(bg)
    sh = Image.new("L", (W, H), 0); d = ImageDraw.Draw(sh)
    d.rounded_rectangle((PX-4, PY+12, PX+PW+4, PY+PH+22), 34, fill=150)
    sh = sh.filter(ImageFilter.GaussianBlur(26))
    im.paste(Image.new("RGB", (W, H), (0, 0, 8)), (0, 0), sh)
    # bandeau rouge d'alerte discret en haut de la fenêtre
    return np.array(im)
BG = make_bg()
_m = Image.new("L", (PW, PH), 0); ImageDraw.Draw(_m).rounded_rectangle((0, 0, PW-1, PH-1), 28, fill=255)
MASK = (np.array(_m) > 127)[..., None]

# ---------- caméra ----------
def cam_at(sg, t):
    p = smooth((t-sg["t0"])/(sg["t1"]-sg["t0"]))
    c0, c1 = sg["c0"], sg["c1"]
    cx, cy, w = [c0[i]+(c1[i]-c0[i])*p for i in range(3)]
    q = clamp((t-sg["t0"])/0.32)
    w = w*(1-0.09*(1-out_cubic(q)))             # petit « punch » de zoom à chaque coupe
    return cx, cy, w
def crop_geom(cx, cy, w):
    w = min(w, 930); h = w*PH/PW
    x0 = clamp(cx-w/2, 0, 1920-w); y0 = clamp(cy-h/2, 105, 1015-h)
    return x0, y0, w, h

# ---------- sous-titres ----------
def wrap_words(words, f, maxw, draw):
    lines, cur = [], []
    for wd in words:
        trial = " ".join(cur+[wd])
        if cur and draw.textlength(trial, font=f) > maxw: lines.append(cur); cur = [wd]
        else: cur.append(wd)
    if cur: lines.append(cur)
    return lines
_dm = ImageDraw.Draw(Image.new("RGB", (10, 10)))
CAP = []   # pré-calcul : pour chaque phrase, lignes de mots avec temps d'apparition
for text, a, b in sc.PHRASES:
    words = text.split(" ")
    size = 64 if len(text) < 52 else 58
    f = font(FB, size)
    lines = wrap_words(words, f, 930, _dm)
    n = sum(len(w) for w in words); acc = 0; li = []
    for ln in lines:
        item = []
        for wd in ln:
            tshow = a + (b-a)*0.92*acc/n - 0.04
            item.append((wd, tshow, wd in sc.HIGHLIGHT)); acc += len(wd)+1
        li.append(item)
    CAP.append(dict(a=a, b=b, f=f, size=size, lines=li))
def caption_at(t):
    cur = None
    for i, c in enumerate(CAP):
        end = c["b"]+0.55
        if i+1 < len(CAP): end = min(end, CAP[i+1]["a"]-0.02)
        if c["a"]-0.06 <= t < end: cur = c
    return cur
def draw_caption(d, c, t):
    f = c["f"]; lh = c["size"]+36; n = len(c["lines"])
    y = 1418 - n*lh/2 + 8
    for ln in c["lines"]:
        txt = " ".join(w for w, _, _ in ln)
        tw = d.textlength(txt, font=f)
        x0 = (W-tw)/2
        shown = [t >= ts for _, ts, _ in ln]
        if any(shown):
            d.rounded_rectangle((x0-26, y, x0+tw+26, y+lh-8), 22, fill=(255, 255, 255, 245))
        x = x0
        for (wd, ts, hl), on in zip(ln, shown):
            ww = d.textlength(wd+" ", font=f)
            if on:
                k = out_back((t-ts)/0.18)
                col = (229, 48, 30) if hl else (14, 18, 40)
                dy = (1-k)*14
                d.text((x, y+8+dy), wd, font=f, fill=col+(int(255*clamp((t-ts)/0.1)),))
            x += ww
        y += lh

# ---------- repères ----------
def draw_mark(d, m, t, geom, t_end):
    kind, X0, Y0, X1, Y1, ts = m
    if t < ts or t > t_end: return
    x0, y0, w, h = geom; k = PW/w
    sx0, sy0 = PX+(X0-x0)*k, PY+(Y0-y0)*k; sx1, sy1 = PX+(X1-x0)*k, PY+(Y1-y0)*k
    p = out_back((t-ts)/0.3); a = int(255*clamp((t-ts)/0.12))
    cx, cy = (sx0+sx1)/2, (sy0+sy1)/2
    hw, hh = (sx1-sx0)/2*(1.0+0.35*(1-p)), (sy1-sy0)/2*(1.0+0.35*(1-p))
    pad = 6*math.sin((t-ts)*9)+8
    box = (cx-hw-pad, cy-hh-pad, cx+hw+pad, cy+hh+pad)
    box = (max(box[0], PX+4), max(box[1], PY+4), min(box[2], PX+PW-4), min(box[3], PY+PH-4))
    for wdt, al in ((20, 55), (11, 110)):
        (d.ellipse if kind == "ring" else lambda b, **kw: d.rounded_rectangle(b, 16, **kw))(box, outline=RED+(min(al, a),), width=wdt)
    (d.ellipse if kind == "ring" else lambda b, **kw: d.rounded_rectangle(b, 16, **kw))(box, outline=RED+(a,), width=6)

def pill(d, xy, text, f, fg, bg, padx=26, pady=12):
    x, y = xy; tw = d.textlength(text, font=f); asc = f.size
    d.rounded_rectangle((x, y, x+tw+2*padx, y+asc+2*pady), (asc+2*pady)//2, fill=bg)
    d.text((x+padx, y+pady-2), text, font=f, fill=fg)
    return x+tw+2*padx

def draw_chrome(d, t):
    chap = [c for c in sc.CHAPTERS if c[0] <= t][-1]
    idx = sc.CHAPTERS.index(chap)
    pill(d, (PX, 168), f"{idx+1}/{len(sc.CHAPTERS)}  {chap[1]}", font(FM, 34), (255, 255, 255, 255), (255, 255, 255, 34))
    d.rounded_rectangle((PX, 236, PX+PW, 242), 3, fill=(255, 255, 255, 40))
    d.rounded_rectangle((PX, 236, PX+PW*clamp(t/sc.DURATION), 242), 3, fill=YEL+(255,))

def draw_badge(d, t, t0):
    p = out_back((t-t0)/0.35)
    if p <= 0: return
    cx, cy = W/2, PY+112
    f1, f2 = font(FM, 28), font(FB, 76)
    s = 0.7+0.3*p
    wb, hb = 880*s, 150*s
    d.rounded_rectangle((cx-wb/2, cy-hb/2, cx+wb/2, cy+hb/2), 30, fill=(10, 14, 36, 235), outline=(255, 255, 255, 70), width=3)
    if p < 0.6: return
    d.text((cx-340, cy-58), "CIBLE VOULUE", font=f1, fill=(170, 255, 190, 255))
    d.text((cx-340, cy-24), f"20{sc.NB}€", font=f2, fill=(120, 255, 150, 255))
    d.polygon([(cx-30, cy-26), (cx+30, cy-26), (cx+30, cy-42), (cx+66, cy-4), (cx+30, cy+34), (cx+30, cy+18), (cx-30, cy+18)], fill=YEL+(255,))
    d.text((cx+110, cy-58), "CIBLE RÉELLE", font=f1, fill=(255, 150, 140, 255))
    d.text((cx+110, cy-24), f"2{sc.NB}€", font=f2, fill=RED+(255,))

def draw_hook(d, t):
    p = out_back((t-0.15)/0.4)
    f = font(FB, 92)
    txt = "0 IMPRESSION"
    tw = d.textlength(txt, font=f)
    s = 0.6+0.4*p
    bx0, by0 = (W-tw*s)/2-34, PY+PH-190
    d.rounded_rectangle((bx0, by0, bx0+tw*s+68, by0+136*s), 30, fill=RED+(int(255*clamp(p)),))
    ff = font(FB, int(92*s))
    d.text((bx0+34, by0+10*s), txt, font=ff, fill=(255, 255, 255, int(255*clamp(p))))

def draw_lesson(d, t, t0):
    p = out_back((t-t0-0.15)/0.45)
    if p <= 0: return
    a = int(255*clamp(p))
    f = font(FB, 78); f2 = font(FB, 64)
    lines = [("N'APPLIQUE", WHITE), ("JAMAIS", YEL), ("UNE RECOMMANDATION", WHITE), ("SANS LA COMPRENDRE", RED)]
    y = PY+PH/2 - 4*86/2 + (1-p)*30
    for txt, col in lines:
        ff = f if txt in ("N'APPLIQUE", "JAMAIS") else f2
        tw = d.textlength(txt, font=ff); d.text(((W-tw)/2, y), txt, font=ff, fill=col+(a,)); y += 92

def draw_tosee(d, t, t0):
    p = out_back((t-t0-0.2)/0.4)
    if p <= 0: return
    a = int(255*clamp(p))
    f = font(FB, 74)
    tw = d.textlength("À SUIVRE…", font=f)
    d.rounded_rectangle(((W-tw)/2-40, PY+PH/2-60, (W+tw)/2+40, PY+PH/2+66), 32, fill=(10, 14, 36, int(235*clamp(p))))
    d.text(((W-tw)/2, PY+PH/2-48), "À SUIVRE…", font=f, fill=YEL+(a,))

def draw_cta(d, t, t0):
    p = out_back((t-t0-0.2)/0.5)
    if p <= 0: return
    a = int(255*clamp(p)); cy = PY+PH/2
    f0 = font(FB, 48); f1 = font(FB, 104); f2 = font(FM, 44)
    tw = d.textlength("TA CAMPAGNE NE DIFFUSE PLUS ?", font=f0)
    d.text(((W-tw)/2, cy-250+(1-p)*30), "TA CAMPAGNE NE DIFFUSE PLUS ?", font=f0, fill=(255, 255, 255, a))
    t1 = "DIAGNOSTIC"; tw1 = d.textlength(t1, font=f1)
    s = 0.8+0.2*p; bw = tw1+110
    # bulle de commentaire
    bx0, by0, bx1, by1 = (W-bw)/2, cy-140, (W+bw)/2, cy+30
    d.rounded_rectangle((bx0, by0, bx1, by1), 44, fill=RED+(a,))
    d.polygon([(bx0+90, by1-2), (bx0+150, by1-2), (bx0+80, by1+54)], fill=RED+(a,))
    d.text(((W-tw1)/2, by0+16), t1, font=f1, fill=(255, 255, 255, a))
    for i, line in enumerate(["Écris-le en commentaire", "et partage à quelqu'un qui", "fait de la pub sur Google"]):
        lw = d.textlength(line, font=f2); d.text(((W-lw)/2, cy+86+i*58+(1-p)*20), line, font=f2, fill=(255, 255, 255, a))

# ---------- flou ----------
def blur_rect(fr, r):
    x0, y0, x1, y1 = r
    roi = fr[y0:y1, x0:x1]
    sm = cv2.resize(roi, (max(2, (x1-x0)//16), max(2, (y1-y0)//16)), interpolation=cv2.INTER_AREA)
    roi2 = cv2.resize(sm, (x1-x0, y1-y0), interpolation=cv2.INTER_NEAREST)
    fr[y0:y1, x0:x1] = cv2.GaussianBlur(roi2, (0, 0), 14)

# ---------- lecture source ----------
def read_seg(src, sg):
    n = max(1, round((sg["t1"]-sg["t0"])*FPS))
    sd = sg["b"]-sg["a"]; od = sg["t1"]-sg["t0"]
    cmd = ["ffmpeg", "-loglevel", "error", "-ss", f"{sg['a']:.3f}", "-t", f"{sd+0.5:.3f}", "-i", src, "-an",
           "-vf", f"setpts=(PTS-STARTPTS)*{od/sd:.6f},fps={FPS},format=rgb24", "-frames:v", str(n), "-f", "rawvideo", "-"]
    p = subprocess.Popen(cmd, stdout=subprocess.PIPE, bufsize=10**8)
    fsz = 1920*1080*3; last = None
    for i in range(n):
        b = p.stdout.read(fsz)
        if len(b) == fsz: last = np.frombuffer(b, np.uint8).reshape(1080, 1920, 3).copy()
        if last is None: last = np.zeros((1080, 1920, 3), np.uint8)
        yield i, last
    p.stdout.close(); p.wait()

def compose(fr, sg, t):
    for r in sg["blurs"]: blur_rect(fr, r)
    cx, cy, w = cam_at(sg, t)
    x0, y0, w, h = crop_geom(cx, cy, w)
    crop = fr[int(y0):int(y0+h), int(x0):int(x0+w)]
    panel = cv2.resize(crop, (PW, PH), interpolation=cv2.INTER_AREA if w > PW else cv2.INTER_CUBIC)
    if sg.get("dim"):
        panel = (cv2.GaussianBlur(panel, (0, 0), 7).astype(np.float32)*0.38).astype(np.uint8)
    fl = 0.30*(1-clamp((t-sg["t0"])/0.16))
    if fl > 0: panel = (panel*(1-fl)+255*fl).astype(np.uint8)
    out = BG.copy()
    reg = out[PY:PY+PH, PX:PX+PW]
    out[PY:PY+PH, PX:PX+PW] = np.where(MASK, panel, reg)
    ov = Image.new("RGBA", (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(ov)
    d.rounded_rectangle((PX, PY, PX+PW-1, PY+PH-1), 28, outline=(255, 255, 255, 60), width=3)
    geom = (x0, y0, w, h)
    for m in sg["marks"]: draw_mark(d, m, t, geom, sg["t1"])
    if sg.get("hook"): draw_hook(d, t)
    if sg.get("badge"): draw_badge(d, t, 44.21)
    if sg.get("lesson"): draw_lesson(d, t, sg["t0"])
    if sg.get("tosee"): draw_tosee(d, t, sg["t0"])
    if sg.get("cta"): draw_cta(d, t, sg["t0"])
    draw_chrome(d, t)
    c = caption_at(t)
    if c: draw_caption(d, c, t)
    base = Image.fromarray(out).convert("RGBA"); base.alpha_composite(ov)
    return base.convert("RGB")

def seg_at(t):
    for s in sc.S:
        if s["t0"] <= t < s["t1"]: return s
    return sc.S[-1]

def main():
    src = sys.argv[1]
    if sys.argv[2] == "--stills":
        ts = [float(x) for x in sys.argv[3].split(",")]; od = sys.argv[4]; os.makedirs(od, exist_ok=True)
        for t in ts:
            sg = seg_at(t); sd = sg["b"]-sg["a"]; od_ = sg["t1"]-sg["t0"]
            ss = sg["a"]+(t-sg["t0"])*sd/od_
            raw = subprocess.run(["ffmpeg", "-loglevel", "error", "-ss", f"{ss:.3f}", "-i", src, "-frames:v", "1", "-f", "rawvideo", "-pix_fmt", "rgb24", "-"], capture_output=True).stdout
            fr = np.frombuffer(raw, np.uint8).reshape(1080, 1920, 3).copy()
            compose(fr, sg, t).save(f"{od}/still_{t:06.2f}.png")
        return
    outp = sys.argv[2]
    enc = subprocess.Popen(["ffmpeg", "-loglevel", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
        "-c:v", "libx264", "-preset", "medium", "-crf", "21", "-pix_fmt", "yuv420p", "-movflags", "+faststart", outp], stdin=subprocess.PIPE)
    total = round(sc.DURATION*FPS); done = 0
    for sg in sc.S:
        for i, fr in read_seg(src, sg):
            t = sg["t0"]+i/FPS
            enc.stdin.write(compose(fr, sg, t).tobytes()); done += 1
        print(f"plan {sg['t0']:.1f}-{sg['t1']:.1f} ok ({done}/{total})", flush=True)
    enc.stdin.close(); enc.wait()

if __name__ == "__main__": main()
