"""Read only native CHMv2 windows for existing Panama scopes; output numerical SQLite."""
import json, math, sqlite3, hashlib, sys
from collections import defaultdict
from pathlib import Path
import numpy as np
import rasterio
from rasterio.features import geometry_mask
from rasterio.windows import from_bounds, Window
from shapely.geometry import shape, mapping, box
from shapely.ops import unary_union, transform
from pyproj import Transformer
PREFIX="https://dataforgood-fb-data.s3.amazonaws.com/forests/v2/global/dinov3_global_chm_v2_ml3/chm/"
IDS={"PA-PNM-01","PA-ANCON-01","PA-BIOMUSEO-01"}
def quad(x,y,z=10):
    return "".join(str(((x>>i)&1)+2*((y>>i)&1)) for i in range(z-1,-1,-1))
def run(path,out):
    raw=Path(path).read_bytes()
    groups=defaultdict(list)
    for f in json.loads(raw)["features"]:
        groups[f["properties"]["territory_id_proposed"]].append(shape(f["geometry"]))
    if set(groups)!=IDS: raise ValueError("Scope mismatch")
    db=sqlite3.connect(out)
    db.executescript("""CREATE TABLE IF NOT EXISTS scope(id TEXT PRIMARY KEY,geometry TEXT,source_sha256 TEXT);
    CREATE TABLE IF NOT EXISTS tile(key TEXT PRIMARY KEY,url TEXT,crs TEXT,affine TEXT);
    CREATE TABLE IF NOT EXISTS height(site TEXT,tile TEXT,row INTEGER,col INTEGER,height_m INTEGER,valid INTEGER,PRIMARY KEY(site,tile,row,col));
    CREATE TABLE IF NOT EXISTS progress(site TEXT,tile TEXT,status TEXT,expected INTEGER,valid INTEGER,error TEXT,PRIMARY KEY(site,tile));""")
    failures=0
    world=20037508.342789244
    span=2*world/1024
    for site,parts in groups.items():
        geom=unary_union(parts)
        if not geom.is_valid or geom.is_empty: raise ValueError(site)
        db.execute("INSERT OR REPLACE INTO scope VALUES(?,?,?)",(site,json.dumps(mapping(geom)),hashlib.sha256(raw).hexdigest()))
        g=transform(Transformer.from_crs(4326,3857,always_xy=True).transform,geom)
        west,south,east,north=g.bounds
        for x in range(math.floor((west+world)/span),math.floor((east+world)/span)+1):
            for y in range(math.floor((world-north)/span),math.floor((world-south)/span)+1):
                key=quad(x,y);url=PREFIX+key+".tif"
                try:
                    with rasterio.Env(GDAL_DISABLE_READDIR_ON_OPEN="EMPTY_DIR"):
                        with rasterio.open(url) as src:
                            if src.crs.to_epsg()!=3857 or src.count!=1: raise ValueError("Unexpected native grid")
                            clip=g.intersection(box(*src.bounds))
                            if clip.is_empty: raise ValueError("Tile does not intersect requested geometry")
                            w=from_bounds(*clip.bounds,transform=src.transform)
                            x0=max(0,math.floor(w.col_off));y0=max(0,math.floor(w.row_off))
                            x1=min(src.width,math.ceil(w.col_off+w.width));y1=min(src.height,math.ceil(w.row_off+w.height))
                            win=Window(x0,y0,x1-x0,y1-y0)
                            a=src.read(1,window=win,masked=True)
                            inside=geometry_mask([mapping(g)],out_shape=a.shape,transform=src.window_transform(win),invert=True)
                            valid=inside & ~np.ma.getmaskarray(a) & np.isfinite(a.data)
                            if not valid.any(): raise ValueError("No valid observations inside scope")
                            if np.any(a.data[valid]<0): raise ValueError("Negative height")
                            db.execute("INSERT OR REPLACE INTO tile VALUES(?,?,?,?)",(key,url,str(src.crs),json.dumps(list(src.transform)[:6])))
                            db.execute("DELETE FROM height WHERE site=? AND tile=?",(site,key))
                            db.executemany("INSERT INTO height VALUES(?,?,?,?,?,?)",((site,key,int(r)+y0,int(c)+x0,int(a.data[r,c]) if valid[r,c] else None,int(valid[r,c])) for r,c in zip(*np.where(inside))))
                            db.execute("INSERT OR REPLACE INTO progress VALUES(?,?,?,?,?,?)",(site,key,"done",int(inside.sum()),int(valid.sum()),None))
                    db.commit()
                except Exception as exc:
                    db.rollback();failures+=1
                    db.execute("INSERT OR REPLACE INTO progress VALUES(?,?,?,?,?,?)",(site,key,"error",None,None,str(exc)));db.commit()
    integrity=db.execute("PRAGMA integrity_check").fetchone()
    print("SQL integrity:",integrity)
    if integrity != ("ok",): failures+=1
    if {r[0] for r in db.execute("SELECT DISTINCT site FROM height WHERE valid=1")} != IDS: failures+=1
    print(db.execute("SELECT site,status,sum(expected),sum(valid) FROM progress GROUP BY site,status").fetchall())
    db.close()
    if failures: raise SystemExit(1)
if __name__=="__main__": run(sys.argv[1],sys.argv[2])
