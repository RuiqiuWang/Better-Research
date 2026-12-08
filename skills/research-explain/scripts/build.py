"""Render a source-grounded explanation map as portable HTML (stdlib only)."""
import argparse
from base64 import b64encode
from html import escape
import json
from pathlib import Path
from uuid import uuid4


def figure_markup(path, title):
    if path is None:
        return ""
    data = path.read_bytes()
    if data.startswith(b"\x89PNG\r\n\x1a\n"):
        kind = "png"
    elif data.startswith(b"\xff\xd8\xff"):
        kind = "jpeg"
    elif data.startswith(b"RIFF") and data[8:12] == b"WEBP":
        kind = "webp"
    else:
        raise ValueError("Figure must be a PNG, JPEG, or WebP image")
    encoded = b64encode(data).decode("ascii")
    return f'<figure class="br-figure"><img src="data:image/{kind};base64,{encoded}" alt="{title}"></figure>'


def render(data, fragment=False, figure=None):
    def field(obj, key):
        value = obj.get(key)
        if not isinstance(value, str) or not value.strip():
            raise ValueError(f"Expected nonempty text for {key}")
        return escape(value)

    title = field(data, "title")
    nodes = data["nodes"]
    if not isinstance(nodes, list) or not nodes:
        raise ValueError("Provide at least one node")
    index = {}
    cards, buttons = [], []
    prefix = "br-" + uuid4().hex[:12]
    visuals = {"frames", "depth", "geometry", "result", "operation"}
    for i, node in enumerate(nodes):
        key = field(node, "id")
        if key in index:
            raise ValueError("Duplicate node ID: " + key)
        index[key] = i
        label = field(node, "label")
        source = field(node, "source") if node.get("source") else ""
        visual = node.get("visual", "operation")
        if visual not in visuals:
            raise ValueError(f"Unknown visual: {visual}")
        caption = field(node, "caption") if node.get("caption") else ""
        buttons.append(f'<button type="button" aria-pressed="false" aria-controls="{prefix}-{i}">'
                       f'<span aria-hidden="true" class="br-art {visual}"><i></i><b></b></span>'
                       f'<strong>{label}</strong><small>{caption}</small></button>')
        cards.append(f'<article id="{prefix}-{i}"><h3>{label}</h3>'
                     f'<p>{field(node, "detail")}</p><small>{source}</small></article>')
    links = []
    relations = [[] for _ in nodes]
    for edge in data["edges"]:
        a, b = (index[field(edge, k)] for k in ("from", "to"))
        label = field(edge, "label")
        links.append((a, b, edge["label"]))
        relations[a].append(f'<li>→ {field(nodes[b], "label")} · {label}</li>')
    for i, outgoing in enumerate(relations):
        if outgoing:
            cards[i] = cards[i].replace("</article>", "<ul>" + "".join(outgoing) + "</ul></article>")

    # Put dependencies in separate columns and parallel stages in the same column.
    ranks = {}
    while len(ranks) < len(nodes):
        pending = [i for i in range(len(nodes)) if i not in ranks]
        ready = [i for i in pending if all(a in ranks for a,b,_ in links if b == i and a != i)]
        for i in ready or pending[:1]:
            ranks[i] = max((ranks[a] + 1 for a,b,_ in links if b == i and a in ranks), default=0)
    columns = [[] for _ in range(max(ranks.values()) + 1)]
    for i, button in enumerate(buttons):
        columns[ranks[i]].append(button.replace('<button ', f'<button data-node="{i}" ', 1))
    lanes = "".join('<div class="br-lane">' + "".join(col) + "</div>" for col in columns)
    assets = Path(__file__).resolve().parents[1] / "assets"
    css = (assets / "map.css").read_text(encoding="utf8")
    js = (assets / "map.js").read_text(encoding="utf8")
    edges = json.dumps(links).replace("<", "\\u003c")
    content = f'''<style>{css}</style><section id="{prefix}" class="br-map">
<h2>{title}</h2>{figure_markup(figure, title)}<div class="br-scroll"><div class="br-board">
<svg aria-hidden="true"><defs><marker id="{prefix}-arrow" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="5" markerHeight="5" orient="auto"><path d="M0 0 L10 5 L0 10z"/></marker></defs><g></g></svg>
{lanes}</div></div><div class="br-reader" aria-live="polite">{"".join(cards)}</div></section>
<script>(()=>{{const root=document.getElementById("{prefix}");const edges={edges};{js}}})();</script>'''
    if fragment:
        return content
    return ('<!doctype html><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">'
            f'<title>{title}</title><body style="margin:0;background:#f1f4fa"><main style="max-width:84rem;margin:auto;padding:clamp(.5rem,3vw,2.5rem)">{content}</main>')


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("input", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("--fragment", action="store_true")
    parser.add_argument("--figure", type=Path, help="Embed the current topic's overview image")
    parser.add_argument("--paper", action="store_true", help="Require a custom figure for a paper note")
    args = parser.parse_args()
    if args.paper and args.figure is None:
        parser.error("--paper requires --figure with the new paper explanation image")
    inputs = [args.input] + ([args.figure] if args.figure else [])
    if args.output.resolve() in [path.resolve() for path in inputs]:
        parser.error("Choose a separate output file")
    try:
        page = render(json.loads(args.input.read_text(encoding="utf-8-sig")), args.fragment, args.figure)
    except (ValueError, TypeError, KeyError, AttributeError, OSError) as exc:
        parser.error(str(exc))
    args.output.write_text(page, encoding="utf-8")
