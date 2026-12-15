"""Standalone HTML assets. Untrusted input reaches only escaped text and attributes."""

from html import escape

CREDIT = "Made with ❤️ Hamid"
PROJECT_URL = "https://github.com/hamidtech/android-evolution-toolkit"
CSS = """
:root {color-scheme:light; background:#f2f3ee; color:#172625; font:16px/1.55 system-ui,sans-serif}
body {max-width:1080px; margin:auto; padding: clamp(18px,5vw,60px)}
header {border-top:5px solid #297970; margin-bottom:2rem; padding-top:1.1rem}
header a,footer a {color:#286358}
h1 {font-size:clamp(2.2rem,6vw,4.2rem); line-height:1; margin:.5rem 0; letter-spacing:-.06em}
h2 {font-size:1.45rem; margin:1.4rem 0 .7rem}
section,article {background:#fff; padding:1rem 1.3rem; border:1px solid #dce4df; border-radius:12px}
article {margin:.7rem 0}
ul {padding-left:1.2rem}
a {color:#095747}
a:focus-visible, button:focus-visible,input:focus-visible,summary:focus-visible {outline:3px solid #2359a0; outline-offset:3px}
label {font-weight:650}
input,button {font:inherit; padding:.6rem .85rem; border:1px solid #6d8f87; border-radius:7px}
button {background:#145e52; color:#fff; cursor:pointer; margin:.15rem .4rem .15rem 0}
input {max-width:90%}
details {padding:.6rem 0; border-bottom:1px solid #dce4df}
summary {cursor:pointer}
small,.quiet {color:#4c605b}
footer {border-top:1px solid #c9d5d0; margin-top:2rem; padding-top:1rem}
[hidden] {display:none !important}
"""
_FILTER = """
const filter = document.querySelector('[data-filter]');
if (filter) filter.addEventListener('input', () => {
  const term = filter.value.trim().toLowerCase();
  for (const item of document.querySelectorAll('[data-searchable]')) {
    item.hidden = !item.textContent.toLowerCase().includes(term);
  }
});
"""


def text(value) -> str:
    return escape(str(value), quote=True)


def page(title: str, body: str, script: str = _FILTER, *, styles: str = "") -> str:
    return f"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<meta http-equiv="Content-Security-Policy" content="default-src 'none'; style-src 'unsafe-inline'; script-src 'unsafe-inline'; form-action 'none'; base-uri 'none'">
<title>{text(title)} · AET</title>
<style>{CSS}{styles}</style>
</head>
<body>
<header><a href="/"><strong>Android Evolution Toolkit</strong></a><h1>{text(title)}</h1></header>
<main>{body}</main>
<footer>{CREDIT} · <a href="{PROJECT_URL}">Project and attribution</a></footer>
<script>{script}</script>
</body></html>
"""
