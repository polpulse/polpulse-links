from html import escape
import json
from pathlib import Path
import re
import subprocess
from urllib.request import urlopen

root = Path(__file__).resolve().parent
page = root / "index.html"
before, body = page.read_text(encoding="utf8").split("<!-- videos:start -->")
_, after = body.split("<!-- videos:end -->")
data = subprocess.check_output([
    "yt-dlp", "--ignore-config", "--flat-playlist", "--playlist-end", "12",
    "--dump-single-json", "--encoding", "utf-8", "https://www.youtube.com/@PolPulseUK/videos"
])
cards = {}
images = {}
for item in json.loads(data)["entries"]:
    vid = item.get("id", "")
    seconds = int(item.get("duration") or 0)
    if not re.fullmatch(r"[\w-]{11}", vid, re.ASCII) or seconds <= 0 or not item.get("title"):
        continue
    if item.get("live_status") in ("is_upcoming", "is_live") or "/shorts/" in item.get("url", ""):
        continue
    with urlopen(f"https://www.youtube.com/oembed?url=https://www.youtube.com/watch?v={vid}&format=json", timeout=20) as info:
        title = escape(json.load(info)["title"])
    duration = f"{seconds // 60}:{seconds % 60:02}"
    src = f"assets/youtube-{vid}.jpg"
    if not (root / src).exists():
        with urlopen(f"https://i.ytimg.com/vi/{vid}/mqdefault.jpg", timeout=20) as response:
            image = response.read()
        if not image.startswith(b"\xff\xd8") or len(image) < 1000:
            raise ValueError("Invalid thumbnail")
        images[src] = image
    cards[vid] = (f'<a href="https://www.youtube.com/watch?v={vid}" data-event="video-{vid}">'
                  f'<span class="thumb"><img src="{src}" alt=""><small>{duration}</small></span>'
                  f'<span>{title}</span></a>')
    if len(cards) == 2:
        break
if len(cards) != 2:
    raise ValueError("Incomplete feed, keeping existing cards")
for src, image in images.items():
    (root / src).write_bytes(image)
markup = "\n        ".join(["<!-- videos:start -->", *cards.values(), "<!-- videos:end -->"])
page.write_text(before + markup + after, encoding="utf8", newline="\n")
for old in (root / "assets").glob("youtube-???????????.jpg"):
    if old.name not in markup and old.name in body.split("<!-- videos:end -->")[0]:
        old.unlink()
