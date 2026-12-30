"""Step 2: build public/ (feed.xml, page, media) from episodes whose publish time has come."""
import html, os, shutil, sys
from datetime import datetime, timezone
from email.utils import format_datetime
from xml.sax.saxutils import escape, quoteattr
from common import ROOT, duration, load

show = load(ROOT / "show.json")
base = (os.environ.get("SITE_URL") or show.get("site_url") or "").rstrip("/")
if not base.startswith("https://"):
    sys.exit("SITE_URL が https で始まっていません")
now = datetime.fromisoformat(os.environ["NOW"]) if os.environ.get("NOW") else datetime.now(timezone.utc)
out = ROOT / "public"
shutil.rmtree(out, ignore_errors=True)
(out / "audio").mkdir(parents=True)
(out / "covers").mkdir()

eps, guids = [], set()
for f in sorted((ROOT / "episodes").glob("*.json")):
    ep = load(f)
    if ep.get("draft"):
        print("下書き（配信しない）:", ep["title"])
        continue
    when = datetime.fromisoformat(ep["publish_at"])
    if when.tzinfo is None:
        sys.exit(f"{f.name}: publish_at に時差（+09:00）がありません")
    if when > now:
        print("公開待ち:", ep["title"], ep["publish_at"])
        continue
    audio = ROOT / "audio" / f"{f.stem}.mp3"
    if not audio.exists():
        print(f"::warning::{f.name}: 音声がないため今回は載せません")
        continue
    guid = ep.get("guid") or f"yofuke-milband-{f.stem}"
    if guid in guids:
        sys.exit(f"{f.name}: guid が重複しています")
    guids.add(guid)
    eps.append((when, f.stem, guid, ep, audio))
if not eps:
    sys.exit("公開できる話が1つもないため中止します")
eps.sort(key=lambda e: e[0], reverse=True)

show_cover = ROOT / show["cover"]
if not show_cover.exists():
    sys.exit("番組カバー画像がありません: " + show["cover"])
shutil.copy(show_cover, out / "covers" / "show.jpg")

items, cards = [], []
for when, stem, guid, ep, audio in eps:
    shutil.copy(audio, out / "audio" / audio.name)
    url = f"{base}/audio/{audio.name}"
    cover = ROOT / "covers" / f"{stem}.jpg"
    img = ""
    if cover.exists():
        shutil.copy(cover, out / "covers" / cover.name)
        img = f"\n      <itunes:image href={quoteattr(f'{base}/covers/{cover.name}')}/>"
    num = f"\n      <itunes:episode>{int(ep['number'])}</itunes:episode>" if ep.get("number") else ""
    if ep.get("season"):
        num += f"\n      <itunes:season>{int(ep['season'])}</itunes:season>"
    items.append(f"""    <item>
      <title>{escape(ep['title'])}</title>
      <description>{escape(ep.get('description', ''))}</description>
      <guid isPermaLink="false">{escape(guid)}</guid>
      <pubDate>{format_datetime(when)}</pubDate>
      <enclosure url={quoteattr(url)} length="{audio.stat().st_size}" type="audio/mpeg"/>
      <itunes:duration>{duration(audio)}</itunes:duration>
      <itunes:explicit>false</itunes:explicit>
      <itunes:episodeType>full</itunes:episodeType>{num}{img}
    </item>""")
    cards.append(f"<article><h2>{html.escape(ep['title'])}</h2><p>{html.escape(ep.get('description', ''))}</p>"
                 f"<audio controls preload='none' src='audio/{audio.name}'></audio></article>")

sub = f"<itunes:category text={quoteattr(show['subcategory'])}/>" if show.get("subcategory") else ""
owner = ""
if show.get("owner_email"):
    owner = (f"\n    <itunes:owner><itunes:name>{escape(show['author'])}</itunes:name>"
             f"<itunes:email>{escape(show['owner_email'])}</itunes:email></itunes:owner>")
nl = "\n"
(out / "feed.xml").write_text(f"""<?xml version="1.0" encoding="UTF-8"?>
<rss version="2.0" xmlns:itunes="http://www.itunes.com/dtds/podcast-1.0.dtd" xmlns:atom="http://www.w3.org/2005/Atom">
  <channel>
    <title>{escape(show['title'])}</title>
    <link>{escape(base)}/</link>
    <atom:link href={quoteattr(base + '/feed.xml')} rel="self" type="application/rss+xml"/>
    <description>{escape(show['description'])}</description>
    <language>{escape(show['language'])}</language>
    <lastBuildDate>{format_datetime(eps[0][0])}</lastBuildDate>
    <itunes:author>{escape(show['author'])}</itunes:author>{owner}
    <itunes:type>episodic</itunes:type>
    <itunes:explicit>{str(bool(show.get('explicit'))).lower()}</itunes:explicit>
    <itunes:category text={quoteattr(show['category'])}>{sub}</itunes:category>
    <itunes:image href={quoteattr(base + '/covers/show.jpg')}/>
    <image><url>{escape(base)}/covers/show.jpg</url><title>{escape(show['title'])}</title><link>{escape(base)}/</link></image>
{nl.join(items)}
  </channel>
</rss>
""", encoding="utf-8")
(out / "index.html").write_text(f"""<!doctype html><html lang="ja"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>{html.escape(show['title'])}</title><link rel="alternate" type="application/rss+xml" href="feed.xml">
<style>body{{margin:0 auto;max-width:640px;padding:24px;background:#12101c;color:#f3ead9;font:16px/1.7 sans-serif}}img{{width:100%;max-width:320px;border-radius:12px}}audio{{width:100%}}article{{margin:32px 0}}h2{{font-size:18px}}</style>
<img src="covers/show.jpg" alt=""><h1>{html.escape(show['title'])}</h1><p>{html.escape(show['description'])}</p>{''.join(cards)}</html>
""", encoding="utf-8")
print(f"feed.xml を作成: {len(eps)}話")
