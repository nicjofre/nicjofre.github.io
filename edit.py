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

BAR = """
<style>
#edbar{position:fixed;left:0;right:0;bottom:0;z-index:99;display:flex;gap:14px;align-items:center;
  padding:11px 18px;background:#1A1A1A;color:#fff;font:14px/1.4 -apple-system,Helvetica,Arial,sans-serif}
#edbar b{font-weight:600}
#edbar .sp{flex:1}
#edbar button{appearance:none;border:0;border-radius:4px;padding:7px 15px;cursor:pointer;
  font:inherit;font-weight:600;background:#fff;color:#1A1A1A}
#edbar button[disabled]{opacity:.45;cursor:default}
#edbar .msg{opacity:.75}
body{padding-bottom:58px}
main[contenteditable="true"]{outline:none}
main[contenteditable="true"]:focus-within{box-shadow:-18px 0 0 -16px #CFCFCF}
figure{position:relative}
figure::after{content:"locked";position:absolute;top:-9px;left:0;font:10px/1 ui-monospace,monospace;
  letter-spacing:.08em;color:#C4C4C4;text-transform:uppercase}
</style>
<div id="edbar">
  <b>Edit mode</b>
  <span class="msg" id="edmsg">click into the text and type</span>
  <span class="sp"></span>
  <button id="edsave" disabled>Save</button>
</div>
<script>
(function(){
  var main = document.querySelector('main');
  var save = document.getElementById('edsave');
  var msg  = document.getElementById('edmsg');
  if(!main) return;
  main.setAttribute('contenteditable','true');
  main.setAttribute('spellcheck','true');
  // protect the charts from stray keystrokes
  main.querySelectorAll('figure').forEach(function(f){ f.setAttribute('contenteditable','false'); });
  var dirty = false;
  main.addEventListener('input', function(){
    dirty = true; save.disabled = false; msg.textContent = 'unsaved changes';
  });
  window.addEventListener('beforeunload', function(e){ if(dirty){ e.preventDefault(); e.returnValue=''; } });
  save.addEventListener('click', function(){
    var clone = main.cloneNode(true);
    clone.querySelectorAll('.pagenav').forEach(function(n){ n.remove(); });
    clone.querySelectorAll('[contenteditable]').forEach(function(n){ n.removeAttribute('contenteditable'); });
    save.disabled = true; msg.textContent = 'saving...';
    fetch('/__save', {method:'POST', headers:{'Content-Type':'application/json'},
      body: JSON.stringify({url: location.pathname, html: clone.innerHTML.trim()})})
      .then(function(r){ return r.json(); })
      .then(function(d){
        if(d.ok){ dirty=false; msg.textContent='saved to '+d.file+' - reloading'; location.reload(); }
        else { msg.textContent='error: '+d.error; save.disabled=false; }
      })
      .catch(function(e){ msg.textContent='error: '+e; save.disabled=false; });
  });
})();
</script>
"""


class Handler(http.server.SimpleHTTPRequestHandler):
    def __init__(self, *a, **kw):
        super().__init__(*a, directory=str(ROOT), **kw)

    def log_message(self, fmt, *args):
        if "__save" in (args[0] if args else ""):
            sys.stderr.write("  saved\n")

    def do_GET(self):
        path = urllib.parse.urlparse(self.path).path
        if path.endswith("/"):
            path += "index.html"
        f = ROOT / path.lstrip("/")
        if f.suffix == ".html" and f.exists():
            html = f.read_text(encoding="utf-8").replace("</body>", BAR + "</body>")
            body = html.encode("utf-8")
            self.send_response(200)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.send_header("Content-Length", str(len(body)))
            self.send_header("Cache-Control", "no-store")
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
            target.write_text(data["html"] + "\n", encoding="utf-8")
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
    socketserver.TCPServer.allow_reuse_address = True
    with socketserver.TCPServer(("127.0.0.1", PORT), Handler) as srv:
        print(f"Editing at http://localhost:{PORT}   (ctrl-C to stop)")
        print("Pages you can edit:")
        for url in FRAGMENT:
            print(f"   http://localhost:{PORT}{url}")
        srv.serve_forever()
