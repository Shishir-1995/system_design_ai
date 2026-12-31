"""Generate an allowlisted static site; no repository-wide copying."""
import ast
import html
import json
import re
import shutil
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "_site"
ESC = html.escape

def write(path, text):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")

def copy(src, dst):
    dst.parent.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(src, dst)

def shell(title, body, prefix=""):
    return f"""<!doctype html><html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{ESC(title)} | System Design AI</title>
<link rel="stylesheet" href="{prefix}assets/style.css">
<link rel="stylesheet" href="{prefix}assets/portal.css"></head><body><main>{body}</main></body></html>"""

def inline(text):
    text = ESC(text)
    text = re.sub(r"`([^`]+)`", r"<code>\1</code>", text)
    return re.sub(r"\*\*([^*]+)\*\*", r"<strong>\1</strong>", text)

def render_doc(text):
    """Render the headings, lists, code and paragraphs used in the lab docs safely."""
    out, block, list_kind = [], None, None
    for line in text.splitlines():
        if line.startswith("```"):
            if list_kind:
                out.append(f"</{list_kind}>"); list_kind = None
            if block is None:
                block = []
            else:
                out.append("<pre><code>" + ESC("\n".join(block)) + "</code></pre>")
                block = None
            continue
        if block is not None:
            block.append(line); continue
        item = re.match(r"^(?:([-*]) |(\d+)\. )(.*)$", line)
        kind = ("ul" if item.group(1) else "ol") if item else None
        if list_kind and list_kind != kind:
            out.append(f"</{list_kind}>"); list_kind = None
        if item:
            if not list_kind:
                out.append(f"<{kind}>"); list_kind = kind
            out.append("<li>" + inline(item.group(3)) + "</li>")
        elif line.startswith("#"):
            heading = re.match(r"^(#{1,6}) (.*)$", line)
            if heading:
                level = len(heading.group(1))
                out.append(f"<h{level}>{inline(heading.group(2))}</h{level}>")
        elif line.strip():
            out.append("<p>" + inline(line) + "</p>")
    if list_kind: out.append(f"</{list_kind}>")
    if block is not None: out.append("<pre><code>" + ESC("\n".join(block)) + "</code></pre>")
    return "\n".join(out)

def main():
    if OUT.exists(): shutil.rmtree(OUT)
    OUT.mkdir()
    for name in ("style.css", "app.js", "load.js", "load.css"):
        copy(ROOT / "common/assets" / name, OUT / "assets" / name)
    for name in ("portal.css", "client.js", "worker.mjs", "bridge.py"):
        copy(ROOT / "pages" / name, OUT / "assets" / name)
    for name in ("__init__.py", "labkit.py", "loadsim.py"):
        copy(ROOT / "common" / name, OUT / "common" / name)
    cards = []
    for lab in sorted((ROOT / "labs").iterdir()):
        if not lab.is_dir() or not (lab / "frontend/spec.json").is_file(): continue
        if not re.fullmatch(r"\d+_[a-z0-9_]+", lab.name):
            raise ValueError(f"Unexpected lab directory: {lab.name}")
        spec = json.loads((lab / "frontend/spec.json").read_text())
        classes = [n.name for n in ast.parse((lab / "backend.py").read_text()).body
                   if isinstance(n, ast.ClassDef) and any(isinstance(b, ast.Name) and b.id == "Lab" for b in n.bases)]
        if len(classes) != 1: raise ValueError(f"{lab.name}: expected one Lab subclass")
        dest = OUT / "labs" / lab.name
        copy(lab / "backend.py", dest / "backend.py")
        copy(lab / "frontend/spec.json", dest / "spec.json")
        write(dest / "manifest.json", json.dumps({"class_name": classes[0]}))
        page = (lab / "frontend/index.html").read_text()
        page = page.replace('href="/assets/style.css"', 'href="../../assets/style.css"><link rel="stylesheet" href="../../assets/portal.css"')
        page = page.replace('<script defer src="/assets/app.js"></script>', '<script defer src="../../assets/client.js"></script><script defer src="../../assets/app.js"></script>')
        page = page.replace('href="/assets/load.css"', 'href="../../assets/load.css"')
        page = page.replace('src="/assets/load.js"', 'src="../../assets/load.js"')
        page = page.replace("<main>", '<main><nav class="site-nav"><a href="../../">← All labs</a><span>Browser simulation</span></nav><p class="notice">Runs the original Python model in your browser. Data stays in this tab and is reset on reload.</p>', 1)
        page = page.replace('<h2>Experiment controls</h2>', '<nav class="lab-links"><a href="guide.html">Lab guide</a><a href="architecture.html">Architecture</a><a href="faq.html">Interview FAQs</a></nav><h2>Experiment controls</h2>')
        page = page.replace("Latest API response", "Latest simulation response").replace("Connecting…", "Loading Python runtime…")
        page = page.replace("Local learning simulation.", "In-browser learning simulation.")
        write(dest / "index.html", page)
        for src, output in (("README.md", "guide.html"), ("ARCHITECTURE.md", "architecture.html"), ("FAQ.md", "faq.html")):
            doc = render_doc((lab / src).read_text())
            write(dest / output, shell(spec["title"], f'<nav class="site-nav"><a href="../../">← All labs</a><a href="./">Open experiment</a></nav><article class="doc">{doc}</article>', "../../"))
        cards.append(f"""<article class="card lab-card"><h3>{ESC(spec['title'])}</h3>
<p>{ESC(spec['subtitle'])}</p><div class="topics">{ESC(' · '.join(spec['flow']))}</div>
<a href="labs/{lab.name}/">Open lab →</a></article>""")
    if not cards: raise ValueError("No labs found")
    body = f"""<nav class="site-nav"><a href="./">System Design AI</a><span>{len(cards)} hands-on labs</span></nav>
<section class="hero-intro"><h1>Learn system design by doing.</h1>
<p>Explore distributed systems through interactive experiments. Run requests, model load, diagnose faults, and inspect state and traces.</p>
<p class="notice">No installation, accounts or API keys. Each lab runs an isolated educational Python simulation on your device.</p></section>
<section aria-label="System design labs" class="catalog">{''.join(cards)}</section>
<footer>Educational simulations, not production infrastructure. State is in-memory and local to each browser tab.</footer>"""
    write(OUT / "index.html", shell("Interactive labs", body))
    write(OUT / ".nojekyll", "")
    print(f"Built {len(cards)} labs in {OUT}")

if __name__ == "__main__":
    main()
