"""Read official-authority CAP mirrors. Never emit a warning on behalf of an authority."""
import argparse,json,urllib.request,xml.etree.ElementTree as ET
from datetime import datetime,timezone
from urllib.parse import urlparse
from pathlib import Path
FEEDS={"PAN":"https://cap-sources.s3.amazonaws.com/pa-imhpa-es/rss.xml","DOM":"https://cap-sources.s3.amazonaws.com/do-indomet-es/rss.xml"}
# Other country feeds must be confirmed against WMO register before enablement.
def read(url):
    if urlparse(url).scheme!="https":raise ValueError("HTTPS required")
    with urllib.request.urlopen(url,timeout=35) as r:
        b=r.read(4_000_001)
        if len(b)>4_000_000:raise ValueError("XML exceeds limit")
        if b"<!DOCTYPE" in b.upper() or b"<!ENTITY" in b.upper():raise ValueError("DTD not accepted")
        return b
def parse_cap(raw):
    root=ET.fromstring(raw)
    ns="{urn:oasis:names:tc:emergency:cap:1.2}"
    if root.tag!=ns+"alert":raise ValueError("CAP 1.2 alert required")
    def get(n,k):return n.findtext(ns+k)
    info=[]
    for i in root.findall(ns+"info"):
        areas=[]
        for a in i.findall(ns+"area"):
            polygons=[]
            for p in a.findall(ns+"polygon"):
                coords=[]
                for token in (p.text or "").split():
                    lat,lon=map(float,token.split(","))
                    if not (-90<=lat<=90 and -180<=lon<=180):raise ValueError("Invalid CAP coordinate")
                    coords.append([lon,lat])
                if len(coords)<4 or coords[0]!=coords[-1]:raise ValueError("Invalid CAP ring")
                polygons.append(coords)
            areas.append({"description":get(a,"areaDesc"),"polygons":polygons,"circles":[x.text for x in a.findall(ns+"circle")],"geocodes":[{"name":get(x,"valueName"),"value":get(x,"value")} for x in a.findall(ns+"geocode")]})
        info.append({**{k:get(i,k) for k in ("language","event","urgency","severity","certainty","effective","onset","expires","headline","description","instruction","web")},"areas":areas})
    return {**{k:get(root,k) for k in ("identifier","sender","sent","status","msgType","scope","references")},"info":info}
def feed(country):
    if country not in FEEDS:raise ValueError("Feed not verified in catalogue; import CAP XML manually")
    url=FEEDS[country];root=ET.fromstring(read(url));links=[]
    for item in root.iter():
        if item.tag.rsplit("}",1)[-1] not in ("item","entry"):continue
        for link in item:
            if link.tag.rsplit("}",1)[-1]=="link":
                u=link.get("href") or link.text or ""
                if urlparse(u).scheme=="https" and urlparse(u).hostname=="cap-sources.s3.amazonaws.com" and u not in links:links.append(u)
    result=[];errors=[]
    for u in links[:100]:
        try:result.append({"source":u,"alert":parse_cap(read(u))})
        except Exception as e:errors.append({"source":u,"error":str(e)})
    return {"country":country,"source":url,"retrievedAt":datetime.now(timezone.utc).isoformat(),"entries":result,"errors":errors,"feedLinksRecognized":len(links),"truncated":len(links)>100,"warning":"Snapshot only; zero recognized entries does not prove absence of alerts. Check original authority; cancellation/update references require review."}
def main():
    p=argparse.ArgumentParser();p.add_argument("--country",choices=["SLV","PER","DOM","PAN"],required=True);p.add_argument("--xml");p.add_argument("--out",default="cap-report.json");a=p.parse_args()
    if a.xml:
        data=Path(a.xml).read_bytes()
        if b"<!DOCTYPE" in data.upper() or b"<!ENTITY" in data.upper():raise ValueError("DTD not accepted")
        result={"country":a.country,"source":"local CAP XML, provenance declared","entries":[{"alert":parse_cap(data)}],"retrievedAt":datetime.now(timezone.utc).isoformat()}
    else:result=feed(a.country)
    Path(a.out).write_text(json.dumps(result,ensure_ascii=False,indent=2,allow_nan=False))
if __name__=="__main__":main()
