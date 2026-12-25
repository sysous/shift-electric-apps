#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Markdown → 인쇄용 PDF (통독·기도 다이어리 사용 설명서 스타일).

사용: python3 make-manual-pdf.py <입력.md> <출력.pdf> [--title "표지 제목"] [--sub "부제"] [--icon PNG] [--version 1.0.0] [--date 2026-12-21]

· PyPI 마크다운 라이브러리 없이 이 저장소 문서에 쓰인 문법(제목·표·목록·인용·이미지·코드·굵게·링크)만 처리합니다.
· 헤드리스 크로미움의 print-to-PDF 를 쓰므로 한국어 폰트가 시스템 폰트로 임베드됩니다.
· 제작자 표기 없이 ‘통독·기도 다이어리’ 브랜드만 사용합니다.
"""
import base64
import html
import os
import re
import sys

from playwright.sync_api import sync_playwright

CSS = """
@page { size: A4; margin: 17mm 16mm 16mm; }
*{box-sizing:border-box}
body{
  font-family:"Pretendard","Noto Sans KR","Noto Sans CJK KR",-apple-system,sans-serif;
  color:#1d2a2f; font-size:10.4pt; line-height:1.72; margin:0; word-break:keep-all;
}
a{color:#2d4a7c; text-decoration:none}
h1{font-family:"Noto Sans KR","Noto Sans CJK KR",sans-serif; font-weight:800; font-size:20pt; letter-spacing:-.03em; color:#16264a; margin:0 0 10px; page-break-before:always; padding-top:4mm;}
h1:first-of-type{page-break-before:avoid}
h2,h3{page-break-after:avoid; break-after:avoid}
h2{font-family:"Noto Sans KR","Noto Sans CJK KR",sans-serif; font-weight:800; font-size:14pt; letter-spacing:-.02em; color:#2d4a7c; margin:20px 0 8px; padding-bottom:5px; border-bottom:1.5px solid #d7def0;}
h3{font-size:11.6pt; margin:16px 0 6px; color:#16264a}
h4{font-size:10.6pt; margin:12px 0 4px}
p{margin:6px 0}
strong{font-weight:700; color:#1d2a2f}
ul,ol{margin:6px 0 8px; padding-left:20px}
li{margin:3px 0}
code{font-family:"SF Mono",Menlo,monospace; font-size:9.2pt; background:#e9eef8; padding:1px 4px; border-radius:4px; color:#2d4a7c}
pre{background:#16264a; color:#f3f1ea; padding:12px 14px; border-radius:8px; font-size:8.8pt; line-height:1.6; overflow:auto; page-break-inside:avoid}
pre code{background:none; color:inherit; padding:0}
blockquote{margin:10px 0; padding:9px 13px; background:#eef2fb; border-left:3px solid #d6a03e; color:#3e4b62; border-radius:0 8px 8px 0; page-break-inside:avoid}
blockquote p{margin:0}
table{width:100%; border-collapse:collapse; margin:10px 0 14px; font-size:9.4pt}
thead{display:table-header-group}
tr{page-break-inside:avoid; break-inside:avoid}
th{background:#e9eef8; text-align:left; font-weight:700; color:#16264a; padding:7px 9px; border:1px solid #d7def0}
td{padding:7px 9px; border:1px solid #e3e8f3; vertical-align:top}
tr:nth-child(even) td{background:#f8faff}
img{max-width:100%; max-height:116mm; width:auto; display:block; margin-left:auto; margin-right:auto; border-radius:10px; border:1px solid #d7def0; box-shadow:0 6px 18px -12px rgba(0,0,0,.35); margin:8px auto 4px}
figure{margin:8px 0 14px; text-align:center; page-break-inside:avoid; break-inside:avoid}
figure img{page-break-inside:avoid; break-inside:avoid}
figcaption{font-size:8.8pt; color:#5b6980; margin-top:4px}
hr{border:0; border-top:1px solid #e3e8f3; margin:18px 0}
.toc{background:#eef2fb; border:1px solid #d7def0; border-radius:12px; padding:14px 18px; margin:12px 0 6px}
.toc ol{margin:4px 0; padding-left:18px}
.note{font-size:9pt}
"""

COVER = """
<div style="height:255mm; display:flex; flex-direction:column; page-break-after:always;">
  <div style="height:46mm; background:linear-gradient(150deg,#4a78bd 0%,#2d4a7c 55%,#16264a 100%); border-radius:6px; padding:12mm 10mm; color:#f7f8fc; position:relative;">
    <div style="font-size:8.6pt; letter-spacing:.24em; color:#c9d8f5; font-weight:700;">BIBLE JOURNAL · USER MANUAL</div>
    <div style="font-family:'Noto Sans KR','Noto Sans CJK KR',sans-serif; font-size:21pt; font-weight:700; margin-top:4mm; letter-spacing:-.02em;">통독·기도 다이어리</div>
    <div style="font-size:10pt; color:#c5d2ea; margin-top:2mm;">성경 66권 1,189장 통독표 · 중보기도와 응답 기록 · 진도 통계</div>
  </div>
  <div style="margin-top:18mm;">
    <img src="__ICON__" style="width:30mm; height:30mm; border-radius:8mm; border:0; margin:0; box-shadow:0 14px 30px -16px rgba(18,35,61,.6);">
  </div>
  <div style="margin-top:12mm; font-size:9.2pt; letter-spacing:.18em; color:#2d4a7c; font-weight:700;">USER GUIDE</div>
  <div style="font-size:34pt; font-weight:800; letter-spacing:-.045em; color:#16264a; margin-top:3mm; line-height:1.15; font-family:'Noto Sans KR','Noto Sans CJK KR',sans-serif;">__TITLE__</div>
  <div style="font-size:14pt; color:#4b5870; margin-top:6mm; font-weight:600;">__SUB__</div>
  <div style="margin-top:11mm; font-size:10pt; color:#5b6980; line-height:2;">
    버전 __VERSION__ · __DATE__<br>
    오프라인 동작 · 광고 없음 · 회원가입 없음 · 기록은 내 폰에만<br>
    문의 speed0447@naver.com
  </div>
  <div style="margin-top:auto; font-size:8.8pt; color:#7d8aa0; line-height:1.7; border-top:1px solid #d7def0; padding-top:6mm;">
    이 설명서는 ‘통독·기도 다이어리’ 앱 v__VERSION__의 실제 동작을 기준으로 작성했습니다.<br>
    성경 본문은 수록하지 않으며, 책 이름·장 수와 사용자가 체크한 통독 기록만 담습니다.
  </div>
</div>
"""


def inline(t):
    t = html.escape(t, quote=False)
    t = re.sub(r"`([^`]+)`", lambda m: "<code>%s</code>" % m.group(1), t)
    t = re.sub(r"\*\*([^*]+)\*\*", r"<strong>\1</strong>", t)
    t = re.sub(r"(?<![*\w])\*([^*\n]+)\*(?![*\w])", r"<em>\1</em>", t)
    t = re.sub(r"!\[([^\]]*)\]\(([^)]+)\)", r'<img alt="\1" src="\2">', t)
    t = re.sub(r"\[([^\]]+)\]\((https?://[^)]+)\)", r'<a href="\2">\1</a>', t)
    return t


def md_to_html(md, base_dir, cover_html):
    lines = md.split("\n")
    out = []
    i = 0
    in_code = False
    code_buf = []

    while i < len(lines):
        line = lines[i]
        stripped = line.strip()

        if stripped.startswith("```"):
            if in_code:
                out.append("<pre><code>%s</code></pre>" % html.escape("\n".join(code_buf)))
                code_buf = []
                in_code = False
            else:
                in_code = True
            i += 1
            continue
        if in_code:
            code_buf.append(line)
            i += 1
            continue

        if not stripped:
            i += 1
            continue

        # 표
        if stripped.startswith("|") and i + 1 < len(lines) and re.match(r"^\|[\s:|-]+\|?\s*$", lines[i + 1].strip()):
            header = [c.strip() for c in stripped.strip("|").split("|")]
            rows = []
            j = i + 2
            while j < len(lines) and lines[j].strip().startswith("|"):
                rows.append([c.strip() for c in lines[j].strip().strip("|").split("|")])
                j += 1
            th = "".join("<th>%s</th>" % inline(c) for c in header)
            trs = "".join("<tr>%s</tr>" % "".join("<td>%s</td>" % inline(c) for c in r) for r in rows)
            out.append("<table><thead><tr>%s</tr></thead><tbody>%s</tbody></table>" % (th, trs))
            i = j
            continue

        m = re.match(r"^(#{1,4})\s+(.*)$", stripped)
        if m:
            level = len(m.group(1))
            text = inline(m.group(2))
            out.append("<h%d>%s</h%d>" % (level, text, level))
            i += 1
            continue

        if re.match(r"^-{3,}$", stripped):
            # 다음 내용이 바로 장 제목(h1)이면 구분선을 생략해 빈 페이지가 생기지 않게 한다.
            j = i + 1
            while j < len(lines) and not lines[j].strip():
                j += 1
            if not (j < len(lines) and lines[j].strip().startswith('# ')):
                out.append("<hr>")
            i += 1
            continue

        if stripped.startswith(">"):
            buf = []
            while i < len(lines) and lines[i].strip().startswith(">"):
                buf.append(lines[i].strip().lstrip(">").strip())
                i += 1
            out.append("<blockquote><p>%s</p></blockquote>" % inline(" ".join(buf)))
            continue

        if re.match(r"^!\[[^\]]*\]\([^)]+\)$", stripped):
            m = re.match(r"^!\[([^\]]*)\]\(([^)]+)\)$", stripped)
            alt, src = m.group(1), m.group(2)
            if not src.startswith("http"):
                path = os.path.normpath(os.path.join(base_dir, src))
                with open(path, "rb") as f:
                    src = "data:image/png;base64," + base64.b64encode(f.read()).decode()
            out.append('<figure><img src="%s" alt="%s"><figcaption>%s</figcaption></figure>' %
                       (src, html.escape(alt), html.escape(alt)))
            i += 1
            continue

        if re.match(r"^[-*]\s+", stripped):
            buf = []
            while i < len(lines) and re.match(r"^[-*]\s+", lines[i].strip()):
                buf.append("<li>%s</li>" % inline(re.sub(r"^[-*]\s+", "", lines[i].strip())))
                i += 1
            out.append("<ul>%s</ul>" % "".join(buf))
            continue

        if re.match(r"^\d+\.\s+", stripped):
            buf = []
            while i < len(lines) and re.match(r"^\d+\.\s+", lines[i].strip()):
                buf.append("<li>%s</li>" % inline(re.sub(r"^\d+\.\s+", "", lines[i].strip())))
                i += 1
            out.append("<ol>%s</ol>" % "".join(buf))
            continue

        # 문단
        buf = []
        while i < len(lines) and lines[i].strip() and not re.match(
                r"^(#{1,4}\s|[-*]\s|\d+\.\s|\||>|```|-{3,}$|!\[)", lines[i].strip()):
            buf.append(lines[i].strip())
            i += 1
        if buf:
            out.append("<p>%s</p>" % inline(" ".join(buf)))
        else:
            i += 1

    body = "\n".join(out)
    return ("<!DOCTYPE html><html lang='ko'><head><meta charset='utf-8'><style>%s</style></head><body>%s%s</body></html>"
            % (CSS, cover_html, body))


def main():
    if len(sys.argv) < 3:
        print("usage: make-manual-pdf.py <in.md> <out.pdf> [--title T] [--sub S] [--icon P] [--version V] [--date D]")
        sys.exit(2)
    md_path, out_path = sys.argv[1], sys.argv[2]
    args = sys.argv[3:]

    def opt(name, default=""):
        if name in args:
            return args[args.index(name) + 1]
        return default

    title = opt("--title", "사용 설명서")
    sub = opt("--sub", "")
    icon = opt("--icon", "")
    version = opt("--version", "1.0.0")
    date = opt("--date", "2026-12-25")

    with open(md_path, encoding="utf-8") as f:
        md = f.read()

    icon_src = ""
    if icon and os.path.exists(icon):
        with open(icon, "rb") as f:
            icon_src = "data:image/png;base64," + base64.b64encode(f.read()).decode()
    cover = COVER.replace("__ICON__", icon_src).replace("__TITLE__", html.escape(title)) \
                 .replace("__SUB__", html.escape(sub)).replace("__VERSION__", version).replace("__DATE__", date)

    html_doc = md_to_html(md, os.path.dirname(os.path.abspath(md_path)), cover)
    tmp = os.path.join(os.path.dirname(os.path.abspath(out_path)), "_manual_tmp.html")
    with open(tmp, "w", encoding="utf-8") as f:
        f.write(html_doc)

    with sync_playwright() as p:
        exe = os.environ.get("PW_CHROMIUM_EXEC")
        browser = p.chromium.launch(executable_path=exe) if exe else p.chromium.launch()
        page = browser.new_page()
        page.goto("file://" + os.path.abspath(tmp), wait_until="load")
        page.wait_for_timeout(600)
        page.pdf(path=out_path, format="A4", print_background=True,
                 display_header_footer=True,
                 header_template="<div style='width:100%;font-size:7.5pt;color:#7d8aa0;"
                                 "font-family:sans-serif;padding:0 16mm;display:flex;justify-content:space-between;'>"
                                 "<span>통독·기도 다이어리 · 사용 설명서 v" + version + "</span><span>BIBLE JOURNAL</span></div>",
                 footer_template="<div style='width:100%;font-size:7.5pt;color:#7d8aa0;font-family:sans-serif;"
                                 "padding:0 16mm;text-align:right;'><span class='pageNumber'></span> / <span class='totalPages'></span></div>",
                 margin={"top": "18mm", "bottom": "16mm", "left": "16mm", "right": "16mm"})
        browser.close()

    os.remove(tmp)
    print("PDF:", out_path, os.path.getsize(out_path), "bytes")


if __name__ == "__main__":
    main()
