#!/usr/bin/env python3
"""Refresh the "Latest on Instagram" section of index.html from @langerconstruction.

Runs on GitHub Actions every hour, using Instagram's official API with the
account's access token (repository secret IG_TOKEN). Downloads the newest posts'
pictures into img/ig/ and rewrites the list between <!-- ig:start --> and
<!-- ig:end -->. With no token, or if Instagram can't be reached, the section is
left exactly as it was.
"""
import html, io, json, os, re, sys, urllib.parse, urllib.request
from datetime import datetime
from zoneinfo import ZoneInfo
from PIL import Image

COUNT = 4
API = "https://graph.instagram.com"
FIELDS = "id,caption,media_type,media_url,thumbnail_url,permalink,timestamp"

def get(url):
    with urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": "langer-site"}), timeout=40) as r:
        return r.read()

def api(path, **q):
    return json.loads(get(f"{API}/{path}?{urllib.parse.urlencode(q)}"))

def short_alt(caption, when):
    first = re.split(r"(?<=[.!?])\s|\n", (caption or "").strip())[0]
    first = re.sub(r"[^\w\s,.'’&-]", "", first).strip(" .")
    base = f"Instagram post from {when}"
    return f"{base}: {first[:110]}" if first else base

def main():
    token = os.environ.get("IG_TOKEN", "").strip()
    if not token:
        print("No IG_TOKEN secret yet. Leaving the Instagram section as it is.")
        return 0
    try:
        # Keeps a long-lived token from expiring (it lasts 60 days from its last refresh).
        api("refresh_access_token", grant_type="ig_refresh_token", access_token=token)
    except Exception as e:
        print(f"Token refresh skipped: {e}", file=sys.stderr)
    try:
        media = api("me/media", fields=FIELDS, limit=12, access_token=token)["data"]
    except Exception as e:
        body = getattr(e, "read", lambda: b"")().decode("utf-8", "replace")[:300]
        print(f"::warning::Instagram API error, section left as it is. {e} {body}")
        return 0
    media.sort(key=lambda m: m["timestamp"], reverse=True)
    media = media[:COUNT]
    if len(media) < COUNT:
        print(f"Only {len(media)} posts found; not updating.")
        return 0

    items, keep = [], set()
    for m in media:
        code = (re.search(r"/(?:p|reel|tv)/([\w-]+)", m["permalink"]) or [None, m["id"]])[1]
        path = f"img/ig/{code}.jpg"
        keep.add(f"{code}.jpg")
        if not os.path.exists(path):
            src = m.get("thumbnail_url") if m["media_type"] == "VIDEO" else m.get("media_url")
            im = Image.open(io.BytesIO(get(src))).convert("RGB")
            w, h = im.size
            tw, th = (w, round(w * 1.25)) if w * 1.25 <= h else (round(h * .8), h)  # 4:5, like the site grid
            l, t = (w - tw) // 2, (h - th) // 2
            im = im.crop((l, t, l + tw, t + th))
            im.thumbnail((900, 1125), Image.LANCZOS)
            im.save(path, quality=84, optimize=True, progressive=True)
        when = datetime.strptime(m["timestamp"][:19], "%Y-%m-%dT%H:%M:%S").replace(tzinfo=ZoneInfo("UTC")).astimezone(ZoneInfo("America/New_York"))
        day = when.strftime("%B %-d")
        label = day + (" · Reel" if m["media_type"] == "VIDEO" else "")
        items.append(f'<li><a href="{html.escape(m["permalink"])}"><img src="{path}" alt="{html.escape(short_alt(m.get("caption"), day))}" loading="lazy"><span>{label}</span></a></li>')

    for f in os.listdir("img/ig"):
        if f not in keep:
            os.remove(os.path.join("img/ig", f))
    page = open("index.html", encoding="utf-8").read()
    new = "<!-- ig:start -->\n" + "\n".join(items) + "\n<!-- ig:end -->"
    out = re.sub(r"<!-- ig:start -->.*?<!-- ig:end -->", lambda _: new, page, flags=re.S)
    if out == page:
        print("No new posts.")
    else:
        open("index.html", "w", encoding="utf-8").write(out)
        print("Updated the Instagram section.")
    return 0

if __name__ == "__main__":
    sys.exit(main())
