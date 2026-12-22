#!/usr/bin/env python3
"""Build the standalone index.html.

  python build.py            use data/wah_cantt.json if it exists
  python build.py --fetch    download fresh OpenStreetMap data first
"""
import json
import sys
from pathlib import Path

from wahmap.demo import demo_data
from wahmap.osm import BBOX, convert, download, query

ROOT = Path(__file__).parent
DATA = ROOT / "data" / "wah_cantt.json"


def embed(value):
    return json.dumps(value, ensure_ascii=False,
                      separators=(",", ":")).replace("<", "\\u003c")


def main():
    if "--fetch" in sys.argv:
        data = convert(download())
        if not data["roads"]:
            sys.exit("Download returned no roads; nothing changed.")
        DATA.parent.mkdir(exist_ok=True)
        DATA.write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")
    data = json.loads(DATA.read_text(encoding="utf-8")) if DATA.exists() else None
    html = (ROOT / "web" / "template.html").read_text(encoding="utf-8")
    config = {"bbox": BBOX, "query": query(), "demo": demo_data()}
    html = html.replace("__CONFIG__", embed(config)).replace("__MAPDATA__", embed(data))
    (ROOT / "index.html").write_text(html, encoding="utf-8")
    print("index.html built:", f"{len(data['roads'])} roads, {len(data['pois'])} places"
          if data else "no embedded map yet (the page will offer to download it)")


if __name__ == "__main__":
    main()
