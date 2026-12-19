"""Publish all audited candidate points. No classifier, source acquisition or new cutoff."""
import argparse
import hashlib
import json
import math
from collections import Counter
from pathlib import Path

PARKS = {"PA-PNM-01", "PA-ANCON-01", "PA-BIOMUSEO-01"}


def load(p):
    return json.loads(Path(p).read_text())


def write(path, obj):
    b = (json.dumps(obj, ensure_ascii=False, separators=(",", ":"), allow_nan=False) + "\n").encode()
    path.write_bytes(b)
    return hashlib.sha256(b).hexdigest()


def publish(source, summary_file, out):
    source, summary_file, out = Path(source), Path(summary_file), Path(out)
    summary = load(summary_file)
    records = summary["records"]
    if {r["site"] for r in records} != PARKS or len(records) != len(PARKS):
        raise ValueError("Unexpected park scope")
    if not summary["archive"]["logical_sha256"]:
        raise ValueError("Missing source lineage")
    out.mkdir(parents=True, exist_ok=True)
    layers = []
    global_ids = set()
    for r in sorted(records, key=lambda x: x["site"]):
        site = r["site"]
        src = load(source / (site + ".geojson"))
        if src["type"] != "FeatureCollection":
            raise ValueError("Expected candidate FeatureCollection")
        features = src["features"]
        if len(features) != r["candidate_count"] or r["validated_tree_count"] is not None:
            raise ValueError("Count or validation status mismatch")
        age = {x["height_m"]: x.get("reference_range_years") for x in r["age_reference"]["by_height"]}
        hist = Counter()
        boundary = 0
        areas = []
        pixels = 0
        for f in features:
            p = f["properties"]
            if f["geometry"]["type"] != "Point" or f["type"] != "Feature":
                raise ValueError("Expected geometry Point")
            lon, lat = f["geometry"]["coordinates"]
            if not all(map(math.isfinite, (lon, lat))) or not (-180 <= lon <= 180 and -90 <= lat <= 90):
                raise ValueError("Invalid coordinates")
            if p["id"] in global_ids or not p["id"].startswith(site + ":"):
                raise ValueError("Invalid or duplicate ID")
            global_ids.add(p["id"])
            h, area, n = p["height_m"], p["segment_area_m2"], p["segment_pixels"]
            if not (math.isfinite(h) and math.isfinite(area) and h > 0 and area > 0 and isinstance(n, int) and n > 0):
                raise ValueError("Invalid native segment")
            if p["status"] != "unvalidated_crown_candidate":
                raise ValueError("Unverified classification")
            hist[str(h)] += 1
            boundary += int(p["boundary_censored"])
            areas.append(area)
            pixels += n
            p.update(site=site, equivalent_crown_diameter_m=2 * math.sqrt(area / math.pi),
                     species=None, individual_age_years=None,
                     age_height_reference_range_years=age.get(h),
                     age_reference_is_individual_estimate=False,
                     tree_validated=False)
        if (dict(hist) != r["height_distribution"] or boundary != r["boundary_candidates"]
                or pixels != r["segmented_pixels"]
                or not math.isclose(math.fsum(areas), r["total_segment_area_m2"], rel_tol=1e-9)):
            raise ValueError("Candidate layer does not reproduce audited totals")
        file_name = site + ".geojson"
        meta = {"source": r["source"], "site": site, "archive_logical_sha256": summary["archive"]["logical_sha256"],
                "source_commit": summary["archive"]["commit"], "candidate_count": len(features),
                "method": r["method"], "acquisition_date": r["acquisition_date"],
                "interpretation": "Point of native crown maximum, not a confirmed trunk; area/diameter refer to watershed segment; reference ages are scenarios, species and individual age unknown."}
        dst = out / file_name
        digest = write(dst, {"type":"FeatureCollection", "metadata":meta, "features":features})
        layers.append({"site":site,"file":file_name,"candidate_count":len(features),
                       "sha256":digest,"bytes":dst.stat().st_size})
    manifest = {"schema":"deltax-panama-crown-candidates-v1","archive":summary["archive"],
                "total_candidates":len(global_ids),"validation":"All candidates reconcile with the audited native segmentation totals; no field validation.",
                "species_status":"not_individually_identified","age_status":"reference_height_scenarios_only","layers":layers}
    write(out/"manifest.json", manifest)
    summary["individual_crowns"] = {"manifest":"data/crowns/manifest.json",
                                    "total_candidates":len(global_ids),
                                    "status":"unvalidated_crown_candidates"}
    write(summary_file, summary)
    print(f"Published {len(global_ids)} auditable candidate points across {len(layers)} parks.")


if __name__ == "__main__":
    p=argparse.ArgumentParser()
    p.add_argument("candidates")
    p.add_argument("summary")
    p.add_argument("output")
    a=p.parse_args()
    publish(a.candidates,a.summary,a.output)
