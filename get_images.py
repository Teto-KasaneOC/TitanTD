#!/usr/bin/env python3
"""
get_images.py - saves every picture used by index.html into an "images" folder
and writes images/manifest.json.

  python get_images.py                download missing pictures
  python get_images.py --direct-only  only try the original links
  python get_images.py --scan-only    only rebuild manifest.json from images/
"""
import concurrent.futures as cf
import json
import os
import re
import sys
import urllib.parse
import urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
HTML = os.path.join(HERE, "index.html")
OUT = os.path.join(HERE, "images")
UA = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120 Safari/537.36"}
EXT_RE = re.compile(r"\.(png|webp|jpe?g|gif|avif|svg)$", re.I)
CT_EXT = {"image/png": ".png", "image/webp": ".webp", "image/jpeg": ".jpg", "image/gif": ".gif",
          "image/avif": ".avif", "image/svg+xml": ".svg"}
ARGS = set(sys.argv[1:])


def stem_of(url):
    base = urllib.parse.unquote(url.split("?")[0].split("/")[-1])
    return EXT_RE.sub("", base)


def find_urls(html):
    found, clash = {}, []
    for u in re.findall(r'"(https?://[^"\s]+)"', html):
        if "wsrv.nl" in u or "weserv.nl" in u:
            continue
        if EXT_RE.search(u.split("?")[0]) or "/image/upload/" in u:
            st = stem_of(u)
            if not st:
                continue
            if st in found and found[st] != u:
                clash.append((st, found[st], u))
            found.setdefault(st, u)
    return found, clash


def sources(url):
    yield url
    if "--direct-only" in ARGS:
        return
    q = urllib.parse.quote(url, safe="")
    yield "https://wsrv.nl/?url=" + q
    yield "https://images.weserv.nl/?url=" + q
    yield "https://web.archive.org/web/2id_/" + url


def fetch(src):
    req = urllib.request.Request(src, headers=UA)
    with urllib.request.urlopen(req, timeout=25) as r:
        data = r.read()
        ct = (r.headers.get_content_type() or "").lower()
    if not ct.startswith("image/") or len(data) < 32:
        raise ValueError("not a picture (" + (ct or "no type") + ")")
    return data, ct


def job(item):
    stem, url = item
    errs = []
    for src in sources(url):
        host = urllib.parse.urlparse(src).netloc
        try:
            data, ct = fetch(src)
            path = url.split("?")[0]
            ext = CT_EXT.get(ct) or (os.path.splitext(path)[1] if EXT_RE.search(path) else ".png")
            name = stem + ext
            with open(os.path.join(OUT, name), "wb") as f:
                f.write(data)
            return stem, name, None
        except Exception as e:
            errs.append(host + ": " + str(e)[:70])
    return stem, None, errs


def scan():
    have = {}
    for f in sorted(os.listdir(OUT)):
        if EXT_RE.search(f):
            have[EXT_RE.sub("", f)] = f
    return have


def main():
    if not os.path.exists(HTML):
        sys.exit("index.html was not found next to this script.")
    os.makedirs(OUT, exist_ok=True)
    with open(HTML, encoding="utf-8") as f:
        html = f.read()
    urls, clash = find_urls(html)
    have = scan()
    todo = [(s, u) for s, u in urls.items() if s not in have]
    print("Pictures used by index.html: %d | already saved: %d | to download: %d" % (len(urls), len(urls) - len(todo), len(todo)))
    for st, a, b in clash:
        print("  warning: two different links share the name '%s' - only the first is used" % st)

    failed = []
    if "--scan-only" not in ARGS and todo:
        done = 0
        with cf.ThreadPoolExecutor(max_workers=8) as ex:
            for stem, name, errs in ex.map(job, todo):
                done += 1
                if name:
                    print("  [%d/%d] saved %s" % (done, len(todo), name))
                else:
                    failed.append((stem, errs))
                    print("  [%d/%d] FAILED %s" % (done, len(todo), stem))

    have = scan()
    with open(os.path.join(OUT, "manifest.json"), "w", encoding="utf-8") as f:
        json.dump(have, f, indent=0, sort_keys=True)

    missing = [(s, u) for s, u in urls.items() if s not in have]
    for s, u in missing:
        print("  missing: %s   (%s)" % (s, u))
    for s, errs in failed[:3]:
        print("\nWhy '%s' failed:" % s)
        for e in errs:
            print("    " + e)
    print("\nDone. %d of %d pictures are saved." % (len(urls) - len(missing), len(urls)))


if __name__ == "__main__":
    main()
