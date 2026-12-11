#!/usr/bin/env python3
"""Edit the site by typing on the page.

    python3 edit.py        then open http://localhost:8765

Serves the built site locally and, for local viewing only, turns the page
content into a text field you can click into. Press Save and it writes your
text back to the matching file in content/, reruns build.py, and reloads.
Nothing here is part of the published site; it only ever touches local files.

Figures are locked so a stray keystroke cannot delete a chart.
"""
import http.server, io, json, pathlib, re, socketserver, subprocess, sys, urllib.parse

PORT = 8765
ROOT = pathlib.Path(__file__).parent.resolve()
sys.path.insert(0, str(ROOT))
import build  # noqa: E402  — for the url -> content-file map

# which content file backs which url
FRAGMENT = {url: frag for url, _label, frag, written in build.WRITING if written}
FRAGMENT["/about/"] = "about.html"
FRAGMENT["/"] = "landing.html"

BAR = """
<style>
/* ---- editor chrome. local only; never part of the published site ---- */
body{padding-bottom:76px}
main [data-ed]{position:relative;outline:1px dashed #DCDCDC;outline-offset:9px;border-radius:2px;
  transition:outline-color .12s,background-color .12s}
main [data-ed]:hover{outline-color:#B4B4B4;background:#FAFAFA}
main [data-ed]:focus{outline:1px solid #1A1A1A;outline-offset:9px;background:#fff}
main [data-ed]::before{content:attr(data-ed);position:absolute;top:-23px;left:-9px;
  font:10px/1 ui-monospace,SFMono-Regular,Menlo,monospace;letter-spacing:.09em;
  text-transform:uppercase;color:#BDBDBD;pointer-events:none;opacity:0;transition:opacity .12s}
main [data-ed]:hover::before,main [data-ed]:focus::before{opacity:1}
main [data-ed]:focus::before{color:#1A1A1A}
main [data-ed]:empty::after{content:"empty - type here";color:#C9C9C9}

main [data-locked]{position:relative;outline:1px dashed #E8E8E8;outline-offset:9px;border-radius:2px}
main [data-locked]::before{content:attr(data-locked) " - locked, ask Claude to change this";
  position:absolute;top:-23px;left:-9px;font:10px/1 ui-monospace,Menlo,monospace;letter-spacing:.09em;
  text-transform:uppercase;color:#C9C9C9;pointer-events:none}

/* floating add/remove control, parked outside the content so it never gets saved */
#edtools{position:absolute;z-index:98;display:none;gap:5px;padding:4px 6px 10px 14px;
  margin-left:-14px}
#edtools button{appearance:none;border:1px solid #E0E0E0;background:#fff;border-radius:4px;
  width:25px;height:25px;cursor:pointer;color:#555;font:13px/1 -apple-system,Helvetica,Arial,sans-serif;
  padding:0;display:grid;place-items:center}
#edtools button:hover{border-color:#1A1A1A;color:#1A1A1A}
#eddrag{cursor:grab;font-size:11px}
#eddrag:active{cursor:grabbing}
#edline{position:absolute;z-index:97;height:2px;background:#1A1A1A;display:none;pointer-events:none}
.ed-dragging{opacity:.4}

#edbar{position:fixed;left:0;right:0;bottom:0;z-index:99;display:flex;gap:16px;align-items:center;
  padding:13px 20px;background:#1A1A1A;color:#fff;
  font:14px/1.4 -apple-system,BlinkMacSystemFont,Helvetica,Arial,sans-serif}
#edbar b{font-weight:600}
#edbar .file{font-family:ui-monospace,Menlo,monospace;font-size:12px;opacity:.6}
#edbar .sp{flex:1}
#edbar .msg{opacity:.8;font-size:13px}
#edbar .dot{width:7px;height:7px;border-radius:50%;background:#6E6E6E;display:inline-block;
  margin-right:7px;vertical-align:middle}
#edbar.dirty .dot{background:#E8B931}
#edbar button{appearance:none;border:0;border-radius:5px;padding:8px 16px;cursor:pointer;
  font:inherit;font-weight:600;background:#fff;color:#1A1A1A}
#edbar button.ghost{background:transparent;color:#fff;border:1px solid #4A4A4A;font-weight:400}
#edbar button[disabled]{opacity:.4;cursor:default}
</style>

<div id="edline"></div>
<div id="edtools">
  <button type="button" id="eddrag" title="Drag to move this block" draggable="true">&#9776;</button>
  <button type="button" id="edadd" title="Add a paragraph below">+</button>
  <button type="button" id="eddel" title="Delete this block">&#215;</button>
</div>

<div id="edbar">
  <span><span class="dot"></span><b>Editing</b></span>
  <span class="file" id="edfile"></span>
  <span class="msg" id="edmsg">click any outlined box and type</span>
  <span class="sp"></span>
  <button class="ghost" type="button" id="eddiscard">Discard</button>
  <button type="button" id="edsave" disabled>Save</button>
</div>

<script>
(function(){
  var main = document.querySelector('main');
  if(!main) return;
  var bar=document.getElementById('edbar'), save=document.getElementById('edsave'),
      msg=document.getElementById('edmsg'), tools=document.getElementById('edtools'),
      dirty=false, hot=null;

  document.getElementById('edfile').textContent = (window.__edFile||'');

  // name each block so you can see what you are typing into
  function label(el){
    if(el.tagName==='H1') return 'title';
    if(el.tagName==='H2') return 'heading';
    if(el.classList.contains('lede')) return 'intro';
    if(el.classList.contains('byline')) return 'date';
    if(el.classList.contains('pull')) return 'pull quote';
    if(el.tagName==='FIGCAPTION') return 'chart caption';
    if(el.closest('footer')) return 'footnote';
    return 'paragraph';
  }
  function mark(){
    main.querySelectorAll('h1,h2,h3,p,figcaption,blockquote').forEach(function(el){
      if(el.closest('.pagenav')||el.closest('#edbar')) return;
      if(el.hasAttribute('data-ed')) return;
      el.setAttribute('data-ed', label(el));
      el.setAttribute('contenteditable','true');
      el.setAttribute('spellcheck','true');
    });
    // Anything that is not a text field is a locked block: it gets a hover
    // target and an add button, so you can always put a paragraph after it.
    function lockName(el){
      if(el.tagName==='FIGURE') return el.querySelector('img') ? 'image' : 'chart';
      if(el.classList.contains('tblwrap')||el.tagName==='TABLE') return 'table';
      if(el.classList.contains('contents')) return 'section list';
      return 'block';
    }
    var holders = main.querySelectorAll('.col, section, main');
    main.querySelectorAll('*').forEach(function(el){
      if(el.hasAttribute('data-ed')||el.hasAttribute('data-locked')) return;
      if(el.closest('.pagenav')) return;
      var parent = el.parentElement;
      if(!parent) return;
      // only top-level blocks inside a column or the section itself
      if(!(parent.classList.contains('col')||parent.classList.contains('panel')
           ||parent.tagName==='SECTION'||parent.tagName==='MAIN')) return;
      if(el.querySelector('[data-ed]') && el.tagName!=='FIGURE') {
        // a wrapper whose children are already fields - leave it alone
        if(el.tagName==='DIV' && !el.classList.contains('tblwrap')) return;
      }
      el.setAttribute('data-locked', lockName(el));
    });
  }
  mark();

  // Keep a local copy of unsaved text. A save can fail; nothing typed should
  // be lost because of that.
  var DRAFT='draft:'+location.pathname;
  function saveDraft(){
    try{ localStorage.setItem(DRAFT, main.innerHTML); }catch(e){}
  }
  function clearDraft(){ try{ localStorage.removeItem(DRAFT); }catch(e){} }
  (function restore(){
    var d=null;
    try{ d=localStorage.getItem(DRAFT); }catch(e){}
    if(d && d!==main.innerHTML){
      msg.innerHTML='you have unsaved text from earlier &#183; '
        + '<a href="#" id="edrestore" style="color:#fff">restore it</a> &#183; '
        + '<a href="#" id="eddrop" style="color:#fff;opacity:.6">discard</a>';
      var r=document.getElementById('edrestore'), x=document.getElementById('eddrop');
      if(r) r.addEventListener('click', function(ev){
        ev.preventDefault(); main.innerHTML=d; mark(); setDirty(true);
      });
      if(x) x.addEventListener('click', function(ev){ ev.preventDefault(); clearDraft();
        msg.textContent='click any outlined box and type'; });
    }
  })();

  function setDirty(on){
    dirty=on; save.disabled=!on; bar.classList.toggle('dirty',on);
    msg.textContent = on ? 'unsaved changes' : 'click any outlined box and type';
  }
  main.addEventListener('input', function(){ setDirty(true); saveDraft(); });

  // park the +/x control beside whichever block you are in
  var hideTimer=null;
  function place(el){
    if(hideTimer){ clearTimeout(hideTimer); hideTimer=null; }
    hot=el;
    if(!el){ tools.style.display='none'; return; }
    var r=el.getBoundingClientRect();
    document.getElementById('eddel').style.display =
      el.hasAttribute('data-ed') ? '' : 'none';
    tools.style.display='flex';
    tools.style.top=(window.scrollY+r.top-6)+'px';
    tools.style.left=(window.scrollX+r.right+8)+'px';
  }
  // Keep the buttons alive while the pointer is travelling towards them, and
  // never take them away from the block you are actually typing in.
  function scheduleHide(){
    if(hideTimer) clearTimeout(hideTimer);
    hideTimer=setTimeout(function(){
      if(hot && hot.contains(document.activeElement)) return;   // still editing
      if(hot && hot===document.activeElement) return;
      tools.style.display='none'; hot=null;
    }, 400);
  }
  tools.addEventListener('mouseenter', function(){
    if(hideTimer){ clearTimeout(hideTimer); hideTimer=null; }
  });
  tools.addEventListener('mouseleave', scheduleHide);
  main.addEventListener('mouseleave', scheduleHide);
  function nearest(t){
    // a figcaption lives inside the figure; treat the figure as the block
    var cap=t.closest && t.closest('figcaption');
    if(cap) return cap;
    return (t.closest && (t.closest('[data-ed]') || t.closest('[data-locked]'))) || null;
  }
  main.addEventListener('mouseover', function(e){
    var el=nearest(e.target);
    if(el) place(el); else scheduleHide();
  });
  main.addEventListener('focusin', function(e){
    var el=nearest(e.target); if(el) place(el);
  });
  document.addEventListener('scroll', function(){ if(hot) place(hot); }, {passive:true});

  // --- drag a block to a new position ---------------------------------
  var line = document.getElementById('edline');
  var grip = document.getElementById('eddrag');
  var dragging = null, dropAt = null;

  function blocks(){
    return [].slice.call(main.querySelectorAll('[data-ed],[data-locked]'))
      .filter(function(el){
        var p = el.parentElement;
        return p && (p.classList.contains('col') || p.classList.contains('panel')
                     || p.tagName === 'SECTION' || p.tagName === 'MAIN');
      });
  }
  grip.addEventListener('dragstart', function(e){
    dragging = hot && (hot.closest('figure, .tblwrap, [data-locked]') || hot);
    if(!dragging){ e.preventDefault(); return; }
    dragging.classList.add('ed-dragging');
    e.dataTransfer.effectAllowed = 'move';
    // a non-empty payload: some browsers cancel a drag that carries nothing,
    // and the strip must stay visible because the grip lives inside it
    e.dataTransfer.setData('text/plain', 'block');
    tools.style.opacity = '.35';
  });
  grip.addEventListener('dragend', function(){
    if(dragging) dragging.classList.remove('ed-dragging');
    dragging = null; dropAt = null; line.style.display = 'none';
    tools.style.opacity = '';
  });
  document.addEventListener('dragover', function(e){
    if(!dragging) return;
    e.preventDefault();
    var best = null, bestD = Infinity, after = false;
    blocks().forEach(function(el){
      if(el === dragging) return;
      var r = el.getBoundingClientRect();
      [[r.top, false], [r.bottom, true]].forEach(function(pair){
        var d = Math.abs(e.clientY - pair[0]);
        if(d < bestD){ bestD = d; best = el; after = pair[1]; }
      });
    });
    if(!best){ line.style.display = 'none'; dropAt = null; return; }
    dropAt = [best, after];
    var r = best.getBoundingClientRect();
    line.style.display = 'block';
    line.style.top = (window.scrollY + (after ? r.bottom : r.top) - 1) + 'px';
    line.style.left = (window.scrollX + r.left) + 'px';
    line.style.width = r.width + 'px';
  });
  document.addEventListener('drop', function(e){
    if(!dragging || !dropAt) return;
    e.preventDefault();
    var target = dropAt[0], after = dropAt[1];
    target.parentNode.insertBefore(dragging, after ? target.nextSibling : target);
    dragging.classList.remove('ed-dragging');
    mark(); setDirty(true); saveDraft();
    line.style.display = 'none'; dragging = null; dropAt = null;
    tools.style.opacity = '';
  });

  document.getElementById('edadd').addEventListener('click', function(){
    if(!hot) return;
    var after = hot.closest('figure, .tblwrap, [data-locked]') || hot;
    var p=document.createElement('p');
    p.innerHTML='';
    after.parentNode.insertBefore(p, after.nextSibling);
    mark(); p.focus(); place(p); setDirty(true);
  });
  document.getElementById('eddel').addEventListener('click', function(){
    if(!hot) return;
    var what=hot.getAttribute('data-ed'), where=hot.nextSibling, parent=hot.parentNode, gone=hot;
    hot.remove(); place(null); setDirty(true);
    msg.innerHTML='deleted the '+what+' &#183; <a href="#" id="edundo" style="color:#fff">undo</a>';
    var u=document.getElementById('edundo');
    if(u) u.addEventListener('click', function(ev){
      ev.preventDefault(); parent.insertBefore(gone, where); mark(); setDirty(true);
    });
  });

  document.getElementById('eddiscard').addEventListener('click', function(){
    if(dirty && !confirm('Throw away your unsaved changes?')) return;
    dirty=false; location.reload();
  });

  window.addEventListener('beforeunload', function(e){
    if(dirty){ e.preventDefault(); e.returnValue=''; }
  });
  document.addEventListener('keydown', function(e){
    if((e.metaKey||e.ctrlKey) && e.key==='s'){ e.preventDefault(); if(dirty) doSave(); return; }
    if(e.key!=='Enter' || e.shiftKey) return;           // shift+enter = line break, fine
    var block=e.target.closest && e.target.closest('[data-ed]');
    if(!block) return;
    // contenteditable would nest a <div> inside the <p>, which is invalid html.
    // Split the block instead, so every line stays its own paragraph.
    e.preventDefault();
    var sel=window.getSelection(); if(!sel.rangeCount) return;
    var r=sel.getRangeAt(0);
    var tail=r.cloneRange();
    tail.selectNodeContents(block);
    tail.setStart(r.endContainer, r.endOffset);
    var moved=tail.extractContents();
    var p=document.createElement('p');
    p.appendChild(moved);
    if(!p.textContent.trim() && !p.querySelector('img')) p.innerHTML='';
    block.parentNode.insertBefore(p, block.nextSibling);
    // a panel or column with nothing in it still needs somewhere to click
    main.querySelectorAll('.panel, .col').forEach(function(box){
      var own = [].slice.call(box.querySelectorAll('p,h1,h2,h3,blockquote'))
                 .filter(function(n){ return !n.closest('figure'); });
      if(own.length) return;
      if(box.closest('.pagenav')) return;
      box.appendChild(document.createElement('p'));
    });
    mark();
    var nr=document.createRange(); nr.setStart(p,0); nr.collapse(true);
    sel.removeAllRanges(); sel.addRange(nr); p.focus();
    place(p); setDirty(true);
  });

  function doSave(){
    var clone=main.cloneNode(true);
    clone.querySelectorAll('.pagenav').forEach(function(n){ n.remove(); });
    // the section list on the landing page is generated; put its marker back
    var list=clone.querySelector('.contents');
    if(list){ list.replaceWith(document.createComment('CONTENTS')); }
    clone.querySelectorAll('[data-ed],[data-locked],[contenteditable],[spellcheck]')
      .forEach(function(n){
        n.removeAttribute('data-ed'); n.removeAttribute('data-locked');
        n.removeAttribute('contenteditable'); n.removeAttribute('spellcheck');
      });
    save.disabled=true; msg.textContent='saving...';
    var died=setTimeout(function(){
      msg.textContent='the save did not answer - your text is kept locally, reload and restore';
      save.disabled=false;
    }, 12000);
    fetch('/__save',{method:'POST',headers:{'Content-Type':'application/json'},
      body:JSON.stringify({url:location.pathname, html:clone.innerHTML.trim(),
                           stamp:window.__edStamp})})
      .then(function(r){ clearTimeout(died); return r.json(); })
      .then(function(d){
        if(d.ok){ dirty=false; clearDraft(); msg.textContent='saved'; location.reload(); }
        else { msg.textContent='could not save: '+d.error; save.disabled=false; }
      })
      .catch(function(err){ clearTimeout(died);
        msg.textContent='could not save: '+err+' - your text is kept locally';
        save.disabled=false; });
  }
  save.addEventListener('click', doSave);
})();
</script>
"""


def normalise(html):
    """Undo what contenteditable does to block structure.

    Browsers will happily nest a <div> inside a <p>, which is invalid: the
    paragraph silently closes and the text ends up outside it, where the editor
    cannot see it to make it a field. Pull those divs out as sibling paragraphs
    and drop the empty ones.
    """
    def split(m):
        inner = m.group(1)
        if "<div" not in inner:
            return m.group(0)
        parts = re.split(r"<div[^>]*>(.*?)</div>", inner, flags=re.S)
        out = []
        for part in parts:
            txt = re.sub(r"<br\s*/?>", "", part)
            if txt.replace("&nbsp;", " ").strip():
                out.append("<p>" + txt.strip() + "</p>")
        return "\n    ".join(out)

    html = re.sub(r"</?font[^>]*>", "", html)      # contenteditable junk

    def bare_div(m):
        """A plain <div> of text is a paragraph. Pasting into empty space makes
        contenteditable produce one, and a div is not a text field, so the block
        becomes uneditable the moment it is saved."""
        inner = m.group(1)
        if re.search(r"<(div|table|figure|ul|ol|dl|section|blockquote)\b", inner):
            return m.group(0)                      # a wrapper, leave it alone
        text = re.sub(r"<br\s*/?>", "", inner).replace("&nbsp;", " ").strip()
        return f"<p>{inner.strip()}</p>" if text else ""

    html = re.sub(r"<div>(.*?)</div>", bare_div, html, flags=re.S)
    html = re.sub(r'<div class="col">\s*</div>\s*', "", html)   # empty leftovers

    # Typing into empty space can leave a bare text node with no element around
    # it. The editor only puts controls on elements, so such text cannot be
    # clicked, labelled or deleted. Wrap any loose run in a paragraph.
    def wrap_loose(m):
        txt = m.group(1)
        return m.group(0) if not txt.replace('&nbsp;', ' ').strip() else f"{m.group(0)[:m.group(0).index(txt)]}<p>{txt.strip()}</p>"
    html = re.sub(r'(?<=</p>)\s*\n\s*([^<\s][^<]*)', lambda m: '\n    <p>' + m.group(1).strip() + '</p>'
                  if m.group(1).replace('&nbsp;', ' ').strip() else m.group(0), html)
    html = re.sub(r"<p>(.*?)</p>", split, html, flags=re.S)
    html = re.sub(r"(&nbsp;|\s)+</p>", "</p>", html)        # trailing spaces
    html = re.sub(r"<p>\s*(<br\s*/?>)?\s*</p>\s*", "", html)  # empty paragraphs
    html = re.sub(r"\n{3,}", "\n\n", html)
    return html


class Handler(http.server.SimpleHTTPRequestHandler):
    def __init__(self, *a, **kw):
        super().__init__(*a, directory=str(ROOT), **kw)

    def log_message(self, fmt, *args):
        # args[0] is an HTTPStatus on error paths, not a string - stringify first
        try:
            first = str(args[0]) if args else ""
        except Exception:
            first = ""
        if "__save" in first:
            sys.stderr.write("  saved\n")

    def log_error(self, fmt, *args):
        try:
            sys.stderr.write("  error: " + (fmt % args) + "\n")
        except Exception:
            sys.stderr.write("  error\n")

    def end_headers(self):
        # nothing from the editor should ever be cached, images included
        self.send_header("Cache-Control", "no-store, must-revalidate")
        super().end_headers()

    def do_GET(self):
        path = urllib.parse.urlparse(self.path).path
        if path.endswith("/"):
            path += "index.html"
        f = ROOT / path.lstrip("/")
        if f.suffix == ".html" and f.exists():
            url = path[:-len("index.html")] if path.endswith("index.html") else path
            frag = FRAGMENT.get(url)
            stamp = (ROOT / "content" / frag).stat().st_mtime if frag else 0
            tag = (f'<script>window.__edFile="content/{frag}";'
                   f'window.__edStamp={stamp!r};</script>') if frag else ""
            bar = (tag + BAR) if frag else ""
            html = f.read_text(encoding="utf-8").replace("</body>", bar + "</body>")
            body = html.encode("utf-8")
            self.send_response(200)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)
            return
        return super().do_GET()

    def do_POST(self):
        if urllib.parse.urlparse(self.path).path != "/__save":
            return self.send_error(404)
        n = int(self.headers.get("Content-Length", 0))
        try:
            data = json.loads(self.rfile.read(n).decode("utf-8"))
            url = data["url"]
            if not url.endswith("/"):
                url = url.rsplit("/", 1)[0] + "/"
            frag = FRAGMENT.get(url)
            if frag is None:
                raise ValueError(f"no content file is mapped to {url}")
            target = ROOT / "content" / frag
            html = normalise(data["html"])
            # A tab opened before the file changed must not clobber the newer one.
            seen = data.get("stamp")
            if target.exists() and seen is not None:
                if abs(target.stat().st_mtime - float(seen)) > 0.001:
                    raise ValueError(
                        "this tab was opened before " + frag + " changed on disk. "
                        "Nothing was saved - reload the page and redo your edit.")
            # Refuse a save that throws away almost everything. A select-all and
            # retype can wipe a page in one keystroke, and there is no undo.
            if target.exists():
                before = len(target.read_text(encoding="utf-8"))
                if before > 400 and len(html) < before * 0.5:
                    raise ValueError(
                        f"this would cut {frag} from {before} to {len(html)} characters. "
                        "Nothing was saved. Edit one box at a time, or ask Claude if "
                        "you meant to replace the whole page.")
                # keep a timestamped copy regardless, so any save is reversible
                import datetime
                bdir = ROOT / "content" / ".backups"
                bdir.mkdir(exist_ok=True)
                stamp = datetime.datetime.now().strftime("%Y%m%d-%H%M%S")
                (bdir / f"{frag}.{stamp}").write_text(
                    target.read_text(encoding="utf-8"), encoding="utf-8")
            target.write_text(html + "\n", encoding="utf-8")
            subprocess.run([sys.executable, "build.py"], cwd=ROOT, check=True,
                           capture_output=True)
            out = json.dumps({"ok": True, "file": f"content/{frag}"})
        except Exception as e:  # report it on the page rather than in the terminal
            out = json.dumps({"ok": False, "error": str(e)})
        body = out.encode()
        self.send_response(200)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)


if __name__ == "__main__":
    # Threaded: a single-threaded server blocks forever on one keep-alive
    # connection, which makes every other request hang.
    class Server(socketserver.ThreadingTCPServer):
        allow_reuse_address = True
        daemon_threads = True

    with Server(("127.0.0.1", PORT), Handler) as srv:
        print(f"Editing at http://localhost:{PORT}   (ctrl-C to stop)")
        print("Pages you can edit:")
        for url in FRAGMENT:
            print(f"   http://localhost:{PORT}{url}")
        srv.serve_forever()
