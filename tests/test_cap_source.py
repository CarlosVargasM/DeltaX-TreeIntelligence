import io
import unittest
from unittest.mock import patch
import cap_source
from cap_source import parse_cap
class CAPTests(unittest.TestCase):
    def test_polygon_order_and_status(self):
        a=parse_cap(b'<alert xmlns="urn:oasis:names:tc:emergency:cap:1.2"><status>Actual</status><msgType>Alert</msgType><info><event>Flood</event><area><areaDesc>A</areaDesc><polygon>8,-80 9,-80 9,-79 8,-80</polygon></area></info></alert>')
        self.assertEqual(a["status"],"Actual")
        self.assertEqual(a["info"][0]["areas"][0]["polygons"][0][0],[-80,8])

    def test_every_link_and_large_xml_are_read(self):
        # Former ceilings: 100 links per feed and 4 MB per document.
        links="".join(f'<item><link>https://cap-sources.s3.amazonaws.com/{i}.xml</link></item>' for i in range(130))
        alert=b'<alert xmlns="urn:oasis:names:tc:emergency:cap:1.2"><status>Actual</status></alert>'
        with patch.object(cap_source,"read",side_effect=lambda u:f"<rss>{links}</rss>".encode() if u==cap_source.FEEDS["PAN"] else alert):
            r=cap_source.feed("PAN")
        self.assertEqual((len(r["entries"]),r["feedLinksRecognized"],r["truncated"],r["errors"]),(130,130,False,[]))
        big=b"<a>"+b" "*4_100_000+b"</a>"
        with patch.object(cap_source.urllib.request,"urlopen",return_value=io.BytesIO(big)):
            self.assertEqual(len(cap_source.read(cap_source.FEEDS["PAN"])),len(big))
        with patch.object(cap_source.urllib.request,"urlopen",return_value=io.BytesIO(b"<!DOCTYPE a><a/>")):
            with self.assertRaises(ValueError):cap_source.read(cap_source.FEEDS["PAN"])
