#!/usr/bin/env python3
"""The delivery person: reads feeds.json, collects the latest articles from every
source and writes docs/data.json, which the web page then displays.
Uses only Python's standard library, so there is nothing to install."""
import json, re, sys, html, urllib.request
from datetime import datetime, timezone
from email.utils import parsedate_to_datetime
from xml.etree import ElementTree as ET

UA = {"User-Agent": "Mozilla/5.0 (personal-feed-reader)"}
NS = {
    "atom": "http://www.w3.org/2005/Atom",
    "media": "http://search.yahoo.com/mrss/",
    "content": "http://purl.org/rss/1.0/modules/content/",
    "dc": "http://purl.org/dc/elements/1.1/",
}


def get(url, timeout=15):
    req = urllib.request.Request(url, headers=UA)
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return r.read()


def strip_html(text):
    text = re.sub(r"<[^>]+>", " ", text or "")
    return re.sub(r"\s+", " ", html.unescape(text)).strip()


def parse_date(s):
    if not s:
        return None
    s = s.strip()
    try:
        d = parsedate_to_datetime(s)
    except (TypeError, ValueError):
        try:
            d = datetime.fromisoformat(s.replace("Z", "+00:00"))
        except ValueError:
            return None
    if d.tzinfo is None:
        d = d.replace(tzinfo=timezone.utc)
    return d.astimezone(timezone.utc)


def first_img(markup):
    m = re.search(r'<img[^>]+src=["\']([^"\']+)["\']', markup or "")
    return m.group(1) if m else ""


def text_of(node, path):
    el = node.find(path, NS)
    return (el.text or "").strip() if el is not None and el.text else ""


def parse_items(xml_bytes):
    root = ET.fromstring(xml_bytes)
    out = []
    if root.tag.endswith("feed"):  # Atom
        for e in root.findall("atom:entry", NS):
            link = ""
            for l in e.findall("atom:link", NS):
                if l.get("rel", "alternate") == "alternate":
                    link = l.get("href", "")
                    break
            body = text_of(e, "atom:content") or text_of(e, "atom:summary")
            img = ""
            mc = e.find("media:thumbnail", NS) or e.find("media:content", NS)
            if mc is not None:
                img = mc.get("url", "")
            out.append({
                "title": text_of(e, "atom:title"), "link": link,
                "date": parse_date(text_of(e, "atom:published") or text_of(e, "atom:updated")),
                "summary": strip_html(body), "image": img or first_img(body),
            })
    else:  # RSS
        for it in root.iter("item"):
            body = text_of(it, "content:encoded") or text_of(it, "description")
            img = ""
            for tag in ("media:thumbnail", "media:content"):
                mc = it.find(tag, NS)
                if mc is not None and mc.get("url"):
                    img = mc.get("url")
                    break
            if not img:
                enc = it.find("enclosure")
                if enc is not None and (enc.get("type", "").startswith("image") or re.search(r"\.(jpe?g|png|webp)", enc.get("url", ""))):
                    img = enc.get("url", "")
            out.append({
                "title": text_of(it, "title"), "link": text_of(it, "link"),
                "date": parse_date(text_of(it, "pubDate") or text_of(it, "dc:date")),
                "summary": strip_html(body), "image": img or first_img(body),
            })
    return out


def og_image(url):
    """Fallback: open the article and read its preview picture (og:image)."""
    try:
        page = get(url, timeout=10)[:200000].decode("utf-8", "ignore")
    except Exception:
        return ""
    m = re.search(r'<meta[^>]+property=["\']og:image["\'][^>]+content=["\']([^"\']+)["\']', page) or \
        re.search(r'<meta[^>]+content=["\']([^"\']+)["\'][^>]+property=["\']og:image["\']', page)
    return html.unescape(m.group(1)) if m else ""


def pick_sub(category, source, text):
    subs = category.get("subs", [])
    if not subs:
        return ""
    if source.get("force_sub"):
        return source.get("sub", "")
    low = text.lower()
    for s in subs:
        if any(k in low for k in s.get("keywords", [])):
            return s["id"]
    return source.get("sub", "")


def main():
    cfg = json.load(open("feeds.json", encoding="utf-8"))
    cats = {c["id"]: c for c in cfg["categories"]}
    st = cfg.get("settings", {})
    per, cap, og_n = st.get("items_per_source", 15), st.get("max_total", 300), st.get("og_image_lookups_per_source", 6)
    items, status, seen = [], [], set()
    for src in cfg["sources"]:
        try:
            raw = parse_items(get(src["url"]))
        except Exception as e:
            status.append({"source": src["name"], "ok": False, "error": str(e)[:120]})
            print("FAILED", src["name"], e, file=sys.stderr)
            continue
        raw = [r for r in raw if r["title"] and r["link"]]
        raw.sort(key=lambda r: r["date"] or datetime.min.replace(tzinfo=timezone.utc), reverse=True)
        lookups = 0
        for r in raw[:per]:
            if r["link"] in seen:
                continue
            seen.add(r["link"])
            if not r["image"] and lookups < og_n:
                r["image"] = og_image(r["link"])
                lookups += 1
            cat = cats.get(src["category"], {"subs": []})
            items.append({
                "title": r["title"], "url": r["link"], "source": src["name"],
                "category": src["category"],
                "sub": pick_sub(cat, src, r["title"] + " " + r["summary"]),
                "summary": r["summary"][:240], "image": r["image"],
                "date": r["date"].isoformat() if r["date"] else "",
            })
        status.append({"source": src["name"], "ok": True, "count": len(raw)})
    items.sort(key=lambda i: i["date"], reverse=True)
    out = {"updated": datetime.now(timezone.utc).isoformat(),
           "categories": cfg["categories"], "status": status, "items": items[:cap]}
    json.dump(out, open("docs/data.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print(f"Wrote {len(out['items'])} items. Failed sources: {[s['source'] for s in status if not s['ok']]}")


if __name__ == "__main__":
    main()
