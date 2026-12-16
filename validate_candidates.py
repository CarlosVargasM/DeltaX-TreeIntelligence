"""Audit candidate inventory without imposing classification thresholds."""
import json,math,sys
from pathlib import Path
from collections import Counter
from statistics import mean,median
from shapely.geometry import shape,Point
from shapely.ops import unary_union

def run(source,scopes,output):
    areas={}
    for f in json.loads(Path(scopes).read_text())["features"]:
        areas.setdefault(f["properties"]["territory_id_proposed"],[]).append(shape(f["geometry"]))
    summaries=[]
    for site,parts in sorted(areas.items()):
        geom=unary_union(parts)
        features=json.loads((Path(source)/f"{site}.geojson").read_text())["features"]
        ids=set(); heights=[]; sizes=[]; boundary=0; outside=0
        for f in features:
            p=f["properties"]; x,y=f["geometry"]["coordinates"]
            assert p["id"] not in ids
            ids.add(p["id"])
            assert all(math.isfinite(v) for v in (x,y,p["height_m"],p["segment_area_m2"]))
            assert p["height_m"]>0 and p["segment_area_m2"]>0 and p["segment_pixels"]>0
            assert p["status"]=="unvalidated_crown_candidate"
            outside+=not geom.covers(Point(x,y))
            boundary+=bool(p["boundary_censored"])
            heights.append(p["height_m"]);sizes.append(p["segment_area_m2"])
        summaries.append(dict(site=site,candidates=len(ids),outside_scope=outside,boundary_candidates=boundary,mean_candidate_height_m=mean(heights),median_candidate_height_m=median(heights),median_segment_area_m2=median(sizes),total_segment_area_m2=sum(sizes),height_distribution=dict(sorted(Counter(heights).items())),validated_tree_count=None))
    Path(output).write_text(json.dumps(summaries,indent=2,allow_nan=False))
    print(json.dumps(summaries),flush=True)
    assert all(r["outside_scope"]==0 for r in summaries)
if __name__=="__main__":run(*sys.argv[1:])
