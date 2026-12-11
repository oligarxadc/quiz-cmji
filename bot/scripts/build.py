"""Generează pagina-arhivă și mailul pentru o ediție.

  py -I scripts/build.py              -> site/index.html (toate edițiile din data/)
  py -I scripts/build.py --mail ID    -> și mail/ID.html (corpul mailului pentru ediția ID)
"""
import html, json, re, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
CFG = json.loads((ROOT / "config.json").read_text(encoding="utf-8"))
SITE = (ROOT / CFG.get("site_dir", "pages")).resolve()
RED = "#c8102e"


def load():
    out = []
    for f in sorted((ROOT / "data").glob("*.json")):
        q = json.loads(f.read_text(encoding="utf-8"))
        m = re.search(r"#\s*(\d+)", q["title"])
        q.setdefault("slug", f"quiz-{m.group(1)}" if m else "q-" + re.sub(r"[^A-Za-z0-9]", "-", q["id"]))
        q.setdefault("key", "cmji-" + q["id"])
        out.append(q)
    out.sort(key=lambda q: q.get("date", ""), reverse=True)
    return out


LUNI = "ianuarie februarie martie aprilie mai iunie iulie august septembrie octombrie noiembrie decembrie".split()


def ro_date(d):
    p = d.split("-")
    return f"{int(p[2])} {LUNI[int(p[1])-1]} {p[0]}" if len(p) == 3 else d


def pts(r, i):
    if r.get("p"):
        return r["p"][i]
    return 4 if r["id"] == "fin" else (2 if i == 3 else 1)


def build_site(qs):
    tpl = (ROOT / "scripts" / "template.html").read_text(encoding="utf-8")
    data = json.dumps(qs, ensure_ascii=False).replace("</", "<\\/")
    (ROOT / "site").mkdir(exist_ok=True)
    page = tpl.replace("/*DATA*/[]", data)
    (ROOT / "site" / "index.html").write_text(page, encoding="utf-8")
    SITE.mkdir(exist_ok=True)
    (SITE / "index.html").write_text(page, encoding="utf-8")


def build_standalone(q):
    """Pagina interactivă doar cu ediția q, fără dependențe de claude.ai: se deschide local în browser."""
    tpl = (ROOT / "scripts" / "template.html").read_text(encoding="utf-8")
    data = json.dumps([q], ensure_ascii=False, separators=(",", ":")).replace("</", "<\\/")
    page = tpl.replace("/*DATA*/[]", data).replace(
        "<title>Quiz-uri CMJI – întrebări și răspunsuri</title>",
        f"<title>{html.escape(q['title'])} – întrebări și răspunsuri</title>")
    out = ROOT / "mail" / f'{q["title"].replace(" ", "_").replace("#", "")}.html'
    (ROOT / "mail").mkdir(exist_ok=True)
    out.write_text(page, encoding="utf-8")
    if CFG.get("output_dir"):
        dest = Path(CFG["output_dir"]) / out.name
        dest.write_text(page, encoding="utf-8")
        return dest
    return out


def build_mail(q):
    """Corpul scurt al mailului; conținutul e în atașamentul generat de build_standalone."""
    e = html.escape
    nq = sum(len(r["q"]) for r in q["rounds"])
    base = CFG["pages_url"]
    link = f'{base}?v={q["id"]}#{q["slug"]}'
    body = f"""<div style="font-family:Segoe UI,Arial,sans-serif;font-size:15px;line-height:1.5;color:#17121a">
<p style="font-size:20px;font-weight:bold;color:{RED};margin:0 0 8px">{e(q["title"])}, întrebări și răspunsuri</p>
<p style="margin:0 0 10px">Live din {e(ro_date(q.get("date","")))}, {nq} de întrebări. <a href="{e(q["url"])}">Video pe YouTube</a></p>
<p style="margin:0 0 14px">Fiecare întrebare are butonul <b>Arată răspunsul</b>. Pagina se deschide în orice browser, și pe telefon, fără niciun cont.</p>
<p style="margin:0 0 6px"><a href="{e(link)}" style="font-size:17px;font-weight:bold;color:{RED}">Deschide întrebările »</a></p>
<p style="margin:0;color:#5e5660;font-size:13px">{e(link)}</p>
</div>"""
    (ROOT / "mail").mkdir(exist_ok=True)
    out = ROOT / "mail" / f'{q["id"]}.html'
    out.write_text(body, encoding="utf-8")
    return out


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    qs = load()
    build_site(qs)
    print(f"site/index.html: {len(qs)} ediții")
    if "--mail" in sys.argv:
        vid = sys.argv[sys.argv.index("--mail") + 1]
        q = next(x for x in qs if x["id"] == vid)
        print(build_mail(q))
        print(build_standalone(q))


if __name__ == "__main__":
    main()
