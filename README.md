# nicjofre.github.io

Personal site. Plain HTML, no build step, no dependencies — edit the files and push.

- `index.html` — the site, currently the write-up *Distance from the human*
- `.nojekyll` — tells GitHub Pages to serve the files as-is rather than running Jekyll

A resume page would go at `resume/index.html`, served at `/resume/`.

## Editing

Prose lives in `content/*.html` as bare fragments. The stylesheet, the left rail and the
page list live once in `build.py`. After editing, run:

    python3 build.py

That regenerates `index.html`, `about/index.html` and `human-writing/*/index.html`.
Then commit and push; GitHub Pages rebuilds in about 20 seconds.

To add a section: write `content/<slug>.html`, then flip its row in `PAGES`/`WRITING`
in `build.py` to point at the file and set written to True.
