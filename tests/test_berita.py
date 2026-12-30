from datetime import datetime, timezone
import unittest

from berita import tapis


class Berita(unittest.TestCase):
    def test_tapis_tarikh_domain_dan_pendua(self):
        kini = datetime(2026, 1, 2, 10, tzinfo=timezone.utc)
        item = """<item><title>PPS banjir</title><link>https://www.nst.com.my/a</link>
        <pubDate>Fri, 02 Jan 2026 09:00:00 GMT</pubDate></item>"""
        laporan = ("<rss><channel>" + item * 2 + item.replace("02 Jan", "01 Jan")
                   + item.replace("nst.com.my", "example.org") + item.replace("PPS banjir", "Sukan")
                   + "</channel></rss>")
        self.assertEqual(len(tapis(laporan.encode(), "nst.com.my", kini)), 1)
