"""Collects recent government job headlines from RSS feeds into site/feed.json."""
import json, re, sys, urllib.parse, urllib.request
import xml.etree.ElementTree as ET
from datetime import datetime, timedelta, timezone
from email.utils import parsedate_to_datetime

def gnews(q):
    return "https://news.google.com/rss/search?" + urllib.parse.urlencode(
        {"q": q + " when:14d", "hl": "bn", "gl": "BD", "ceid": "BD:bn"})

FEEDS = [
    gnews("সরকারি নিয়োগ বিজ্ঞপ্তি আবেদন"),
    gnews("কম্পিউটার অপারেটর নিয়োগ বিজ্ঞপ্তি"),
    gnews("সহকারী প্রোগ্রামার নিয়োগ"),
    "https://teletalkjob.com/feed/",
    "https://govtjobs.bd/feed/",
]
MATCH = re.compile(r"কম্পিউটার অপারেটর|প্রোগ্রামার|আইসিটি|\bICT\b|programmer|computer operator", re.I)
JOB = re.compile(r"নিয়োগ|চাকরি|পদে|job|circular|recruit", re.I)

def parse(xml):
    for item in ET.fromstring(xml).iter("item"):
        title = (item.findtext("title") or "").strip()
        link = (item.findtext("link") or "").strip()
        try:
            date = parsedate_to_datetime(item.findtext("pubDate"))
        except (TypeError, ValueError):
            continue
        if date.tzinfo is None:
            date = date.replace(tzinfo=timezone.utc)
        if title and link.startswith("http") and JOB.search(title):
            yield {"title": title, "link": link, "date": date.isoformat(), "match": bool(MATCH.search(title))}

def collect(documents, now):
    seen, out = set(), []
    for doc in documents:
        for x in parse(doc):
            key = re.sub(r"\W+", "", x["title"].split(" - ")[0])
            if key not in seen and now - datetime.fromisoformat(x["date"]) <= timedelta(days=14):
                seen.add(key)
                out.append(x)
    return sorted(out, key=lambda x: datetime.fromisoformat(x["date"]), reverse=True)[:80]

def main():
    docs = []
    for url in FEEDS:
        try:
            req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0 job-feed"})
            doc = urllib.request.urlopen(req, timeout=30).read()
            ET.fromstring(doc)
            docs.append(doc)
            print("OK  ", url)
        except Exception as e:
            print("FAIL", url, e)
    if not docs:
        sys.exit("No feed could be read")  # keeps the previously deployed site
    now = datetime.now(timezone.utc)
    with open("site/feed.json", "w", encoding="utf-8") as f:
        json.dump({"updated": now.isoformat(), "items": collect(docs, now)}, f, ensure_ascii=False)

if __name__ == "__main__":
    main()
