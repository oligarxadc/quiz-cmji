"""Capturi de ecran cu slide-ul fiecărei întrebări.

    py scripts/images.py ID

Descarcă video-ul la 720p în work/ID/, ia câte un cadru pentru fiecare întrebare
(slide-ul afișat la ~26 s după momentul întrebării, sărind cadrele goale de
tranziție). Le salvează în img/<slug>/ și scrie calea ca al
cincilea element al întrebării în data/ID.json. La final face foaia de verificare
work/ID/imagini.jpg și șterge video-ul.

Rulează fără -I: are nevoie de pachetele instalate cu --user (yt-dlp, imageio-ffmpeg, pillow).
"""
import json, os, re, subprocess, sys
from pathlib import Path
from PIL import Image, ImageDraw
import imageio_ffmpeg

sys.stdout.reconfigure(encoding="utf-8")
ROOT = Path(__file__).resolve().parent.parent
FF = imageio_ffmpeg.get_ffmpeg_exe()
CFG = json.loads((ROOT / "config.json").read_text(encoding="utf-8"))
SITE = (ROOT / CFG.get("site_dir", "pages")).resolve()
OFFSETS = [26, 20, 32, 14]   # secunde după momentul întrebării
THRESH = 6                   # blocuri „de fotografie” necesare


def photo_score(im):
    g = im.convert("L").resize((128, 72))
    px = g.load()
    n = 0
    for by in range(0, 72, 8):
        for bx in range(0, 128, 8):
            dark = sum(1 for y in range(by, by + 8) for x in range(bx, bx + 8) if px[x, y] < 200)
            if dark > 32:
                n += 1
    return n


def is_blank(im):
    g = im.convert("L").resize((64, 36))
    vals = list(g.tobytes())
    return sum(vals) / len(vals) < 70


def grab(video, t, path):
    if not path.exists():
        subprocess.run([FF, "-loglevel", "error", "-ss", str(t), "-i", str(video),
                        "-frames:v", "1", "-q:v", "2", str(path)], check=True)
    return Image.open(path)


def main():
    vid = sys.argv[1]
    dpath = ROOT / "data" / f"{vid}.json"
    d = json.loads(dpath.read_text(encoding="utf-8"))
    m = re.search(r"#\s*(\d+)", d["title"])
    slug = d.get("slug") or (f"quiz-{m.group(1)}" if m else "q-" + re.sub(r"[^A-Za-z0-9]", "-", vid))
    work = ROOT / "work" / vid / "frames"
    work.mkdir(parents=True, exist_ok=True)
    video = ROOT / "work" / vid / "v.mp4"
    if not video.exists():
        subprocess.run([sys.executable, "-m", "yt_dlp", "-q", "--no-warnings",
                        "-f", "bv*[height<=720][ext=mp4]/b[height<=720]",
                        "-o", str(video), d["url"]], check=True)
    out = SITE / "img" / slug
    out.mkdir(parents=True, exist_ok=True)
    chosen = []
    for r in d["rounds"]:
        for i, q in enumerate(r["q"]):
            del q[4:]
            if not q[0]:
                continue
            im = None
            for o in OFFSETS:
                cand = grab(video, q[0] + o, work / f"{r['id']}-{i+1}-{o}.jpg")
                if not is_blank(cand):
                    im = cand
                    break
            if im is None:
                continue
            name = f"{r['id']}-{i+1}.jpg"
            im = im.convert("RGB")
            im.thumbnail((960, 540))
            im.save(out / name, quality=78, optimize=True)
            while len(q) < 4:
                q.append("")
            q.append(f"img/{slug}/{name}")
            chosen.append((f"{r['t'].split(' · ')[0]}, întrebarea {i+1}", out / name))
    dpath.write_text(json.dumps(d, ensure_ascii=False, indent=1), encoding="utf-8")
    # foaia de verificare
    if chosen:
        cols = 4
        rows = (len(chosen) + cols - 1) // cols
        sheet = Image.new("RGB", (cols * 400, rows * 250), "white")
        dr = ImageDraw.Draw(sheet)
        for k, (label, p) in enumerate(chosen):
            x, y = k % cols * 400, k // cols * 250
            sheet.paste(Image.open(p).resize((384, 216)), (x + 8, y + 26))
            dr.text((x + 8, y + 6), label.replace("ă", "a").replace("Î", "I").replace("î", "i"), fill="black")
        sheet.save(ROOT / "work" / vid / "imagini.jpg", quality=80)
    try:
        video.unlink()
    except OSError:
        pass
    print(f"{len(chosen)} capturi în img/{slug}/; verificare: work/{vid}/imagini.jpg")


if __name__ == "__main__":
    main()
