#!/usr/bin/env python3
"""Builds the website copy of the tutorial from the one inside the app, so the two never drift apart.

    scripts/make_web_tutorial.py [OUT.html]
    (default: ~/Documents/GitHub/paul-h-kim-site/public/tools/flow-bench-tutorial.html)

The text comes from flowbench/web/guide.html. The diagrams are drawn by the same code the app uses (the FIGS
table in flowbench/web/app.js), run once here with Node and written into the page as plain SVG, so the web
page needs no script. Links that only work inside the app ("go to the Gating tab", "open the example") become
plain words. Needs Node (any recent version) on the PATH or in ~/.local/node/bin.
"""
import html
import json
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent
WEB = HERE / "flowbench" / "web"
OUT = Path(sys.argv[1]) if len(sys.argv) > 1 else Path.home() / "Documents/GitHub/paul-h-kim-site/public/tools/flow-bench-tutorial.html"
VERSION = re.search(r'__version__ = "(.*?)"', (HERE / "flowbench" / "__init__.py").read_text()).group(1)
URL = "https://paul-h-kim.com/tools/flow-bench-tutorial"
TITLE = "How to analyse flow cytometry data: a step-by-step tutorial for beginners"
DESC = ("A plain-language tutorial by Paul H. Kim: from raw FCS files to gates, a graph and a table. Controls, the scatter, "
        "singlet and live gates, compensation, scales, where to put a positive gate, which number to report and how to compare groups, "
        "with a diagram and the reason for each step.")


def figures() -> dict:
    node = shutil.which("node") or str(Path.home() / ".local/node/bin/node")
    if not os.path.exists(node):
        sys.exit("Node was not found. Install it, or put it on the PATH, then run this again.")
    js = (WEB / "app.js").read_text(encoding="utf-8")
    a, b = js.index("let GUIDE = null;"), js.index("async function renderGuide")
    code = js[a:b] + "\nreturn Object.fromEntries(Object.entries(FIGS).map(([k, f]) => [k, f()]));"
    r = subprocess.run([node, "-e", "process.stdout.write(JSON.stringify(new Function(require('fs').readFileSync(0, 'utf8'))()))"],
                       input=code, capture_output=True, text=True)
    if r.returncode != 0:
        sys.exit("The diagrams could not be drawn:\n" + r.stderr)
    return json.loads(r.stdout)


def body() -> tuple:
    g = (WEB / "guide.html").read_text(encoding="utf-8")
    art = g[g.index("<article>") + len("<article>"):g.index("</article>")]
    figs = figures()

    def fill(m):
        name = m.group(2)
        if name not in figs:
            sys.exit(f"No drawing code for the diagram “{name}”.")
        return f"<svg{m.group(1)}{m.group(3)}>{figs[name]}</svg>"
    art, n = re.subn(r'<svg( data-fig="([a-z]+)")([^>]*)></svg>', fill, art)
    if n != len(set(re.findall(r'data-fig="([a-z]+)"', g))):
        sys.exit("Some diagrams were not filled in.")
    # links that only work inside the app
    swaps = [
        ('In a hurry? <button class="lk" data-ex="fuchi">Open the example data</button> and follow',
         "In a hurry? In Flow Bench, open the example data (the Home tab, then <b>Examples</b>) and follow"),
        ('<li><button class="lk" data-ex="fuchi">Open the example</button>. Look at the Data tab',
         "<li>On the Home tab press <b>Examples</b> and choose <b>Cell-cycle reporter (FuChi)</b>. Look at the Data tab"),
    ]
    for old, new in swaps:
        if art.count(old) != 1:
            sys.exit("The tutorial text changed: update the replacements in scripts/make_web_tutorial.py.\n  " + old)
        art = art.replace(old, new)
    art = re.sub(r'<button class="lk" data-go="[A-Za-z]+">(.*?)</button>', r"<b>\1</b>", art)
    if "data-go" in art or "data-ex" in art or "<button" in art:
        sys.exit("An in-app link is left in the web page.")
    toc = re.findall(r'<section id="(g-[a-z]+)"><h2>(.*?)</h2>', art)
    return art, toc


def main() -> None:
    art, toc = body()
    links = "\n".join(f'        <a href="#{i}">{t}</a>' for i, t in toc)
    page = f"""<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>{html.escape(TITLE)} | Flow Bench</title>
  <meta name="description" content="{html.escape(DESC)}">
  <link rel="canonical" href="{URL}">
  <meta property="og:type" content="article">
  <meta property="og:site_name" content="Paul H. Kim">
  <meta property="og:title" content="{html.escape(TITLE)}">
  <meta property="og:description" content="{html.escape(DESC)}">
  <meta property="og:url" content="{URL}">
  <meta property="og:image" content="https://paul-h-kim.com/images/tools/flow-bench.jpg">
  <meta name="twitter:card" content="summary_large_image">
  <link rel="icon" href="/favicon.ico" sizes="any">
  <link rel="icon" href="/icon.svg" type="image/svg+xml">
  <link rel="apple-touch-icon" href="/apple-touch-icon.png">
  <style>
    :root {{ color-scheme: dark; --bg: #071114; --panel: #102229; --text: #f4fbf8; --muted: #9ab0b3; --accent: #2dd4bf; --line: rgba(173,224,226,.2);
      --paper: #fdfdfb; --ink: #1c1c1e; --dim: #5b6168; --rule: #d9dcdf; --link: #0a5fc4; --soft: #e8f1fc; }}
    * {{ box-sizing: border-box; }}
    html {{ scroll-behavior: smooth; }}
    body {{ margin: 0; font-family: Inter, ui-sans-serif, system-ui, -apple-system, BlinkMacSystemFont, "Segoe UI", sans-serif; background: radial-gradient(circle at top right, rgba(45,212,191,.24), transparent 34%), var(--bg); color: var(--text); }}
    header.top {{ position: sticky; top: 0; z-index: 10; display: flex; flex-wrap: wrap; align-items: center; justify-content: space-between; gap: 14px; padding: 16px clamp(16px, 5vw, 56px); border-bottom: 1px solid var(--line); background: rgba(7,17,20,.9); backdrop-filter: blur(16px); }}
    .kicker {{ margin: 0 0 6px; color: var(--accent); font: 800 .72rem/1 ui-monospace, SFMono-Regular, Menlo, monospace; letter-spacing: .12em; text-transform: uppercase; }}
    header.top h1 {{ margin: 0; font: 500 clamp(1.5rem, 3vw, 2.3rem)/1.05 Georgia, serif; letter-spacing: -.03em; }}
    .acts {{ display: flex; gap: 10px; flex-wrap: wrap; }}
    .back {{ display: inline-flex; align-items: center; gap: 8px; padding: 10px 14px; border: 1px solid var(--line); border-radius: 999px; color: var(--text); text-decoration: none; background: rgba(255,255,255,.06); font-weight: 800; font-size: .86rem; }}
    .back.go {{ background: var(--accent); color: #05201c; border-color: transparent; }}
    .wrap {{ display: grid; grid-template-columns: 230px minmax(0, 820px); gap: 26px; justify-content: center; align-items: start; width: min(1120px, calc(100% - 28px)); margin: 26px auto 60px; }}
    nav.toc {{ position: sticky; top: 96px; border: 1px solid var(--line); border-radius: 16px; background: rgba(16,34,41,.82); padding: 14px 10px; max-height: calc(100vh - 120px); overflow: auto; }}
    nav.toc h5 {{ margin: 0 8px 8px; color: var(--accent); font: 800 .7rem/1 ui-monospace, SFMono-Regular, Menlo, monospace; letter-spacing: .12em; text-transform: uppercase; }}
    nav.toc a {{ display: block; padding: 5px 8px; border-radius: 8px; color: var(--text); text-decoration: none; font-size: .82rem; line-height: 1.3; }}
    nav.toc a:hover {{ background: rgba(255,255,255,.08); }}
    article {{ background: var(--paper); color: var(--ink); border-radius: 18px; box-shadow: 0 22px 60px rgba(0,0,0,.32); padding: clamp(18px, 3.4vw, 36px); font-size: 1rem; line-height: 1.62; min-width: 0; }}
    article a {{ color: var(--link); }}
    .ghead h1 {{ font: 500 clamp(1.7rem, 3.2vw, 2.3rem)/1.12 Georgia, serif; letter-spacing: -.02em; margin: 0 0 10px; }}
    .lead {{ font-size: 1.08rem; color: var(--dim); margin: 0 0 14px; }}
    .strip {{ display: flex; flex-wrap: wrap; gap: 6px; margin: 0 0 12px; }}
    .strip span {{ font-size: .78rem; padding: 3px 10px; border-radius: 999px; background: var(--soft); color: var(--link); font-weight: 700; }}
    .app {{ border: 1px solid var(--rule); border-radius: 12px; padding: 10px 14px; margin: 14px 0 0; font-size: .92rem; background: #fff; }}
    article h2 {{ font: 600 1.28rem/1.25 Georgia, serif; margin: 32px 0 8px; padding-top: 20px; border-top: 1px solid var(--rule); scroll-margin-top: 96px; }}
    article section {{ scroll-margin-top: 96px; }}
    article p {{ margin: 0 0 11px; }}
    .small {{ font-size: .88rem; color: var(--dim); }}
    .why {{ background: var(--soft); border-radius: 12px; padding: 10px 14px; margin: 12px 0; font-size: .95rem; }}
    .do {{ border: 1px solid var(--rule); border-radius: 12px; padding: 10px 14px 4px; margin: 12px 0; background: #fff; }}
    .do ol {{ margin: 6px 0 8px; padding-left: 20px; }}
    .do li {{ margin: 0 0 5px; }}
    .fig {{ margin: 12px 0; background: #fff; border: 1px solid var(--rule); border-radius: 12px; padding: 8px 10px 0; }}
    .fig svg {{ display: block; margin: 0 auto; height: 215px; max-width: 100%; }}
    .fig figcaption {{ font-size: .84rem; color: #4a545e; padding: 7px 2px 9px; line-height: 1.45; border-top: 1px solid #e3e6ea; margin-top: 4px; }}
    .figrow {{ display: grid; grid-template-columns: 1fr 1fr; gap: 12px; }}
    .fig .ax {{ fill: none; stroke: #8f98a2; stroke-width: 1; }}
    .fig .nt, .fig .gl, .fig .bad, .fig .good {{ paint-order: stroke; stroke: #fff; stroke-width: 3.5px; stroke-linejoin: round; }}
    .fig .al {{ font: 600 10.5px system-ui, sans-serif; fill: #39424c; }}
    .fig .nt {{ font: 10.5px system-ui, sans-serif; fill: #39424c; }}
    .fig .gl {{ font: 700 11px system-ui, sans-serif; fill: #111820; }}
    .fig .bad {{ font: 700 11px system-ui, sans-serif; fill: #b3261e; }}
    .fig .good {{ font: 700 11px system-ui, sans-serif; fill: #1f7a36; }}
    .fig .gate {{ fill: none; stroke: #111820; stroke-width: 1.5; }}
    .fig .ar {{ fill: none; stroke: #39424c; stroke-width: 1; }}
    .fig .hf {{ fill: #2f7fe0; fill-opacity: .22; stroke: none; }}
    .fig .hl {{ fill: none; stroke: #1c64c4; stroke-width: 1.5; }}
    .fig .hd {{ fill: none; stroke: #59626d; stroke-width: 1.3; stroke-dasharray: 5 3; }}
    .fig .lv {{ fill: none; stroke: #8f98a2; stroke-width: 1; stroke-dasharray: 3 3; }}
    .tw {{ overflow-x: auto; }}
    .gt2 {{ width: 100%; border-collapse: collapse; font-size: .9rem; margin: 10px 0 14px; }}
    .gt2 th {{ text-align: left; font-size: .8rem; color: var(--dim); border-bottom: 1px solid var(--rule); padding: 6px 8px; }}
    .gt2 td {{ border-bottom: 1px solid var(--rule); padding: 7px 8px; vertical-align: top; }}
    .mist, .refs {{ padding-left: 22px; }}
    .mist li, .refs li {{ margin: 0 0 6px; }}
    .refs {{ font-size: .88rem; overflow-wrap: anywhere; }}
    dl.gl {{ display: grid; grid-template-columns: 160px 1fr; gap: 6px 14px; font-size: .9rem; }}
    dl.gl dt {{ font-weight: 700; }}
    dl.gl dd {{ margin: 0; }}
    @media (max-width: 1000px) {{ .wrap {{ grid-template-columns: minmax(0, 820px); }} nav.toc {{ display: none; }} }}
    @media (max-width: 620px) {{ header.top {{ position: static; }} article h2, article section {{ scroll-margin-top: 12px; }} .figrow {{ grid-template-columns: 1fr; }} dl.gl {{ grid-template-columns: 1fr; gap: 2px 0; }} dl.gl dd {{ margin-bottom: 8px; }} }}
    @media print {{ body {{ background: #fff; }} header.top, nav.toc {{ display: none; }} .wrap {{ display: block; width: auto; margin: 0; }} article {{ box-shadow: none; padding: 0; }} .fig, .do, .why, tr {{ break-inside: avoid; }} }}
  </style>
</head>
<body>
  <header class="top">
    <div>
      <p class="kicker">Flow Bench · Tutorial</p>
      <h1>Flow cytometry analysis, step by step</h1>
    </div>
    <div class="acts"><a class="back go" href="/software/flow-bench">Get Flow Bench (free)</a><a class="back" href="/#tools">Back to helpful tools</a></div>
  </header>
  <div class="wrap">
    <nav class="toc" aria-label="Tutorial sections">
      <h5>On this page</h5>
{links}
    </nav>
    <article>
{art.strip()}
      <p class="app">This is the tutorial built into <a href="/software/flow-bench">Flow Bench</a> {VERSION}, a free Mac app for flow cytometry analysis. In the app it is on the Tutorial tab, where the tab names in the steps are links that take you there. The steps name Flow Bench's buttons, but the reasoning applies to any flow cytometry software.</p>
    </article>
  </div>
</body>
</html>
"""
    # tables scroll sideways on narrow screens instead of widening the page
    page = re.sub(r'(<table class="gt2">.*?</table>)', r'<div class="tw">\1</div>', page, flags=re.S)
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(page, encoding="utf-8")
    print(f"Wrote {OUT} ({len(page) // 1024} KB, {len(toc)} sections, Flow Bench {VERSION})")


if __name__ == "__main__":
    main()
