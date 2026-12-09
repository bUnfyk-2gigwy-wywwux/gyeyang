#!/usr/bin/env python3
"""건물노트 요약 페이지를 저장소에 넣고 목록·llms.txt·sitemap.xml을 다시 만든다.

사용:
  python3 tools/add_note.py ~/Downloads/2026-12-10-slug.html https://blog.naver.com/아이디/글번호
  python3 tools/add_note.py --rebuild          # 목록·llms.txt·sitemap만 다시 만들기
"""
import html, json, re, shutil, sys
from pathlib import Path

BASE = "https://bunfyk-2gigwy-wywwux.github.io/gyeyang/"
ROOT = Path(__file__).resolve().parent.parent
NOTES = ROOT / "notes"
NAME_RE = re.compile(r"^\d{4}-\d{2}-\d{2}-[a-z0-9-]+\.html$")


def meta(path):
    t = path.read_text(encoding="utf-8")
    m = re.search(r'<script type="application/ld\+json">(.*?)</script>', t, re.S)
    d = json.loads(m.group(1)) if m else {}
    return {
        "file": path.name,
        "title": d.get("headline", path.stem),
        "desc": d.get("description", ""),
        "date": d.get("datePublished", path.name[:10]),
        "mod": d.get("dateModified", path.name[:10]),
        "naver": d.get("isBasedOn", ""),
    }


def add(src, naver):
    src = Path(src).expanduser()
    if not NAME_RE.match(src.name):
        sys.exit(f"파일 이름 형식이 아님: {src.name} (예: 2026-12-10-slug.html)")
    t = src.read_text(encoding="utf-8")
    if "{{NAVER_URL}}" in t:
        if not naver or not naver.startswith("https://blog.naver.com/"):
            sys.exit("네이버 원문 주소(https://blog.naver.com/...)를 두 번째 인자로 넣어 주세요.")
        t = t.replace("{{NAVER_URL}}", naver)
    NOTES.mkdir(exist_ok=True)
    (NOTES / src.name).write_text(t, encoding="utf-8")
    print("추가:", "notes/" + src.name)


def rebuild():
    items = sorted((meta(p) for p in NOTES.glob("*.html") if NAME_RE.match(p.name)),
                   key=lambda x: x["date"], reverse=True)
    e = html.escape
    lis = "\n".join(
        f'<li><a href="{e(i["file"])}">{e(i["title"])}</a><span>{e(i["date"])}</span><p>{e(i["desc"])}</p></li>'
        for i in items)
    (NOTES / "index.html").write_text(f"""<!DOCTYPE html>
<html lang="ko"><head><meta charset="UTF-8"><meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>암서의 건물노트 | 계양부동산</title>
<meta name="description" content="인천 계양·부평·부천 상가·건물의 거래와 관리를 다루는 공인중개사의 글 요약 목록입니다. 각 글은 네이버 블로그 원문으로 이어집니다.">
<link rel="canonical" href="{BASE}notes/">
<style>
*{{box-sizing:border-box;margin:0;padding:0}}
:root{{--navy:#152238;--gold:#8a6d36;--line:rgba(184,151,90,.35);--cream:#faf7f2;--sub:#555;--text:#1a1a1a}}
@media (prefers-color-scheme:dark){{:root{{--navy:#e9e2d2;--gold:#d4b07a;--cream:#14191f;--sub:#a9a39a;--text:#ece8e0}}}}
body{{font-family:'Apple SD Gothic Neo','Noto Sans KR',sans-serif;background:var(--cream);color:var(--text);line-height:1.7}}
main{{max-width:720px;margin:0 auto;padding:32px 18px 64px}}
a{{color:var(--gold)}} h1{{font-size:26px;color:var(--navy);margin:12px 0 6px}}
.lead{{color:var(--sub);margin-bottom:24px}} ul{{list-style:none}}
li{{padding:16px 0;border-bottom:1px solid var(--line)}} li a{{font-size:18px;font-weight:600;text-decoration:none}}
li span{{display:block;font-size:13px;color:var(--sub)}} li p{{font-size:15px;color:var(--sub);margin-top:4px}}
</style></head><body><main>
<a href="../">계양부동산</a>
<h1>암서의 건물노트</h1>
<p class="lead">계양에서 20년, 상가·건물 중개와 관리를 하는 공인중개사의 글 요약입니다. 원문은 네이버 블로그에 있습니다.</p>
<ul>
{lis}
</ul></main></body></html>
""", encoding="utf-8")

    # llms.txt: 기존 내용(사무소 정보 등)은 그대로 두고 '## 암서의 건물노트' 절만 다시 쓴다.
    head = "## 암서의 건물노트 (글 요약, 원문은 네이버 블로그)"
    sec = [head] + [f"- [{i['title']}]({BASE}notes/{i['file']}): {i['desc']}" for i in items]
    lp = ROOT / "llms.txt"
    old = lp.read_text(encoding="utf-8").rstrip("\n").split("\n") if lp.exists() else ["# 계양부동산 (계양공인중개사사무소)"]
    s = next((k for k, l in enumerate(old) if l.startswith("## 암서의 건물노트")), None)
    if s is None:
        out = old + [""] + sec
    else:
        e = next((k for k in range(s + 1, len(old)) if old[k].startswith("## ")), len(old))
        rest = old[e:]
        out = old[:s] + sec + ([""] + rest if rest else [])
    lp.write_text("\n".join(out) + "\n", encoding="utf-8")

    urls = [(BASE, max([i["mod"] for i in items] + ["2026-11-29"])), (BASE + "notes/", items[0]["mod"] if items else "2026-11-29")]
    urls += [(BASE + "notes/" + i["file"], i["mod"]) for i in items]
    body = "\n".join(f"  <url>\n    <loc>{u}</loc>\n    <lastmod>{d}</lastmod>\n  </url>" for u, d in urls)
    (ROOT / "sitemap.xml").write_text(
        '<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'
        + body + "\n</urlset>\n", encoding="utf-8")

    missing = [i["file"] for i in items if "{{NAVER_URL}}" in i["naver"]]
    print(f"목록·llms.txt·sitemap 갱신: 글 {len(items)}개")
    if missing:
        print("원문 주소가 비어 있는 글:", ", ".join(missing))


if __name__ == "__main__":
    a = sys.argv[1:]
    if not a:
        sys.exit(__doc__)
    if a[0] != "--rebuild":
        add(a[0], a[1] if len(a) > 1 else "")
    rebuild()
