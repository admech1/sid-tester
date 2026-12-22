"""Joins app.html, engine.js and ui.js into one file that opens by double-clicking."""
from pathlib import Path
d = Path(__file__).resolve().parent
h = (d / 'app.html').read_text(encoding='utf-8')
for tag, f in (('/*ENGINE*/', 'engine.js'), ('/*UI*/', 'ui.js')):
    js = (d / f).read_text(encoding='utf-8')
    assert '</script' not in js
    h = h.replace(tag, '\n' + js)
(d.parent / 'sid-chip-compare.html').write_text(h, encoding='utf-8')
