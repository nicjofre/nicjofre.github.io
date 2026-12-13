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
    ("/human-writing/evaluating-slop/", "Evaluating slop", "evaluating-slop.html", True),
    ("/human-writing/instruction-kinds/", "Prompting", "instruction-kinds.html", True),
    ("/human-writing/results/", "Results", "results.html", True),
]

CSS = """<style>
/* Plain, white, no webfonts. Every colour stated explicitly. */
:root{
  --paper:#FFFFFF; --ink:#1A1A1A; --ink2:#595959; --ink3:#8C8C8C;
  --rule:#E6E6E6; --band:#F2F2F2; --dot:#1A1A1A;
  --good:#2E6F4E; --bad:#A8521C; --flat:#6B6B6B; --unk:#5E6C7A;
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
.tabs{margin:8px 0 0;max-width:700px}
/* notebook tabs: each one a card with its top corners rounded, sitting on the
   edge of the page below; the open one has no bottom edge, so it joins the page */
.tablist{display:flex;flex-wrap:wrap;gap:3px;border-bottom:1px solid var(--rule);
  padding-left:4px;margin-bottom:0}
.tablist button{appearance:none;cursor:pointer;font:inherit;font-size:14.5px;
  color:var(--ink3);background:#F7F7F7;white-space:nowrap;
  border:1px solid var(--rule);border-bottom:0;border-radius:7px 7px 0 0;
  padding:9px 17px 8px;margin-bottom:-1px;position:relative;top:3px;
  transition:background .12s,color .12s,top .12s}
.tablist button:hover{background:#FCFCFC;color:var(--ink2);top:1px}
.tablist button[aria-selected="true"]{background:var(--paper);color:var(--ink);font-weight:600;
  top:0;padding-bottom:9px;box-shadow:0 1px 0 0 var(--paper)}
.tablist button:focus-visible{outline:1px solid var(--ink);outline-offset:-3px}
.panel{padding:38px 0 0}
.panel[hidden]{display:none}
@media (max-width:640px){
  .tablist{gap:2px;padding-left:0}
  .tablist button{font-size:13.5px;padding:8px 11px 7px}
}
.tblwrap{margin:30px 0 44px;max-width:860px;overflow-x:auto}
/* one table, so a row on the left and a row on the right always share a height */
table.tbl.pairtbl{width:100%;font-size:13.5px;line-height:1.45;border-collapse:collapse;
  table-layout:fixed}   /* fixed, so content length cannot make one half wider */
table.tbl.pairtbl th{font-size:13.5px;font-weight:600;color:var(--ink);text-transform:none;
  letter-spacing:0;text-align:left;padding:0 0 9px;border-bottom:1px solid var(--ink)}
table.tbl.pairtbl td{padding:8px 0;border-bottom:1px solid var(--rule);vertical-align:top}
table.tbl.pairtbl td.rk{padding-right:9px;font-family:var(--mono);font-size:11px;
  color:var(--ink3);text-align:right;font-weight:400}
table.tbl.pairtbl td.ins{padding-right:12px;font-weight:400}
table.tbl.pairtbl td.n{text-align:right;font-family:var(--mono);font-size:12px;
  font-variant-numeric:tabular-nums;color:var(--ink2)}
table.tbl.pairtbl .gap{border-bottom:0}
table.tbl.pairtbl th.gap{border-bottom:0}
@media (max-width:700px){table.tbl.pairtbl{font-size:12.5px}}
h3.finding{font-size:17px;font-weight:600;letter-spacing:-.012em;
  margin:46px 0 18px;max-width:30ch}
p.tblnote{font-size:13px;line-height:1.6;color:var(--ink3);max-width:640px;
  margin:-26px 0 44px}
p.tblnote sup{font-size:11px}
table.tbl.habits{width:100%;max-width:640px;font-size:13.5px;border-collapse:collapse;table-layout:fixed}
table.tbl.habits th{font-size:12px;font-weight:400;color:var(--ink3);text-transform:uppercase;
  letter-spacing:.05em;text-align:left;padding:0 0 9px;border-bottom:1px solid var(--ink);
  vertical-align:bottom;line-height:1.3}
table.tbl.habits th.n,table.tbl.habits td.n{text-align:right;font-family:var(--mono);
  font-variant-numeric:tabular-nums}
table.tbl.habits th.n{font-family:var(--sans);padding-left:8px}
table.tbl.habits td{padding:7px 0;border-bottom:1px solid var(--rule)}
table.tbl.habits td.hb{padding-right:14px;white-space:normal;overflow-wrap:break-word}
table.tbl.habits td.n{font-size:12.5px;color:var(--ink2);padding-left:8px}
table.tbl.habits td.mv{color:var(--ink);font-weight:600}
table.tbl.habits td.pc{color:var(--ink2)}
table.tbl.habits tr.grp td{padding:26px 0 7px;border-bottom:1px solid currentColor;
  font-size:11.5px;letter-spacing:.07em;text-transform:uppercase}
table.tbl.habits tbody tr.grp:first-child td{padding-top:10px}
table.tbl.habits tr.grp .dot{display:inline-block;width:7px;height:7px;border-radius:50%;
  background:currentColor;margin-right:9px;vertical-align:middle}
table.tbl.habits tr.g-good{color:var(--good)}
table.tbl.habits tr.g-bad{color:var(--bad)}
table.tbl.habits tr.g-flat{color:var(--flat)}
table.tbl.habits tr.g-unk{color:var(--unk)}
/* only the verdict columns carry the colour; the habit name stays ink */
table.tbl.habits tbody tr:not(.grp) td.hb{color:var(--ink)}
table.tbl.habits tbody tr:not(.grp) td.n{color:var(--ink2)}
table.tbl.habits tbody tr:not(.grp) td.mv,
table.tbl.habits tbody tr:not(.grp) td.pc{color:currentColor;font-weight:600}
.turns{margin:36px 0;max-width:700px;border:1px solid var(--rule);border-radius:4px;overflow:hidden}
.turns .turn{display:grid;grid-template-columns:96px minmax(0,1fr);gap:0;border-top:1px solid var(--rule)}
.turns .turn:first-child{border-top:0}
.turns .who{font-family:var(--mono);font-size:11px;letter-spacing:.07em;text-transform:uppercase;
  color:var(--ink3);padding:15px 0 15px 18px}
.turns .said{padding:14px 18px 14px 0;font-size:14.5px;line-height:1.6}
.turns .said em{font-style:normal;color:var(--ink3)}
dl.exlist{margin:40px 0;max-width:700px;display:grid;grid-template-columns:150px minmax(0,1fr);
  gap:0;align-items:baseline}
dl.exlist dt{font-weight:600;font-size:15px;padding:12px 24px 12px 0;
  border-top:1px solid var(--rule)}
dl.exlist dd{margin:0;padding:12px 0;font-size:14px;line-height:1.75;color:var(--ink2);
  border-top:1px solid var(--rule);font-family:var(--mono)}
dl.exlist dt.first,dl.exlist dd.first{border-top:0}
blockquote.instr{margin:32px 0;max-width:640px;padding-left:20px;
  border-left:2px solid var(--rule);font-size:15px;line-height:1.6;color:var(--ink2)}
p.exnote{font-size:14px;color:var(--ink3);max-width:58ch;margin:28px 0 0}
table.tbl{border-collapse:collapse;width:100%;max-width:700px;font-size:15px;line-height:1.55}
table.tbl th,table.tbl td{text-align:left;vertical-align:top;padding:13px 0;
  border-bottom:1px solid var(--rule)}
table.tbl thead th{font-size:12px;letter-spacing:.05em;text-transform:uppercase;
  color:var(--ink3);font-weight:400;border-bottom-color:var(--ink)}
table.tbl th:first-child,table.tbl td:first-child{width:170px;white-space:nowrap;
  font-weight:600;padding-right:28px}
table.tbl th:last-child,table.tbl td:last-child{padding-right:0}
table.tbl tr.ctrl td{color:var(--ink3)}
table.tbl tr.ctrl td:first-child{font-weight:400}
figure img.shot{border-radius:3px;display:block}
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

    "Human writing" is a disclosure everywhere: clicking it expands the section
    list, clicking it again shrinks it back in. It never navigates, so the way
    back to the landing page is the name at the top of the rail. The open/closed
    choice is remembered per visitor.
    """
    on_landing = url == "/"
    caret = ('<svg viewBox="0 0 10 10" aria-hidden="true" focusable="false">'
             '<path d="M2 3.5 L5 7 L8 3.5" fill="none" stroke="currentColor" '
             'stroke-width="1.5" stroke-linecap="round" stroke-linejoin="round"/></svg>')
    out = ['<aside class="rail">',
           f'  <p class="mark"><a href="/">{SITE}</a></p>',
           '  <nav aria-label="Sections">',
           '    <ul>',
           '      <li>',
           f'        <button class="rowbtn{" here" if on_landing else ""}" type="button" '
           f'aria-expanded="true" aria-controls="writing-sub">'
           f'<span>Human writing</span>{caret}</button>',
           '        <div class="subwrap" data-open="true"><div>',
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


TABS_JS = """<script>
(function(){
  var wrap = document.querySelector('[data-tabs]');
  if(!wrap) return;
  var tabs   = [].slice.call(wrap.querySelectorAll('[role="tab"]'));
  var panels = [].slice.call(wrap.querySelectorAll('[role="tabpanel"]'));
  function show(id, push){
    tabs.forEach(function(t){
      var on = t.getAttribute('aria-controls') === id;
      t.setAttribute('aria-selected', on ? 'true' : 'false');
      t.tabIndex = on ? 0 : -1;
    });
    panels.forEach(function(p){ p.hidden = (p.id !== id); });
    if(push && history.replaceState) history.replaceState(null, '', '#' + id.replace('panel-',''));
  }
  // the hash makes a tab linkable; otherwise start on the first
  var want = location.hash ? 'panel-' + location.hash.slice(1) : null;
  show(panels.some(function(p){ return p.id === want; }) ? want : panels[0].id, false);
  tabs.forEach(function(t, i){
    t.addEventListener('click', function(){ show(t.getAttribute('aria-controls'), true); });
    t.addEventListener('keydown', function(e){
      var d = e.key === 'ArrowRight' ? 1 : e.key === 'ArrowLeft' ? -1 : 0;
      if(!d) return;
      e.preventDefault();
      var n = tabs[(i + d + tabs.length) % tabs.length];
      n.focus(); show(n.getAttribute('aria-controls'), true);
    });
  });
})();
</script>"""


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
{TABS_JS}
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

    # landing: prose from content/landing.html, list generated here
    items = []
    for href, label, frag, written in WRITING:
        if written:
            items.append(f'    <li><a href="{href}">{label}</a></li>')
        else:
            items.append(f'    <li class="soon">{label} <em>not written yet</em></li>')
    contents = '<ol class="contents">\n' + chr(10).join(items) + '\n</ol>'
    landing = read("landing.html").replace("<!--CONTENTS-->", contents)
    built.append(write("/", page("/", f"{SITE} \u2014 Human writing",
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
