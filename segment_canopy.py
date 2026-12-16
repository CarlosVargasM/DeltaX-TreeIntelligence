"""Exploratory crown candidates from native CHMv2, not a tree census.
All positive heights retained; no minimum tree height or crown spacing.
Regional maxima and watershed are mathematical segmentation, not validated taxonomy.
"""
import json,sqlite3,sys
from pathlib import Path
import numpy as np
from affine import Affine
from scipy.ndimage import label, maximum_filter
from skimage.morphology import local_maxima
from skimage.segmentation import watershed
from pyproj import Transformer,Geod

def run(path,out):
    out=Path(out);out.mkdir(parents=True,exist_ok=True)
    db=sqlite3.connect(f"file:{Path(path).resolve()}?mode=ro",uri=True)
    assert db.execute("PRAGMA integrity_check").fetchone()==("ok",)
    geod=Geod(ellps="WGS84")
    summaries=[]
    for (site,) in db.execute("SELECT id FROM scope ORDER BY id"):
        features=[];total=0;positive=0;assigned=0;tile_count=0
        for tile,crs,aff in db.execute("SELECT DISTINCT t.key,t.crs,t.affine FROM tile t JOIN height h ON t.key=h.tile WHERE h.site=?",(site,)):
            tile_count+=1
            r0,r1,c0,c1=db.execute("SELECT min(row),max(row),min(col),max(col) FROM height WHERE site=? AND tile=?",(site,tile)).fetchone()
            h=np.full((r1-r0+1,c1-c0+1),-1,dtype=np.int32)
            for r,c,v in db.execute("SELECT row,col,height_m FROM height WHERE site=? AND tile=? AND valid=1",(site,tile)):
                h[r-r0,c-c0]=v
            mask=h>0;total+=int((h>=0).sum());positive+=int(mask.sum())
            if not mask.any():continue
            maxima=local_maxima(h,connectivity=2,allow_borders=True)&mask
            markers,n=label(maxima,structure=np.ones((3,3),dtype=int))
            crowns=watershed(-h,markers,mask=mask,connectivity=np.ones((3,3),dtype=bool))
            assigned+=int((crowns>0).sum())
            assert np.array_equal(crowns>0,mask)
            a=Affine(*json.loads(aff));t=Transformer.from_crs(crs,4326,always_xy=True)
            assert a.b==0 and a.d==0
            counts=np.bincount(crowns.ravel(),minlength=n+1)
            row_area=[]
            for r in range(h.shape[0]):
                p=[a*(c0,r+r0),a*(c0+1,r+r0),a*(c0+1,r+r0+1),a*(c0,r+r0+1)]
                lon,lat=t.transform(*zip(*p));area,_=geod.polygon_area_perimeter(lon,lat);row_area.append(abs(area))
            areas=np.bincount(crowns.ravel(),weights=np.broadcast_to(np.array(row_area)[:,None],h.shape).ravel(),minlength=n+1)
            # Choose a deterministic representative cell of each connected maximum plateau.
            rr,cc=np.where(markers>0)
            labs=markers[rr,cc]; unique,first=np.unique(labs,return_index=True)
            assert len(unique)==n
            # flag crowns adjacent to missing data, polygon boundary or tile edge
            edge=mask & (maximum_filter((h<0).astype(np.uint8),size=3,mode="constant",cval=1)>0)
            edge_labels=set(crowns[edge].tolist())
            for k,i in zip(unique,first):
                r,c=int(rr[i]),int(cc[i]);x,y=a*(c+c0+.5,r+r0+.5);lon,lat=t.transform(x,y)
                features.append({"type":"Feature","geometry":{"type":"Point","coordinates":[lon,lat]},"properties":{"id":f"{site}:{tile}:{k}","height_m":int(h[r,c]),"segment_pixels":int(counts[k]),"segment_area_m2":float(areas[k]),"boundary_censored":int(k) in edge_labels,"status":"unvalidated_crown_candidate"}})
        report={"site":site,"valid_pixels":total,"positive_height_pixels":positive,"segmented_pixels":assigned,"tiles":tile_count,"candidate_count":len(features),"boundary_candidates":sum(f["properties"]["boundary_censored"] for f in features),"validated_tree_count":None,"method":"8-connected regional maxima and watershed, all positive height cells, no height or spacing cutoff; tile seams may split crowns"}
        summaries.append(report)
        (out/f"{site}.geojson").write_text(json.dumps({"type":"FeatureCollection","features":features},separators=(",",":"),allow_nan=False))
    (out/"summary.json").write_text(json.dumps(summaries,indent=2,allow_nan=False))
    print(json.dumps(summaries),flush=True)
if __name__=="__main__":run(sys.argv[1],sys.argv[2])
