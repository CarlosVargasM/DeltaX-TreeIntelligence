"""Local canopy analysis for coffee pilots; does not change Panama tree scope."""
import math
def summarize(candidates,*,territory_id,geometry_sha256,source,observation_date,observed_ha):
    if not territory_id or not geometry_sha256 or not source or not observation_date:raise ValueError("Missing provenance")
    if not math.isfinite(observed_ha) or observed_ha<=0:raise ValueError("Missing observed area")
    if candidates is None:return {"territory_id":territory_id,"candidate_count":None,"validated_count":None,"species":[],"unidentified_candidate_count":None}
    seen=set(); species={}; unknown=0; verified=0; unknown_verified=0; unknown_class=0; count=0
    for r in candidates:
        ident=r["id"]
        if ident in seen:raise ValueError("Duplicate individual ID")
        seen.add(ident)
        if r.get("plant_class")=="coffee":continue
        if r.get("plant_class")!="non_coffee_tree":unknown_class+=1;continue
        count+=1; is_verified=r.get("validated") is True; verified+=int(is_verified)
        name=r.get("scientific_name") if r.get("individual_species_evidence") else None
        if not name:unknown+=1;unknown_verified+=int(is_verified);continue
        s=species.setdefault(name,{"scientific_name":name,"candidate_count":0,"verified_subset_count":0})
        s["candidate_count"]+=1;s["verified_subset_count"]+=int(is_verified)
    return {"territory_id":territory_id,"geometry_sha256":geometry_sha256,"source":source,"observation_date":observation_date,"observed_ha":observed_ha,"candidate_count":count,"validated_count":None,"verified_subset_count":verified,"species":list(species.values()),"unidentified_candidate_count":unknown,"unidentified_verified_subset_count":unknown_verified,"unresolved_plant_class_count":unknown_class,"inventory_complete":False}
