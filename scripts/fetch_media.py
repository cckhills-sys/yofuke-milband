"""Step 1: pull audio and cover art named in episodes/*.json into the repository."""
import sys
from common import ROOT, fetch, load, save, to_cover, to_mp3

failed = False
for f in sorted((ROOT / "episodes").glob("*.json")):
    ep, changed = load(f), False
    audio, cover = ROOT / "audio" / f"{f.stem}.mp3", ROOT / "covers" / f"{f.stem}.jpg"
    try:
        if not audio.exists():
            if not ep.get("audio_url"):
                raise RuntimeError("音声ファイルも audio_url もありません")
            raw = ROOT / "audio" / f"{f.stem}.download"
            fetch(ep["audio_url"], raw)
            to_mp3(raw)
            print("音声を保存:", audio.name)
        if not cover.exists() and ep.get("cover_url"):
            raw = ROOT / "covers" / f"{f.stem}.download"
            fetch(ep["cover_url"], raw)
            to_cover(raw, cover)
            raw.unlink()
            print("カバーを保存:", cover.name)
        # The links expire and are private to the account, so drop them once used.
        for k in ("audio_url", "cover_url"):
            if ep.pop(k, None):
                changed = True
        if changed:
            save(f, ep)
    except Exception as e:
        failed = True
        print(f"::error::{f.name}: {type(e).__name__}: {e}")
sys.exit(1 if failed else 0)
