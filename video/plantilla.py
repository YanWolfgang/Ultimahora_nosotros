"""Plantilla «Última en 30» de NOSOTROS: video vertical 1080x1920 con clips, titulares, subtítulos y voz.

Uso (desde una carpeta de trabajo con internet):
  python3 plantilla.py nota.json --prueba 0.5 3 8    -> hoja.jpg con esos segundos
  python3 plantilla.py nota.json                     -> final.mp4 (necesita voz.mp3)
La descripción de nota.json está en README.md.
"""
import json, math, os, re, subprocess, sys, urllib.parse, urllib.request, wave

AQUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(AQUI, "..", "kit"))
import cv2
import nos
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

W, H, FPS = 1080, 1920, 30
COL = {"rojo": nos.ROJO, "amarillo": nos.AMARILLO, "tinta": nos.TINTA, "blanco": nos.BLANCO}
UA = "NOSOTROS-fotos/1.0 (https://github.com/YanWolfgang; noticias)"
F = nos.F
cv2.setNumThreads(2)

N = json.load(open(sys.argv[1], encoding="utf-8"))
DUR = N["duracion"]
CORTES = N["cortes"]
GANCHO = N.get("gancho_hasta", 4.0)


# ---------- clips ----------
def bajar():
    os.makedirs("clips", exist_ok=True)
    for k, c in N["clips"].items():
        p = f"clips/{k}.v"
        if os.path.exists(p) and os.path.getsize(p) > 10000:
            continue
        url = c.get("url")
        if not url:
            q = urllib.parse.urlencode({"action": "query", "format": "json", "titles": "File:" + c["commons"],
                                        "prop": "imageinfo", "iiprop": "url"})
            r = urllib.request.Request("https://commons.wikimedia.org/w/api.php?" + q, headers={"User-Agent": UA})
            url = next(iter(json.load(urllib.request.urlopen(r))["query"]["pages"].values()))["imageinfo"][0]["url"]
        subprocess.run(["curl", "-sfL", "-A", UA, "-o", p, url], check=True)


LECT = {}


def leer(i):
    c = CORTES[i]
    n = int((c["b"] - c["a"]) * FPS) + 4
    if i not in LECT:
        pre = N["clips"][c["clip"]].get("recorte")  # recorte previo «w:h:x:y» para quitar barras negras
        z = c.get("zoom", 1)
        vf = f"setpts=PTS/{c.get('vel', 1)},fps={FPS}," + (f"crop={pre}," if pre else "")
        vf += (f"crop=trunc(ih/{z}*9/16/2)*2:trunc(ih/{z}/2)*2:(iw-ow)*{c.get('x', .5)}:(ih-oh)*{c.get('y', .5)},"
               f"scale={W}:{H}:flags=bicubic,eq=contrast=1.08:saturation=1.12")
        LECT[i] = [subprocess.Popen(["ffmpeg", "-loglevel", "quiet", "-ss", str(c.get("src", 0)), "-i", f"clips/{c['clip']}.v",
                                     "-vf", vf, "-frames:v", str(n), "-f", "rawvideo", "-pix_fmt", "bgr24", "-"],
                                    stdout=subprocess.PIPE), None]
    x = LECT[i][0].stdout.read(W * H * 3)
    if len(x) == W * H * 3:
        LECT[i][1] = np.frombuffer(x, np.uint8).reshape(H, W, 3)
    if LECT[i][1] is None:
        raise SystemExit(f"El corte {i} ({c['clip']}) no dio imagen: revisa «src»")
    return LECT[i][1]


# ---------- capas ----------
def capa():
    return Image.new("RGBA", (W, H), (0, 0, 0, 0))


def caja(im, cx, y, txt, tam, fondo, color, rot=0):
    f = F(tam)
    w = nos.tw(ImageDraw.Draw(im), txt, f) + 56
    while w > 1000:
        tam -= 4
        f = F(tam)
        w = nos.tw(ImageDraw.Draw(im), txt, f) + 56
    h = int(tam * 1.32)
    c = Image.new("RGBA", (w, h), COL[fondo] + (255,))
    ImageDraw.Draw(c).text((w // 2, h // 2), txt, font=f, fill=COL[color], anchor="mm")
    if rot:
        c = c.rotate(rot, expand=True, resample=Image.BICUBIC)
    nos.sombra(im, c, (int(cx - c.width / 2), y))


def prep(im):
    b = im.getbbox()
    a = np.asarray(im.crop(b)).astype(np.uint16)
    al = a[:, :, 3:4]
    return b, a[:, :, 2::-1] * al, 255 - al


def pegar(fr, p, s=1.0):
    (x0, y0, x1, y1), c, ia = p
    if s != 1:
        w, h = int((x1 - x0) * s), int((y1 - y0) * s)
        c = cv2.resize(c, (w, h))
        ia = cv2.resize(ia, (w, h))[:, :, None]
        x0, y0 = (x0 + x1) // 2 - w // 2, (y0 + y1) // 2 - h // 2
        l, q = max(0, -x0), max(0, x0 + w - W)
        c, ia = c[:, l:w - q], ia[:, l:w - q]
        x0 += l
        x1, y1 = x0 + c.shape[1], y0 + h
    r = fr[y0:y1, x0:x1]
    r[:] = ((c.astype(np.uint32) + r.astype(np.uint32) * ia) // 255).astype(np.uint8)


def subtitulo(txt):
    """Estilo de los reels del canal: blanco, tipo Helvetica bold, sin caja, sombra corta."""
    f = ImageFont.truetype("/usr/share/fonts/truetype/liberation2/LiberationSans-Bold.ttf", 74)
    im, tr = capa(), -2.2
    d = ImageDraw.Draw(im)
    w = sum(d.textlength(c, font=f) + tr for c in txt) - tr

    def pinta(im, dx, dy, col):
        d = ImageDraw.Draw(im)
        x = 540 - w / 2 + dx
        for ch in txt:
            d.text((x, 1380 + dy), ch, font=f, fill=col, anchor="ls")
            x += d.textlength(ch, font=f) + tr

    pinta(im, 3, 5, (0, 0, 0, 215))
    im = im.filter(ImageFilter.GaussianBlur(3))
    pinta(im, 2, 3, (0, 0, 0, 170))
    pinta(im, 0, 0, (255, 255, 255, 255))
    return prep(im)


def subtitulos():
    cortas = set("el la los las de del y en si a tu con por se ya así que más para otra mal es un una sin su al".split())
    ws = [(float(p.split()[0]), p.split()[1]) for p in N["palabras"].split("|")]
    out, i = [], 0
    while i < len(ws):
        j, t = i + 1, ws[i][1]
        while (j < len(ws) and t[-1] not in ".,:" and j - i < 3 and len(t + " " + ws[j][1]) <= 17
               and (ws[j - 1][1].lower() in cortas or len(t + " " + ws[j][1]) <= 9)):
            t += " " + ws[j][1]
            j += 1
        out.append((ws[i][0], ws[j][0] if j < len(ws) else N["voz_fin"], subtitulo(t)))
        i = j
    return out


def marca(clip):
    im = capa()
    l = nos.asset("logo-n")
    l = l.resize((100, int(100 * l.height / l.width)), Image.LANCZOS)
    nos.sombra(im, l, (W - 164, 150), radio=10, opac=130, desp=(0, 3))
    if clip != "MAPA":
        d = ImageDraw.Draw(im)
        for k, (t, s, p) in enumerate((("Imágenes de archivo", 28, "bodyb"), (N["clips"][clip]["credito"], 23, "body"))):
            d.text((540, 1530 + k * 36), t, font=F(s, p), fill=(255, 255, 255, 245), anchor="mm",
                   stroke_width=3, stroke_fill=(0, 0, 0, 190))
    return prep(im)


def capas():
    out = []
    for t in N.get("titulares", []):
        im = capa()
        caja(im, t.get("x", 540), t["y"], t["txt"], t["tam"], t.get("fondo", "blanco"), t.get("color", "tinta"), t.get("rot", 0))
        out.append((t["a"], t["b"], prep(im)))
    for c in N.get("cifras", []):
        im = capa()
        d = ImageDraw.Draw(im)
        tam = 270
        while nos.tw(d, c["n"], F(tam)) > 940:
            tam -= 10
        d.text((540, 600), c["n"], font=F(tam), fill=COL["amarillo"], anchor="mm", stroke_width=6, stroke_fill=COL["tinta"])
        caja(im, 540, 770, c["txt"], 72, "rojo", "blanco", -1)
        d = ImageDraw.Draw(im)
        d.text((540, 935), c.get("sub", ""), font=F(46, "b"), fill=COL["blanco"], anchor="mm", stroke_width=3, stroke_fill=COL["tinta"])
        d.text((540, 995), c.get("fuente", ""), font=F(28, "body"), fill=COL["blanco"], anchor="mm", stroke_width=2, stroke_fill=COL["tinta"])
        out.append((c["a"], c["b"], prep(im)))
    c = N["cierre"]
    im = capa()
    wm = nos.asset("marca")
    wm = wm.resize((520, int(520 * wm.height / wm.width)), Image.LANCZOS)
    im.alpha_composite(wm, (280, 520))
    caja(im, 540, 750, "SÍGUENOS", 150, "rojo", "blanco", -2)
    ImageDraw.Draw(im).text((540, 1080), "Fuentes: " + c["fuentes"], font=F(27, "body"), fill=COL["blanco"], anchor="mm",
                            stroke_width=2, stroke_fill=COL["tinta"])
    out.append((c["a"], DUR + 1, prep(im)))
    return out


# ---------- mapa ----------
def mapa():
    m = N["mapa"]
    url = {"mundo": "world-atlas@2/countries-10m.json", "eeuu": "us-atlas@3/states-10m.json"}[m.get("base", "mundo")]
    p = os.path.basename(url)
    if not os.path.exists(p):
        subprocess.run(["curl", "-sfL", "-o", p, "https://cdn.jsdelivr.net/npm/" + url], check=True)
    tj = json.load(open(p))
    s, t = tj["transform"]["scale"], tj["transform"]["translate"]
    arcos = []
    for ar in tj["arcs"]:
        x = y = 0
        o = []
        for q in ar:
            x += q[0]
            y += q[1]
            o.append((x * s[0] + t[0], y * s[1] + t[1]))
        arcos.append(o)

    def anillo(r):
        o = []
        for i in r:
            a = arcos[i] if i >= 0 else arcos[~i][::-1]
            o += a[1:] if o else a
        return o

    merc = lambda la: math.degrees(math.log(math.tan(math.pi / 4 + math.radians(max(-80, min(80, la))) / 2)))
    lo0, la0 = m["centro"]
    K = m["escala"]
    pr = lambda lo, la: (540 + (lo - lo0) * K, 800 - (merc(la) - merc(la0)) * K)
    im = Image.new("RGB", (W * 2, H * 2), (16, 34, 58))
    d = ImageDraw.Draw(im)
    for g in tj["objects"]["countries" if m.get("base", "mundo") == "mundo" else "states"]["geometries"]:
        if "arcs" not in g:
            continue
        for pol in (g["arcs"] if g["type"] == "MultiPolygon" else [g["arcs"]]):
            pts = [(x * 2, y * 2) for x, y in (pr(*z) for z in anillo(pol[0]))]
            if max(p[0] for p in pts) < 0 or min(p[0] for p in pts) > W * 2 or max(p[1] for p in pts) < 0 or min(p[1] for p in pts) > H * 2:
                continue
            d.polygon(pts, fill=(205, 60, 40) if g["properties"]["name"] in m["resalta"] else (62, 82, 110))
            d.line(pts + pts[:1], fill=(16, 34, 58), width=4)
    im = im.resize((W, H), Image.LANCZOS)
    d = ImageDraw.Draw(im)
    for lo, la, txt in m.get("lugares", []):
        x, y = pr(lo, la)
        d.text((x, y), txt, font=F(40, "b"), fill=COL["blanco"], anchor="mm", stroke_width=3, stroke_fill=COL["tinta"])
    return np.asarray(im)[:, :, ::-1].copy(), tuple(int(v) for v in pr(*m["punto"]))


# ---------- cuadros ----------
def base(i, t):
    c = CORTES[i]
    e = t - c["a"]
    if c["clip"] == "MAPA":
        fr = MAPA.copy()
        for r in range(3):
            u = (e * .9 + r / 3) % 1
            g = fr.copy()
            cv2.circle(g, PUNTO, int(20 + 130 * u), (255, 255, 255), 6, cv2.LINE_AA)
            fr = cv2.addWeighted(g, 1 - u, fr, u, 0)
        cv2.circle(fr, PUNTO, 17, (0, 212, 255), -1, cv2.LINE_AA)
    else:
        fr = leer(i).copy()
    gancho = c["a"] < GANCHO
    z = 1 + (.16 if gancho else .07) * max(0, 1 - e / .22) ** 2 + .02 * e
    dx = dy = 0
    if gancho and e < .14:
        dx, dy = int(26 * math.sin(e * 140) * (1 - e / .14)), int(18 * math.cos(e * 120) * (1 - e / .14))
    fr = cv2.warpAffine(fr, np.float32([[z, 0, 540 * (1 - z) + dx], [0, z, 960 * (1 - z) + dy]]), (W, H), borderMode=cv2.BORDER_REFLECT)
    if c.get("oscuro"):
        fr = cv2.convertScaleAbs(fr, alpha=1 - c["oscuro"])
    if gancho and c["a"] > 0 and e < .09:
        k = .45 * (1 - e / .09)
        fr = cv2.addWeighted(fr, 1 - k, np.full_like(fr, 255), k, 0)
    return fr


def cuadros():
    sombra = np.ones((H, 1, 1), np.float32)
    for y in range(H):
        sombra[y] = 1 - .28 * max(0, 1 - abs(y - 1360) / 330)
    sombra = np.repeat(np.repeat((sombra * 255).astype(np.uint8), W, 1), 3, 2)
    marcas = {c["clip"]: marca(c["clip"]) for c in CORTES}
    tit, sub, i = capas(), subtitulos(), 0
    for n in range(int(DUR * FPS)):
        t = n / FPS
        while i < len(CORTES) - 1 and t >= CORTES[i]["b"]:
            i += 1
        fr = cv2.multiply(base(i, t), sombra, scale=1 / 255)
        pegar(fr, marcas[CORTES[i]["clip"]])
        for a, b, o in tit:
            if a <= t < b:
                e = (t - a) / .18
                pegar(fr, o, 1 if e >= 1 or t < .01 else 1 + .35 * (1 - e) ** 2)
        for a, b, o in sub:
            if a <= t < b:
                pegar(fr, o)
                break
        yield t, fr


# ---------- audio ----------
def efectos():
    sr = 48000
    x = np.zeros(int((DUR + 1) * sr))
    rng = np.random.default_rng(1)

    def soplo(t, g, d=.28):
        n = int(d * sr)
        q = np.fft.rfftfreq(n, 1 / sr)
        w = np.fft.irfft(np.fft.rfft(rng.standard_normal(n)) * np.exp(-((q - 1400) / 1300) ** 2), n)
        a = max(0, int((t - d * .6) * sr))
        x[a:a + n] += w / abs(w).max() * np.sin(np.pi * np.linspace(0, 1, n)) ** 2 * g

    def golpe(t, g):
        n = int(.7 * sr)
        k = np.arange(n) / sr
        a = int(t * sr)
        x[a:a + n] += np.sin(2 * np.pi * (45 * k + 18 * (1 - np.exp(-k * 14)))) * np.exp(-k * 6) * g

    golpe(0, .3)
    for c in CORTES[1:]:
        if c["a"] < GANCHO:
            soplo(c["a"], .10)
    for t in N.get("golpes", []):
        golpe(t, .28)
    soplo(N["cierre"]["a"], .12)
    w = wave.open("fx.wav", "wb")
    w.setparams((1, 2, sr, 0, "NONE", ""))
    w.writeframes((np.clip(x[:int(DUR * sr)], -1, 1) * 32767).astype("<i2").tobytes())
    w.close()


if __name__ == "__main__":
    bajar()
    if any(c["clip"] == "MAPA" for c in CORTES):
        MAPA, PUNTO = mapa()
    pide = [float(v) for v in sys.argv[3:]] if "--prueba" in sys.argv else None
    if pide:
        vistos = []
        for t, fr in cuadros():
            if len(vistos) < len(pide) and t >= sorted(pide)[len(vistos)]:
                vistos.append(cv2.resize(fr, (216, 384), interpolation=cv2.INTER_AREA))
        while len(vistos) % 9:
            vistos.append(np.zeros((384, 216, 3), np.uint8))
        cv2.imwrite("hoja.jpg", np.vstack([np.hstack(vistos[k:k + 9]) for k in range(0, len(vistos), 9)]), [cv2.IMWRITE_JPEG_QUALITY, 72])
    else:
        p = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "bgr24", "-s", f"{W}x{H}", "-r", str(FPS),
                              "-i", "-", "-c:v", "libx264", "-preset", "veryfast", "-crf", "19", "-pix_fmt", "yuv420p", "mudo.mp4"],
                             stdin=subprocess.PIPE)
        for _, fr in cuadros():
            p.stdin.write(fr.tobytes())
        p.stdin.close()
        if p.wait():
            raise SystemExit("ffmpeg falló")
        efectos()
        subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", "mudo.mp4", "-i", "voz.mp3", "-i", "fx.wav", "-filter_complex",
                        "[1:a]aresample=48000,loudnorm=I=-15:TP=-2:LRA=7,aresample=48000,apad[a];"
                        "[a][2:a]amix=inputs=2:duration=shortest:normalize=0,alimiter=limit=0.8:level=0,pan=stereo|c0=c0|c1=c0[m]",
                        "-map", "0:v", "-map", "[m]", "-c:v", "copy", "-c:a", "aac", "-b:a", "192k", "-t", str(DUR),
                        "-movflags", "+faststart", "final.mp4"], check=True)
        print("listo: final.mp4")
