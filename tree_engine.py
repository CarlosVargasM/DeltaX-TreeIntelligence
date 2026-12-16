"""Local analysis of previously acquired canopy-height rasters; no network or acquisition."""
import numpy as np
from scipy.ndimage import maximum_filter, label

def analyze(height, inside, pixel_area_m2, min_height_m, separation_pixels):
    """Explicit caller-selected parameters, not calibrated tree inventory."""
    h=np.asarray(height,dtype=float)
    inside=np.asarray(inside,dtype=bool)
    if h.ndim!=2 or h.shape!=inside.shape or not np.isfinite(pixel_area_m2) or pixel_area_m2<=0:
        raise ValueError("Invalid grid")
    if not np.isfinite(min_height_m) or min_height_m<=0 or not isinstance(separation_pixels,int) or separation_pixels<1:
        raise ValueError("Explicit positive height and separation required")
    valid=inside & np.isfinite(h) & (h>=0)
    if not valid.any():
        return {"observed_ha":0,"canopy_ha":None,"mean_canopy_height_m":None,"candidate_count":None,"candidates":[]}
    canopy=valid & (h>=min_height_m)
    z=np.where(canopy,h,-np.inf)
    peaks=canopy & (z==maximum_filter(z,size=2*separation_pixels+1,mode="constant",cval=-np.inf))
    groups,n=label(peaks,structure=np.ones((3,3),dtype=int))
    points=[]
    for i in range(1,n+1):
        rr,cc=np.where(groups==i)
        k=int(np.argmax(h[rr,cc]))
        points.append({"row":int(rr[k]),"col":int(cc[k]),"height_m":float(h[rr[k],cc[k]])})
    return {"observed_ha":float(valid.sum()*pixel_area_m2/10000),"canopy_ha":float(canopy.sum()*pixel_area_m2/10000),"mean_canopy_height_m":float(h[canopy].mean()) if canopy.any() else None,"candidate_count":len(points),"candidates":points}


def georeference_candidates(candidates, transform, crs):
    """Attach pixel-center coordinates in the supplied native CRS, without assuming WGS84."""
    if not isinstance(crs,str) or not crs.strip():
        raise ValueError("Explicit CRS required")
    t=np.asarray(transform,dtype=float)
    if t.shape!=(6,) or not np.isfinite(t).all():
        raise ValueError("Invalid affine transform")
    a,b,c,d,e,f=t
    if a*e-b*d==0: raise ValueError("Singular affine transform")
    result=[]
    for p in candidates:
        col,row=p["col"]+.5,p["row"]+.5
        result.append({**p,"x":float(a*col+b*row+c),"y":float(d*col+e*row+f),"crs":crs,"classification":"candidate"})
    return result


def integrated_inventory(height, inside, pixel_area_m2, min_height_m, separation_pixels, transform, crs):
    """Run existing detection and georeferencing together; retain model estimates."""
    result=analyze(height,inside,pixel_area_m2,min_height_m,separation_pixels)
    result["candidates"]=georeference_candidates(result["candidates"],transform,crs)
    result["method"]="local canopy-height maxima"
    result["parameters"]={"min_height_m":min_height_m,"separation_pixels":separation_pixels}
    result["validated_tree_count"]=None
    return result
