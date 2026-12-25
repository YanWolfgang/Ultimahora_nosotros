"""Clips con licencia libre en Wikimedia Commons.

  python3 buscar_clips.py buscar "Strait of Hormuz" "oil tanker"      -> lista con licencia, autor y fecha
  python3 buscar_clips.py ver a="Titulo 1.webm" b="Titulo 2.webm"     -> los baja a clips/ y arma clips/hoja.jpg (10 cuadros por clip)
"""
import json, os, re, subprocess, sys, urllib.parse, urllib.request

UA = "NOSOTROS-fotos/1.0 (https://github.com/YanWolfgang; noticias)"
OK = re.compile(r"public domain|^pd|cc0|cc by(-sa)? [0-9]", re.I)


def api(**k):
    q = urllib.parse.urlencode({"action": "query", "format": "json", "prop": "imageinfo", "iiprop": "url|size|extmetadata", **k})
    r = urllib.request.Request("https://commons.wikimedia.org/w/api.php?" + q, headers={"User-Agent": UA})
    return json.load(urllib.request.urlopen(r, timeout=30)).get("query", {}).get("pages", {}).values()


def dato(i, k, n=60):
    return re.sub("<[^>]+>", "", i["extmetadata"].get(k, {}).get("value", "")).strip()[:n]


if sys.argv[1] == "buscar":
    vistos = set()
    for q in sys.argv[2:]:
        print("##", q)
        for p in api(generator="search", gsrsearch=q + " filetype:video", gsrnamespace=6, gsrlimit=10):
            i = p["imageinfo"][0]
            if p["title"] in vistos or not OK.search(dato(i, "LicenseShortName")) or i["height"] < 480 or i["size"] > 150e6:
                continue
            vistos.add(p["title"])
            print(p["title"][5:], "|", i["width"], "x", i["height"], round(i.get("duration", 0)), "s |", dato(i, "LicenseShortName"), "|",
                  dato(i, "Artist"), "|", dato(i, "DateTimeOriginal", 20))
else:
    os.makedirs("clips", exist_ok=True)
    tiras = []
    for a in sys.argv[2:]:
        k, t = a.split("=", 1)
        i = next(iter(api(titles="File:" + t)))["imageinfo"][0]
        print(k, "|", dato(i, "LicenseShortName"), "|", dato(i, "Artist"), "|", dato(i, "ImageDescription", 400))
        subprocess.run(["curl", "-sfL", "-A", UA, "-o", f"clips/{k}.v", i["url"]], check=True)
        d = float(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", f"clips/{k}.v"],
                                 capture_output=True, text=True).stdout or 1)
        print(f"   dura {d:.0f} s; cada cuadro de la hoja avanza {d / 10:.1f} s")
        subprocess.run(["ffmpeg", "-y", "-loglevel", "quiet", "-i", f"clips/{k}.v", "-vf", f"fps={10 / d * 1.02},scale=180:102,tile=10x1",
                        "-frames:v", "1", f"clips/{k}.png"], check=True)
        tiras.append(f"clips/{k}.png")
    subprocess.run(["convert", *tiras, "-append", "-quality", "70", "clips/hoja.jpg"], check=True)
