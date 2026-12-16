"""Attach GBIF occurrence context by monitoring polygon, not by individual tree."""
import json,sys,urllib.request,urllib.parse
from pathlib import Path
from collections import defaultdict
from shapely.geometry import shape,Point
from shapely.ops import unary_union

def run(scopes,out):
    groups=defaultdict(list)
    for f in json.loads(Path(scopes).read_text())["features"]:
        groups[f["properties"]["territory_id_proposed"]].append(shape(f["geometry"]))
    results=[]
    for site,parts in sorted(groups.items()):
        geom=unary_union(parts)
        west,south,east,north=geom.bounds
        # Bounding box request then exact local polygon check; retain all pages.
        base={"country":"PA","kingdomKey":6,"hasCoordinate":"true","hasGeospatialIssue":"false","decimalLatitude":f"{south},{north}","decimalLongitude":f"{west},{east}","limit":300}
        offset=0; records={}; seen=set()
        while True:
            url="https://api.gbif.org/v1/occurrence/search?"+urllib.parse.urlencode({**base,"offset":offset})
            with urllib.request.urlopen(url) as response: page=json.load(response)
            for r in page["results"]:
                key=r["key"]
                if key in seen:continue
                seen.add(key)
                if not geom.covers(Point(r["decimalLongitude"],r["decimalLatitude"])):continue
                if not r.get("speciesKey"):continue
                records[key]={k:r.get(k) for k in ("key","speciesKey","species","scientificName","decimalLatitude","decimalLongitude","coordinateUncertaintyInMeters","eventDate","datasetKey","basisOfRecord","license","occurrenceStatus")}
            if page["endOfRecords"]:break
            if not page["results"]:raise ValueError("Incomplete pagination")
            offset+=len(page["results"])
        results.append({"site":site,"records":list(records.values()),"role":"plant occurrence context; not tree-specific evidence or verified tree growth form"})
    Path(out).write_text(json.dumps(results,ensure_ascii=False,allow_nan=False))
    print(json.dumps([{"site":r["site"],"occurrences":len(r["records"])} for r in results]))
if __name__=="__main__":run(*sys.argv[1:])
