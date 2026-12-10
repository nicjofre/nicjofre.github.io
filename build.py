#!/usr/bin/env python3
"""Builds the site. Plain HTML out, no dependencies: `python3 build.py`.

Everything that repeats across pages lives here once — the stylesheet and the
left rail. Page prose lives in content/*.html as bare fragments.
Add a page by adding an entry to PAGES.
"""
import os, pathlib

SITE = "Nicolás Elías Jofré"

# url, title, nav label, description, content fragment (None = index/landing), written?
WRITING = [
    ("/human-writing/what-gets-counted/",   "What gets counted, and why those things", None,                      False),
    ("/human-writing/instruction-kinds/",   "Which kind of instruction works",          "instruction-kinds.html",  True),
    ("/human-writing/what-reaches/",        "What an instruction can reach",            None,                      False),
    ("/human-writing/naming-the-habit/",    "Naming the habit directly",                None,                      False),
    ("/human-writing/reaching-inside/",     "Reaching inside the model",                None,                      False),
    ("/human-writing/limits/",              "What none of this establishes",            None,                      False),
]

CSS = """<style>
/* Plain, white, no webfonts. Every colour stated explicitly. */
:root{
  --paper:#FFFFFF; --ink:#1A1A1A; --ink2:#595959; --ink3:#8C8C8C;
  --rule:#E6E6E6; --band:#F2F2F2; --dot:#1A1A1A;
  --sans:-apple-system,BlinkMacSystemFont,"Helvetica Neue",Helvetica,Arial,sans-serif;
  --mono:ui-monospace,SFMono-Regular,Menlo,Consolas,monospace;
  --col:620px;
}
*{box-sizing:border-box}
html{-webkit-text-size-adjust:100%}
body{margin:0;background:var(--paper);color:var(--ink);font-family:var(--sans);
  font-size:17px;line-height:1.62;-webkit-font-smoothing:antialiased}
img{max-width:100%;height:auto}
[hidden]{display:none!important}
p{margin:0 0 1.45em}
strong{font-weight:600}

.shell{display:grid;grid-template-columns:214px minmax(0,1fr);gap:64px;
  max-width:1170px;margin:0 auto;padding-inline:28px;padding-block:52px 180px}
.rail{position:sticky;top:52px;align-self:start}
.rail .mark{font-size:15px;font-weight:600;letter-spacing:-.005em;margin:0 0 30px}
.rail .mark a{color:var(--ink);text-decoration:none}
.rail ul{list-style:none;margin:0;padding:0;display:grid;gap:8px}
.rail a{color:var(--ink2);text-decoration:none;font-size:15px;border-bottom:1px solid transparent}
.rail a:hover{color:var(--ink);border-bottom-color:var(--ink3)}
.rail a[aria-current="page"]{color:var(--ink);font-weight:600}
.rail a:focus-visible{outline:1px solid var(--ink);outline-offset:4px}
.rail .row{display:flex;align-items:baseline;gap:7px}
.rail .rowbtn{appearance:none;background:none;border:0;padding:0;margin:0;cursor:pointer;
  font:inherit;font-size:15px;color:var(--ink2);display:flex;align-items:baseline;gap:7px;
  text-align:left;border-bottom:1px solid transparent}
.rail .rowbtn:hover{color:var(--ink)}
.rail .rowbtn.here{color:var(--ink);font-weight:600}
.rail .rowbtn:focus-visible{outline:1px solid var(--ink);outline-offset:3px}
.rail .rowbtn svg{display:block;width:9px;height:9px;color:var(--ink3);transition:transform .14s ease}
.rail .rowbtn[aria-expanded="false"] svg{transform:rotate(-90deg)}
@media (prefers-reduced-motion:reduce){.rail .rowbtn svg{transition:none}}
.rail .tog{appearance:none;background:none;border:0;padding:2px 3px;margin:0;cursor:pointer;
  color:var(--ink3);font:inherit;font-size:10px;line-height:1;border-radius:2px}
.rail .tog:hover{color:var(--ink)}
.rail .tog:focus-visible{outline:1px solid var(--ink);outline-offset:2px}
.rail .tog svg{display:block;width:9px;height:9px;transition:transform .14s ease}
.rail .tog[aria-expanded="false"] svg{transform:rotate(-90deg)}
@media (prefers-reduced-motion:reduce){.rail .tog svg{transition:none}}
.rail .subwrap{display:grid;grid-template-rows:1fr;transition:grid-template-rows .24s ease}
.rail .subwrap[data-open="false"]{grid-template-rows:0fr}
.rail .subwrap > div{overflow:hidden}
.rail .subwrap[data-open="false"] > div{visibility:hidden;transition:visibility 0s .24s}
@media (prefers-reduced-motion:reduce){
  .rail .subwrap{transition:none}
  .rail .subwrap[data-open="false"] > div{transition:none}
}
.rail .sub{margin:10px 0 14px;padding-left:13px;border-left:1px solid var(--rule);gap:7px}
.rail .sub a{font-size:13.5px;line-height:1.35;display:inline-block}
.rail .sub .soon{font-size:13.5px;line-height:1.35;color:#C2C2C2}

.col{max-width:var(--col)}
.masthead{margin-bottom:96px}
.masthead h1{font-size:clamp(29px,4.4vw,40px);font-weight:600;line-height:1.14;letter-spacing:-.025em;
  margin:0 0 26px;text-wrap:balance;max-width:17ch}
.masthead .lede{font-size:19px;line-height:1.52;color:var(--ink2);max-width:52ch;margin:0 0 32px}
.byline{font-family:var(--mono);font-size:11.5px;letter-spacing:.06em;color:var(--ink3);margin:0}

.contents{list-style:none;margin:0;padding:0;display:grid;gap:14px;max-width:var(--col)}
.contents a{color:var(--ink);text-decoration:none;font-size:17px;border-bottom:1px solid transparent}
.contents a:hover{border-bottom-color:var(--ink3)}
.contents .soon{color:var(--ink3)}
.contents .soon em{font-style:normal;font-family:var(--mono);font-size:12.5px;color:#B5B5B5}

section{margin-bottom:0}
.secmark{font-family:var(--mono);font-size:11.5px;letter-spacing:.06em;color:var(--ink3);margin:0 0 22px}
h2{font-size:26px;font-weight:600;line-height:1.26;letter-spacing:-.02em;margin:0 0 30px;
  max-width:26ch;text-wrap:balance}

figure{margin:56px 0;max-width:860px}
figcaption{font-size:13.5px;line-height:1.6;color:var(--ink3);margin-top:24px;max-width:58ch}
svg{display:block;width:100%;height:auto}

.num{font-family:var(--mono);font-size:.88em}
.pull{font-size:19px;line-height:1.5;color:var(--ink);margin:46px 0;max-width:46ch}
.pagenav{margin-top:104px;font-size:15px}
.pagenav a{color:var(--ink2);text-decoration:none;border-bottom:1px solid transparent}
.pagenav a:hover{color:var(--ink);border-bottom-color:var(--ink3)}

#tip{position:fixed;pointer-events:none;opacity:0;transition:opacity .09s;background:var(--paper);
  border:1px solid var(--rule);padding:8px 11px;max-width:280px;font-size:13px;line-height:1.42;z-index:9}
#tip .v{font-family:var(--mono);font-size:11px;color:var(--ink3);display:block;margin-top:3px}

footer{max-width:var(--col);font-size:13.5px;color:var(--ink3);margin-top:96px}

@media (max-width:860px){
  body{font-size:16.5px}
  .shell{grid-template-columns:minmax(0,1fr);gap:0;padding-block:36px 104px;padding-inline:20px}
  .rail{position:static;margin-bottom:56px}
  .masthead{margin-bottom:64px}
}
</style>"""


def rail(url):
    """Left rail.

    Inside the writing area the label *is* the disclosure control, so clicking
    "Human writing" folds the list away (you are already there; the name at the
    top of the rail goes back to the landing page). From elsewhere it stays a
    plain link, with a caret beside it so the sections can be opened without
    leaving the page.
    """
    inside = url == "/" or url.startswith("/human-writing/")
    caret = ('<svg viewBox="0 0 10 10" aria-hidden="true" focusable="false">'
             '<path d="M2 3.5 L5 7 L8 3.5" fill="none" stroke="currentColor" '
             'stroke-width="1.5" stroke-linecap="round" stroke-linejoin="round"/></svg>')
    exp = "true" if inside else "false"

    if inside:
        cur = ' aria-current="page"' if url == "/" else ""
        row = (f'        <button class="rowbtn{" here" if url == "/" else ""}" type="button" '
               f'aria-expanded="{exp}" aria-controls="writing-sub"{cur}>'
               f'<span>Human writing</span>{caret}</button>')
    else:
        row = ('        <span class="row"><a href="/">Human writing</a>'
               f'<button class="tog" type="button" aria-expanded="{exp}" '
               f'aria-controls="writing-sub" aria-label="Show the sections">{caret}</button></span>')

    out = ['<aside class="rail">',
           f'  <p class="mark"><a href="/">{SITE}</a></p>',
           '  <nav aria-label="Sections">',
           '    <ul>',
           '      <li>',
           row,
           f'        <div class="subwrap" data-open="{str(inside).lower()}"><div>',
           '          <ul class="sub" id="writing-sub">']
    for href, label, frag, written in WRITING:
        if written:
            c = ' aria-current="page"' if url == href else ""
            out.append(f'          <li><a href="{href}"{c}>{label}</a></li>')
        else:
            out.append(f'          <li><span class="soon">{label}</span></li>')
    out.append('          </ul>')
    out.append('        </div></div>')
    out.append('      </li>')
    c = ' aria-current="page"' if url == "/about/" else ""
    out += [f'      <li><a href="/about/"{c}>About</a></li>',
            '    </ul>', '  </nav>', '</aside>']
    return "\n".join(out)


RAIL_JS = """<script>
(function(){
  var btn  = document.querySelector('[aria-controls="writing-sub"]');
  var wrap = document.querySelector('.rail .subwrap');
  if (!btn || !wrap) return;
  var KEY = 'rail.writing.open';
  function set(open){
    btn.setAttribute('aria-expanded', open ? 'true' : 'false');
    wrap.dataset.open = open ? 'true' : 'false';
  }
  try {
    var saved = localStorage.getItem(KEY);
    if (saved !== null) set(saved === '1');
  } catch (e) {}
  btn.addEventListener('click', function(){
    var open = btn.getAttribute('aria-expanded') !== 'true';
    set(open);
    try { localStorage.setItem(KEY, open ? '1' : '0'); } catch (e) {}
  });
})();
</script>"""


def page(url, title, desc, main, extra=""):
    return f"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<meta name="description" content="{desc}">
<meta name="author" content="{SITE}">
<meta name="color-scheme" content="light">
<link rel="icon" href="data:,">
<title>{title}</title>
{CSS}
</head>
<body>
<div class="shell">
{rail(url)}
<main>
{main}
</main>
</div>
{RAIL_JS}
{extra}
</body>
</html>
"""


def write(url, html):
    p = pathlib.Path("." + url.rstrip("/") + "/index.html") if url != "/" else pathlib.Path("index.html")
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(html, encoding="utf-8")
    return str(p)


def read(name):
    return pathlib.Path("content", name).read_text(encoding="utf-8")


def main():
    built = []
    tooltip = read("_tooltip.html")

    # landing: Human writing
    items = []
    for href, label, frag, written in WRITING:
        if written:
            items.append(f'    <li><a href="{href}">{label}</a></li>')
        else:
            items.append(f'    <li class="soon">{label} <em>not written yet</em></li>')
    landing = f"""<header class="masthead">
  <h1>Distance from the human</h1>
  <p class="lede">A month spent measuring how machine writing differs from the writing of specific
  people, and then trying to close the gap &#8212; first by asking the model, then by reaching inside
  it.</p>
  <p class="byline">December 2026</p>
</header>

<ol class="contents">
{chr(10).join(items)}
</ol>

<footer>
  <p>Measurements against 8,290 human documents from Reinhart&#8217;s corpus; one open-weights model;
  all code and data recorded.</p>
</footer>"""
    built.append(write("/", page("/", f"{SITE} — Human writing",
        "Measuring how machine writing differs from the writing of specific people, and what closes the gap.",
        landing)))

    # one page per written section
    written_urls = [w for w in WRITING if w[3]]
    for i, (href, label, frag, _) in enumerate(written_urls):
        body = read(frag)
        nxt = written_urls[i + 1] if i + 1 < len(written_urls) else None
        foot = '<p class="pagenav"><a href="/">&#8592; All sections</a>'
        if nxt:
            foot += f' &#183; <a href="{nxt[0]}">{nxt[1]} &#8594;</a>'
        foot += "</p>"
        built.append(write(href, page(href, f"{SITE} — {label}",
                                      label, body + "\n" + foot, tooltip)))

    about = """<header class="masthead">
  <h1>About</h1>
  <p class="lede">Replace this with whatever you want it to say.</p>
</header>

<div class="col">
  <p>Placeholder. Edit <span class="num">content/about.html</span>, then run
  <span class="num">python3 build.py</span>.</p>
</div>"""
    pathlib.Path("content/about.html").write_text(about, encoding="utf-8") \
        if not pathlib.Path("content/about.html").exists() else None
    built.append(write("/about/", page("/about/", f"{SITE} — About",
                                       f"About {SITE}.", read("about.html"))))

    for b in built:
        print("  ", b)
    print(f"built {len(built)} pages")


if __name__ == "__main__":
    main()
