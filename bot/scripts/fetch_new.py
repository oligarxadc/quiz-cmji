"""Găsește live-urile noi de pe canal și le descarcă subtitrarea.

Pentru fiecare live care nu are încă data/<id>.json și nu e în ignored.json,
scrie work/<id>/transcript.txt și work/<id>/meta.json.
La final afișează ca JSON lista live-urilor gata de procesat.

Rulare:  py -I scripts/fetch_new.py
"""
import json, subprocess, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
CHANNEL = "https://www.youtube.com/@cmji/streams"
DATA, WORK = ROOT / "data", ROOT / "work"
IGNORED = ROOT / "ignored.json"


def ytdlp(*args):
    r = subprocess.run([sys.executable, "-m", "yt_dlp", *args],
                       capture_output=True, text=True, encoding="utf-8", errors="replace")
    return r.stdout


def to_text(json3, out):
    d = json.loads(json3.read_text(encoding="utf-8"))
    lines, buf, start = [], [], None
    for e in d.get("events", []):
        segs = e.get("segs")
        if not segs:
            continue
        t = "".join(s.get("utf8", "") for s in segs).replace("\n", " ").strip()
        if not t:
            continue
        ms = e["tStartMs"]
        if start is None:
            start = ms
        buf.append(t)
        if ms - start > 30000:
            lines.append((start, buf)); buf, start = [], None
    if buf:
        lines.append((start, buf))
    with out.open("w", encoding="utf-8") as f:
        for ms, b in lines:
            s = ms // 1000
            f.write(f"[{s//3600}:{s%3600//60:02d}:{s%60:02d}] {' '.join(b)}\n")


def main():
    sys.stdout.reconfigure(encoding="utf-8"); sys.stderr.reconfigure(encoding="utf-8")
    ignored = set(json.loads(IGNORED.read_text(encoding="utf-8"))) if IGNORED.exists() else set()
    listing = ytdlp("--flat-playlist", "--playlist-end", "10",
                    "--print", "%(id)s\t%(title)s\t%(live_status)s", CHANNEL)
    ready = []
    for line in listing.splitlines():
        parts = line.split("\t")
        if len(parts) != 3:
            continue
        vid, title, status = parts
        if status != "was_live" or vid in ignored or (DATA / f"{vid}.json").exists():
            continue
        w = WORK / vid
        w.mkdir(parents=True, exist_ok=True)
        url = f"https://www.youtube.com/watch?v={vid}"
        info = ytdlp("--skip-download", "--no-simulate", "--write-auto-subs", "--write-subs",
                     "--sub-langs", ".*-orig,ro,en", "--sub-format", "json3",
                     "--print", "%(release_date,upload_date)s",
                     "-o", str(w / "v"), url).strip().splitlines()
        subs = sorted(w.glob("v.*-orig.json3")) or sorted(w.glob("v.*.json3"))
        if not subs:
            print(f"# {vid}: subtitrarea nu e încă disponibilă, reîncerc data viitoare", file=sys.stderr)
            continue
        to_text(subs[0], w / "transcript.txt")
        d = info[-1] if info else ""
        meta = {"id": vid, "title": title, "url": url,
                "date": f"{d[:4]}-{d[4:6]}-{d[6:8]}" if len(d) == 8 else ""}
        (w / "meta.json").write_text(json.dumps(meta, ensure_ascii=False, indent=1), encoding="utf-8")
        ready.append(meta)
    print(json.dumps(ready, ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main()
