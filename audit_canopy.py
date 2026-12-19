"""Audit stored native CHMv2 values without classification thresholds or new downloads."""
import sqlite3,json,sys,math
from pathlib import Path
from pyproj import Transformer,Geod
from affine import Affine

def run(path,out):
    db=sqlite3.connect(f"file:{Path(path).resolve()}?mode=ro",uri=True)
    assert db.execute("PRAGMA integrity_check").fetchone()==("ok",)
    ids={"PA-PNM-01","PA-ANCON-01","PA-BIOMUSEO-01"}
    assert {r[0] for r in db.execute("SELECT id FROM scope")}==ids
    rows=[]
    for site in sorted(ids):
        expected,valid=db.execute("SELECT sum(expected),sum(valid) FROM progress WHERE site=? AND status='done'",(site,)).fetchone()
        count,n,lo,hi,avg=db.execute("SELECT count(*),sum(valid),min(height_m),max(height_m),avg(height_m) FROM height WHERE site=?",(site,)).fetchone()
        assert count==expected and n==valid and valid>0
        hist=[{"height_m":h,"pixels":c} for h,c in db.execute("SELECT height_m,count(*) FROM height WHERE site=? AND valid=1 GROUP BY height_m ORDER BY height_m",(site,))]
        assert sum(x["pixels"] for x in hist)==valid
        def quantile(q):
            target=math.ceil(q*valid); k=0
            for x in hist:
                k+=x["pixels"]
                if k>=target:return x["height_m"]
        geod=Geod(ellps="WGS84"); area=0.0
        for tile,row,c in db.execute("SELECT tile,row,count(*) FROM height WHERE site=? AND valid=1 GROUP BY tile,row",(site,)):
            crs,aff=db.execute("SELECT crs,affine FROM tile WHERE key=?",(tile,)).fetchone()
            a=Affine(*json.loads(aff)); assert a.b==0 and a.d==0
            t=Transformer.from_crs(crs,4326,always_xy=True)
            xy=[a*(0,row),a*(1,row),a*(1,row+1),a*(0,row+1)]
            lon,lat=t.transform(*zip(*xy))
            cell,_=geod.polygon_area_perimeter(lon,lat)
            area+=abs(cell)*c
        rows.append(dict(site=site,pixels=count,valid_pixels=valid,observed_ha=area/10000,min_height_m=lo,max_height_m=hi,mean_height_m=avg,p50_height_m=quantile(.5),p90_height_m=quantile(.9),height_histogram=hist,validated_tree_count=None))
    report={"source":"Meta/WRI CHMv2","archive_source":"DeltaX-EarthEngine","method":"native pixel histogram; geodesic cell areas; no tree classification or height cutoff","records":rows}
    Path(out).write_text(json.dumps(report,indent=2,allow_nan=False))
    print(json.dumps(report,allow_nan=False),flush=True)
if __name__=="__main__":run(sys.argv[1],sys.argv[2])
