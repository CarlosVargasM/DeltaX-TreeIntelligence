import unittest
from cap_source import parse_cap
class CAPTests(unittest.TestCase):
    def test_polygon_order_and_status(self):
        a=parse_cap(b'<alert xmlns="urn:oasis:names:tc:emergency:cap:1.2"><status>Actual</status><msgType>Alert</msgType><info><event>Flood</event><area><areaDesc>A</areaDesc><polygon>8,-80 9,-80 9,-79 8,-80</polygon></area></info></alert>')
        self.assertEqual(a["status"],"Actual")
        self.assertEqual(a["info"][0]["areas"][0]["polygons"][0][0],[-80,8])
