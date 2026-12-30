"""One-time move: copy the show and its episodes from the old RSS feed, keeping each guid,
so that players treat them as the same episodes and do not list them twice."""
import sys, urllib.request
import xml.etree.ElementTree as ET
from email.utils import parsedate_to_datetime
from html import unescape
import re
from common import ROOT, fetch, load, save, slug, to_cover, to_mp3

IT = "{http://www.itunes.com/dtds/podcast-1.0.dtd}"
url = sys.argv[1]
if not url.startswith(("https://", "http://127.0.0.1")):
    sys.exit("RSSのURLは https で始まるものを指定してください")
with urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": "yofuke-podcast/1.0"}), timeout=60) as r:
    ch = ET.fromstring(r.read()).find("channel")
txt = lambda n, t: (n.findtext(t) or "").strip()
plain = lambda s: unescape(re.sub(r"<[^>]+>", "", re.sub(r"</p>|<br ?/?>", "\n", s))).strip()

show = load(ROOT / "show.json")
show["title"] = txt(ch, "title") or show["title"]
show["author"] = txt(ch, IT + "author") or show["author"]
show["description"] = plain(txt(ch, "description")) or show["description"]
cat = ch.find(IT + "category")
if cat is not None:
    show["category"] = cat.get("text")
    sub = cat.find(IT + "category")
    show["subcategory"] = sub.get("text") if sub is not None else ""
img = ch.find(IT + "image")
if img is not None and img.get("href"):
    raw = ROOT / "covers" / "show.download"
    fetch(img.get("href"), raw); to_cover(raw, ROOT / "covers" / "show.jpg"); raw.unlink()
save(ROOT / "show.json", show)

known = {load(f).get("guid") for f in (ROOT / "episodes").glob("*.json")}
items = sorted(ch.findall("item"), key=lambda i: parsedate_to_datetime(txt(i, "pubDate")))
for n, it in enumerate(items, 1):
    guid = txt(it, "guid")
    if guid in known:
        print("取り込み済み:", txt(it, "title")); continue
    num = txt(it, IT + "episode")
    num = int(num) if num.isdigit() else n
    stem = f"ep{num:03d}"
    if (ROOT / "episodes" / f"{stem}.json").exists():
        old = load(ROOT / "episodes" / f"{stem}.json")
        if old.get("guid"):
            stem += "-" + slug(guid)[:8]
    raw = ROOT / "audio" / f"{stem}.download"
    fetch(it.find("enclosure").get("url"), raw); to_mp3(raw)
    i = it.find(IT + "image")
    if i is not None and i.get("href"):
        raw = ROOT / "covers" / f"{stem}.download"
        fetch(i.get("href"), raw); to_cover(raw, ROOT / "covers" / f"{stem}.jpg"); raw.unlink()
    save(ROOT / "episodes" / f"{stem}.json", {"season": int(txt(it, IT + "season") or 1), "number": num, "title": txt(it, "title"),
         "description": plain(txt(it, "description")),
         "publish_at": parsedate_to_datetime(txt(it, "pubDate")).isoformat(), "guid": guid})
    print("取り込み:", stem, txt(it, "title"))
