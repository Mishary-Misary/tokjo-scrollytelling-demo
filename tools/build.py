#!/usr/bin/env python3
"""AD1998-Tokjo の公開データから data/map.js と index.html を作る。

使い方: python3 -I tools/build.py <AD1998-Tokjo のチェックアウト>
"""
import html
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SRC = Path(sys.argv[1]).resolve() / "tokyo-incident-map"
data = json.loads((SRC / "wikidot/tools/data.json").read_text(encoding="utf-8"))
esc = html.escape


def layer(name):
    return (SRC / f"svg/layers/{name}.svg").read_text(encoding="utf-8").split("]]></style>")[-1]


def paths(body):
    return "".join(re.findall(r"<path[^>]*?\sd='([^']*)'", body))


def map_data():
    out = {k: paths(layer(n)) for k, n in
           (("land", "01-land"), ("coast", "02-coast"), ("border", "03-border"), ("rail", "04-rail"))}
    dots = layer("11-dots")
    groups = {}
    for gid, body in re.findall(r"<g id='dots-(\w+)'[^>]*>(.*?)</g>", dots, re.S):
        groups[gid] = re.findall(r"<path class='dots-(k\d)' d='([^']*)'", body)
    out["dots"] = [{"id": l["id"], "from": l["from"], "paths": groups.get(l["id"], [])} for l in data["layers"]]
    out["melt"] = [m["pts"] for m in data["melt"]]
    out["zones"] = data["zones"]
    out["markers"] = data["markers"]
    out["chapters"] = [
        {k: c[k] for k in ("time", "clock", "area", "status", "title", "countText", "rate", "bounds", "flags", "events")}
        for c in data["chapters"]]
    return out


def source_links(keys):
    items = []
    for k in keys:
        s = data["sources"][k]
        label = esc(s["label"])
        items.append(f'<a href="{esc(s["url"])}">{label}</a>' if s.get("url") else f"<span>{label}</span>")
    return "".join(f"<li>{i}</li>" for i in items)


def steps():
    out = []
    total = len(data["chapters"]) - 1
    for c in data["chapters"][1:]:
        i = c["i"]
        head = f'<p class="headline">{esc(c["headline"])}</p>' if c.get("headline") else ""
        places = "、".join(esc(e["name"].replace("｜", "：")) for e in c["events"])
        places = f'<p class="places">地点　{places}</p>' if places else ""
        part = f'{esc(c["part"])}　' if c.get("part") else ""
        out.append(f'''        <li class="step" id="ch-{i}" data-i="{i}">
          <article class="card" aria-labelledby="ch-{i}-t">
            <p class="meta">{part}{i} / {total}</p>
            <p class="clock">{esc(c["clock"])}</p>
            <h3 id="ch-{i}-t">{esc(c["title"])}</h3>
            {head}
            <p class="body-long">{esc(c["body"])}</p>
            {places}
            <div class="basis"><span>根拠</span><ul>{source_links(c["basis"])}</ul></div>
          </article>
        </li>''')
    return "\n".join(out)


def source_list():
    out = []
    for s in data["sources"].values():
        if not s.get("url"):
            continue
        author = f'（{esc(s["author"])}）' if s.get("author") else ""
        out.append(f'          <li><a href="{esc(s["url"])}">{esc(s["title"])}</a>{author}</li>')
    return "\n".join(out)


template = (ROOT / "tools/template.html").read_text(encoding="utf-8")
page = (template.replace("{{LEAD}}", esc(data["chapters"][0]["body"]))
        .replace("{{STEPS}}", steps())
        .replace("{{SOURCES}}", source_list()))
(ROOT / "index.html").write_text(page, encoding="utf-8")
(ROOT / "data/map.js").write_text(
    "/* tools/build.py が生成。手で編集しない */\nwindow.MAP=" +
    json.dumps(map_data(), ensure_ascii=False, separators=(",", ":")) + ";\n", encoding="utf-8")
print("index.html", (ROOT / "index.html").stat().st_size, "/ data/map.js", (ROOT / "data/map.js").stat().st_size)
