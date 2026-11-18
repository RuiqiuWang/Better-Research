"""Render a source-grounded explanation map as portable HTML (stdlib only)."""
import argparse
from html import escape
import json
from pathlib import Path
from uuid import uuid4


def render(data, fragment=False):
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
    labels, cards = [], []
    prefix = "br-" + uuid4().hex[:12]
    for i, node in enumerate(nodes):
        key = field(node, "id")
        if key in index:
            raise ValueError("Duplicate node ID: " + key)
        index[key] = i
        label = field(node, "label")
        labels.append(label)
        source = field(node, "source") if node.get("source") else ""
        cards.append(f'<details id="{prefix}-{i}"><summary>{i+1}. {label}</summary>'
                     f'<p>{field(node, "detail")}</p><small>{source}</small></details>')
    links = []
    for edge in data["edges"]:
        a, b = (index[field(edge, k)] for k in ("from", "to"))
        links.append((a, b, field(edge, "label")))
    # Each dependency has its own lane so branches and backward edges remain visible.
    width = 235 + 18 * len(links)
    height = 72 * len(nodes)
    paths, buttons, legend = [], [], []
    for j, (a, b, label) in enumerate(links):
        if a == b:
            raise ValueError("Represent iteration using distinct stages")
        x, y, z = 213 + 18*j, 72*a + 29, 72*b + 43
        paths.append(f'<path d="M194 {y} H{x} V{z} H194" marker-end="url(#{prefix}-arrow)"><title>{label}</title></path>')
        legend.append(f'<li>{labels[a]} → {labels[b]} · {label}</li>')
    for i, label in enumerate(labels):
        buttons.append(f'<a href="#{prefix}-{i}"><title>{label}</title><rect x="3" y="{72*i+8}" width="189" height="54" rx="8"/>'
                       f'<text x="13" y="{72*i+40}">{i+1}. {escape(nodes[i]["label"][:14])}</text></a>')
    diagram = f'''<section id="{prefix}" class="br-map"><h2>{title}</h2>
<div style="overflow:auto"><svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" aria-label="{title}">
<defs><marker id="{prefix}-arrow" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="6" markerHeight="6" orient="auto"><path d="M0 0 L10 5 L0 10z" fill="#39756b"/></marker></defs>
<g fill="none" stroke="#39756b" stroke-width="2">{''.join(paths)}</g>
<g fill="#e3f3ef" stroke="#39756b">{''.join(buttons)}</g></svg></div><ul>{''.join(legend)}</ul>{''.join(cards)}</section>'''
    style = '<style>.br-map{font:16px/1.6 system-ui,sans-serif}.br-map svg text{fill:#173c35;stroke:none;font-size:14px}.br-map summary,.br-map svg a{cursor:pointer}.br-map details{padding:.65em;border-bottom:1px solid #99ada9}.br-map p{white-space:pre-line}.br-map small{color:inherit}</style>'
    script = f"""<script>(()=>{{const root=document.getElementById('{prefix}');root.querySelectorAll('svg a').forEach(a=>a.addEventListener('click',e=>{{e.preventDefault();const d=root.querySelector(a.getAttribute('href'));d.open=true;d.querySelector('summary').focus();d.scrollIntoView({{block:'nearest'}});}}));}})();</script>"""
    content = style + diagram + script
    if fragment:
        return content
    return ('<!doctype html><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">'
            f'<title>{title}</title><main style="max-width:56rem;margin:auto;padding:1rem">{content}</main>')


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("input", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("--fragment", action="store_true")
    args = parser.parse_args()
    if args.input.resolve() == args.output.resolve():
        parser.error("Choose a separate output file")
    try:
        page = render(json.loads(args.input.read_text(encoding="utf-8-sig")), args.fragment)
    except (ValueError, TypeError, KeyError, AttributeError) as exc:
        parser.error(str(exc))
    args.output.write_text(page, encoding="utf-8")
