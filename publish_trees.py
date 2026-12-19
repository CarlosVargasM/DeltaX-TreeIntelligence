"""Publish audited CHMv2 results from the permanently restored EarthEngine archive."""
import argparse, json, math, sqlite3
from pathlib import Path
from datetime import date
from bisect import bisect_right
from hashlib import sha256

def read(path): return json.loads(Path(path).read_text())
def indexed(rows): return {x["site"]:x for x in rows}
def age_scenarios(hist, ref):
    heights=ref["heights_m"]
    rows=[];count=0;lo=hi=0
    for h,n in sorted((int(h),n) for h,n in hist.items()):
        row={"height_m":h,"count":n,"age_scenarios_years":None}
        if heights[0]<=h<=heights[-1]:
            i=min(bisect_right(heights,h)-1,len(heights)-2)
            f=(h-heights[i])/(heights[i+1]-heights[i])
            scenarios=[{"species":r[0],"age_years":r[i+1]+f*(r[i+2]-r[i+1])} for r in ref["reference_species_age_years"]]
            a,b=min(v["age_years"] for v in scenarios),max(v["age_years"] for v in scenarios)
            row.update(age_scenarios_years=scenarios,reference_range_years=[a,b])
            count+=n;lo+=a*n;hi+=b*n
        rows.append(row)
    return {"covered_candidates":count,"outside_reference_height_range":sum(hist.values())-count,"weighted_mean_min_max_years":[lo/count,hi/count] if count else [None,None],"by_height":rows}

def publish(sql, manifest_path, candidates, stats_path, audit_path, context_path, output, source_commit, date_string):
    manifest=read(manifest_path)
    stats=indexed(read(stats_path)["records"]); segments=indexed(read(Path(candidates)/"summary.json")); audits=indexed(read(audit_path))
    context=read(context_path); previous=indexed(context["sites"])
    coverage=indexed(manifest["coverage"]); db=sqlite3.connect(f"file:{Path(sql).resolve()}?mode=ro",uri=True)
    assert db.execute("PRAGMA integrity_check").fetchone()==("ok",)
    ids={r[0] for r in db.execute("SELECT id FROM scope")}
    assert ids==set(stats)==set(segments)==set(audits)==set(coverage)==set(previous)
    records=[]
    for site in sorted(ids):
        s,a,m,c=stats[site],audits[site],segments[site],coverage[site]
        assert s["pixels"]==c["expected"] and s["valid_pixels"]==m["valid_pixels"]==c["valid"]
        assert a["outside_scope"]==0 and a["candidates"]==m["candidate_count"] and m["positive_height_pixels"]==m["segmented_pixels"]
        assert a["validated_tree_count"] is None
        geom,scope_hash=db.execute("SELECT geometry,source_sha256 FROM scope WHERE id=?",(site,)).fetchone()
        tiles=[{"tile":k,"url":url,"crs":crs,"affine":json.loads(aff)} for k,url,crs,aff in db.execute("SELECT DISTINCT t.key,t.url,t.crs,t.affine FROM tile t JOIN height h ON h.tile=t.key WHERE h.site=?",(site,))]
        valid=m["valid_pixels"];positive=m["positive_height_pixels"]
        positive_hist=[(r["height_m"],r["pixels"]) for r in s["height_histogram"] if r["height_m"]>0]
        assert sum(n for _,n in positive_hist)==positive
        n=a["candidates"]
        report={**a,"site":site,"source":manifest["product"],"version":"CHMv2","acquisition_date":manifest["acquisition_date"],"geometry":json.loads(geom),"geometry_source_sha256":scope_hash,"archive_logical_sha256":manifest["logical_sha256"],"native_tiles":tiles,"crs":tiles[0]["crs"],"resolution_projected_m":[abs(tiles[0]["affine"][0]),abs(tiles[0]["affine"][4])],"observed_ha":s["observed_ha"],"canopy_ha":a["total_segment_area_m2"]/10000,"canopy_definition":"All positive native height pixels; not independently confirmed tree canopy","mean_canopy_height_m":sum(h*n for h,n in positive_hist)/positive if positive else None,"mean_valid_pixel_height_m":s["mean_height_m"],"native_height_histogram":s["height_histogram"],"expected_pixels":c["expected"],"valid_pixels":valid,"coverage_pct":100*valid/c["expected"],"positive_height_pixels":positive,"segmented_pixels":m["segmented_pixels"],"candidate_count":n,"validated_tree_count":None,"candidates_per_observed_ha":n/s["observed_ha"],"mean_segment_area_m2":a["total_segment_area_m2"]/n if n else None,"median_equivalent_crown_diameter_m":2*math.sqrt(a["median_segment_area_m2"]/math.pi) if n else None,"positive_height_cover_pct":100*positive/valid,"method":m["method"],"parameters":{"positive_native_height_only":True,"connectivity":8,"min_height_m":None,"min_spacing_pixels":None,"resampling":False},"validation":{"outside_scope":0,"all_positive_pixels_segmented":True,"unique_candidate_ids":True,"field_validation":False,"boundary_candidates":a["boundary_candidates"]},"age_reference":age_scenarios(a["height_distribution"],context["age_reference"]),"local_species_context":previous[site]["local_species_context"],"individual_species_assignment":None,"individual_age_assignment":None}
        records.append(report)
    db.close()
    out={"date":date_string,"scope":manifest["scope"],"count_method":"CHMv2 regional maxima/watershed candidates, not field census","archive":{"repository":"CarlosVargasM/DeltaX-EarthEngine","branch":"main","manifest_path":"data/chmv2/panama/manifest.json","commit":source_commit,"manifest_sha256":sha256(Path(manifest_path).read_bytes()).hexdigest(),"logical_sha256":manifest["logical_sha256"]},"age_reference":context["age_reference"],"species_context_source":"Historical documented occurrence context retained from 2026-12-17; not individual species identification","records":records}
    output=Path(output);output.parent.mkdir(parents=True,exist_ok=True)
    output.write_text(json.dumps(out,ensure_ascii=False,separators=(",",":"),allow_nan=False)+"\n")
    print("Published",sum(x["candidate_count"] for x in records),"unvalidated crown candidates; valid pixels",sum(x["valid_pixels"] for x in records))
if __name__=="__main__":
    p=argparse.ArgumentParser()
    for name in ("sql","manifest","candidates","stats","audit","context","output","source_commit"):p.add_argument(name)
    p.add_argument("--date",default=date.today().isoformat())
    a=p.parse_args()
    publish(a.sql,a.manifest,a.candidates,a.stats,a.audit,a.context,a.output,a.source_commit,a.date)
