"""Kumpul pautan RSS awam penerbit. Tiada penentuan status PPS di sini."""
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone, timedelta
from email.utils import parsedate_to_datetime
from html.parser import HTMLParser
from pathlib import Path
import json
import re
import urllib.parse as url
import urllib.request
import xml.etree.ElementTree as xml

MEDIA = {"BH": "bharian.com.my", "NST": "nst.com.my", "Utusan": "utusan.com.my"}
KATA = re.compile(r"\b(banjir|pps|pusat pemindahan|flood\w*|evacuat\w*|relief cent[er]+s?)\b", re.I)


def sah(link, domain):
    u = url.urlsplit(link)
    return u.scheme == "https" and u.hostname in (domain, "www."+domain) and not u.username


class CariRSS(HTMLParser):
    def __init__(self):
        super().__init__()
        self.links = []

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if tag == "link" and a.get("type") == "application/rss+xml" and a.get("href"):
            self.links.append(a["href"])


def ambil(link, domain):
    if not sah(link, domain):
        raise ValueError()
    req = urllib.request.Request(link, headers={"User-Agent": "SiagaMalaysia/1.0 (RSS reader)"})
    with urllib.request.urlopen(req, timeout=12) as res:
        if not sah(res.url, domain):
            raise ValueError()
        return res.read(2000000)


def tapis(teks, domain, kini):
    if b"<!ENTITY" in teks.upper():
        raise ValueError()
    channel = xml.fromstring(teks).find("channel")
    if channel is None:
        raise ValueError()
    hasil = {}
    for item in channel.findall("item"):
        tajuk = " ".join((item.findtext("title") or "").split())
        link = (item.findtext("link") or "").strip()
        if not KATA.search(tajuk) or not sah(link, domain):
            continue
        try:
            masa = parsedate_to_datetime(item.findtext("pubDate") or "").astimezone(timezone.utc)
        except (TypeError, ValueError, OverflowError):
            continue
        if timedelta() <= kini-masa < timedelta(hours=24):
            hasil[link] = dict(tajuk=tajuk[:250], link=link, masa=masa.isoformat())
    return sorted(hasil.values(), key=lambda x: x["masa"], reverse=True)[:6]


def baca(domain):
    asas = "https://www."+domain+"/"
    parser = CariRSS()
    try:
        parser.feed(ambil(asas, domain).decode("utf8", errors="replace"))
    except (OSError, ValueError):
        pass
    for path in dict.fromkeys(parser.links[:2]+["feed/" if domain=="utusan.com.my" else "news/nation/feed" if domain=="nst.com.my" else "berita/nasional/feed"]):
        try:
            return tapis(ambil(url.urljoin(asas, path), domain), domain, datetime.now(timezone.utc))
        except (OSError, ValueError, xml.ParseError):
            continue
    return None


if __name__ == "__main__":
    with ThreadPoolExecutor(3) as pool:
        laporan = dict(zip(MEDIA, pool.map(baca, MEDIA.values())))
    data = {"masa": datetime.now(timezone.utc).isoformat(), "media": laporan}
    Path("berita.json").write_text(json.dumps(data, ensure_ascii=False), encoding="utf8")
    for nama, items in laporan.items():
        print(nama, len(items) if items is not None else "tidak tersedia")
