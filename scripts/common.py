import json, os, re, subprocess, urllib.request
from pathlib import Path

ROOT = Path(os.environ.get("PODCAST_ROOT", Path(__file__).resolve().parent.parent))

def fetch(url, dest):
    """Download to a temporary name first, so a failed download never leaves a broken file."""
    dest = Path(dest)
    dest.parent.mkdir(parents=True, exist_ok=True)
    tmp = dest.with_name(dest.name + ".part")
    req = urllib.request.Request(url, headers={"User-Agent": "yofuke-podcast/1.0"})
    with urllib.request.urlopen(req, timeout=120) as r, open(tmp, "wb") as f:
        while chunk := r.read(1 << 16):
            f.write(chunk)
    if tmp.stat().st_size < 1000:
        tmp.unlink()
        raise RuntimeError(f"ダウンロードしたファイルが小さすぎます: {dest.name}")
    tmp.rename(dest)

def to_mp3(path):
    """Spotify wants MP3. Convert anything else (old hosts often serve m4a)."""
    path = Path(path)
    codec = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "a:0", "-show_entries",
                            "stream=codec_name", "-of", "csv=p=0", str(path)],
                           capture_output=True, text=True, check=True).stdout.strip().strip(",")
    out = path.with_suffix(".mp3")
    if codec == "mp3":
        if path != out:
            path.rename(out)
        return out
    tmp = path.with_name(path.stem + ".conv.mp3")
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", str(path), "-vn", "-b:a", "192k", str(tmp)], check=True)
    path.unlink()
    tmp.rename(out)
    return out

def to_cover(src, dest, size=3000):
    """Square JPEG, 1400-3000 px, no alpha."""
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", str(src), "-vf",
                    f"scale='min(max(iw,1400),{size})':-2,crop='min(iw,ih)':'min(iw,ih)',format=yuvj420p",
                    "-frames:v", "1", "-q:v", "3", str(dest)], check=True)

def duration(path):
    out = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(path)],
                         capture_output=True, text=True, check=True).stdout
    return round(float(out))

def load(p):
    return json.loads(Path(p).read_text(encoding="utf-8"))

def save(p, data):
    Path(p).write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

def slug(text):
    return re.sub(r"[^A-Za-z0-9_-]+", "", text)
