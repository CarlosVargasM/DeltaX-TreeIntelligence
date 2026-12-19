"""Export only modeled coffee shade-tree variables from CoffeeProbability.
This is a scenario adapter, not a canopy detector or a Panama inventory.
"""
import argparse
import hashlib
import json
import math
from pathlib import Path

FIELDS={
    "CAF2021 v1.1":{
        "Shade_f":("fraction","shade_fraction",1),
        "CabgT_f":("kgC/m²","aboveground_carbon_tC_ha",10),
        "CT_f":("kgC/m²","total_tree_carbon_tC_ha",10),
    },
    "DynACof 1.5.1":{
        "LAI_Tree":("m²/m²","leaf_area_index",1),
        "Stocking_Tree":("tree/m²","model_stocking_trees_ha",10000),
    },
}
def derive(caf, dyn):
    scenarios=[]
    for doc,model,reference_species in (
        (caf,"CAF2021 v1.1","Inga (genus parameterization)"),
        (dyn,"DynACof 1.5.1","Erythrina poeppigiana (model reference)"),
    ):
        if doc.get("territory")!="SV-05":raise ValueError("Only the coffee pilot is supported; Panama excluded")
        if not isinstance(doc.get("execution_run"),int) or not doc.get("original_revision"):
            raise ValueError("Missing native execution provenance")
        if not doc.get("results"):raise ValueError("No native scenarios")
        keys=set()
        for r in doc["results"]:
            if r.get("scenario","shade")=="full_sun":
                # Only shade-tree scenarios are imported. Reject a mislabeled no-tree control.
                index={m["variable"]:m for m in r["metrics"]}
                if any(abs(index[field]["max"])>1e-9 for field in FIELDS[model]):raise ValueError("Nonzero tree output in full sun")
                continue
            if r.get("scenario","shade")!="shade":raise ValueError("Unknown scenario")
            if r["model"]!=model or r["days"]<=0:raise ValueError("Invalid model scenario")
            key=r["weather"]
            if key in keys:raise ValueError("Duplicate weather scenario")
            keys.add(key)
            index={m["variable"]:m for m in r["metrics"]}
            selected={}
            for variable,(unit,label,factor) in FIELDS[model].items():
                m=index[variable]
                if model.startswith("CAF") and m["unit"]!=("(-)" if variable=="Shade_f" else "(kgC m-2)"):
                    raise ValueError("Unexpected CAF input unit")
                if model.startswith("DynACof") and m.get("finite_days")!=r["days"]:
                    raise ValueError("Unverified DynACof variable")
                if any(not isinstance(m[k],(int,float)) or not math.isfinite(m[k]) or m[k]<0 for k in ("min","max","mean","last")):
                    raise ValueError("Invalid numeric metric")
                if not m["min"]<=m["mean"]<=m["max"] or not m["min"]<=m["last"]<=m["max"]:
                    raise ValueError("Inconsistent metric")
                if variable=="Shade_f" and m["max"]>1:raise ValueError("Shade not a fraction")
                selected[label]={"native_variable":variable,"native_unit":unit,"conversion_factor":factor,"min":m["min"]*factor,"max":m["max"]*factor,"mean":m["mean"]*factor,"last":m["last"]*factor}
            scenarios.append({"model":model,"weather":key,"days":r["days"],"period":doc["period"],"model_reference_species":reference_species,"species_identified":False,"native_execution_run":doc["execution_run"],"original_revision":doc["original_revision"],"metrics":selected})
    return {"territory":"SV-05","status":"model_reference_scenarios_only","scope":"Coffee shade-tree component only; no Panama parks included; not observed counts or species","calibrated":False,"inventory":{"coffee_count":None,"non_coffee_tree_count":None,"species_confirmed":None},"scenarios":scenarios}
def main():
    p=argparse.ArgumentParser()
    p.add_argument("--caf",type=Path,required=True)
    p.add_argument("--dyn",type=Path,required=True)
    p.add_argument("--output",type=Path,required=True)
    a=p.parse_args()
    data=derive(json.loads(a.caf.read_text()),json.loads(a.dyn.read_text()))
    data["inputs"]={f.name:hashlib.sha256(f.read_bytes()).hexdigest() for f in (a.caf,a.dyn)}
    data["source_repository"]="CarlosVargasM/DeltaX-CoffeeProbability"
    data["source_commit"]="61f01e257e46ce2874055220447fc6d67b177ea3"
    data["evidence_status"]="New native execution 50494215181; published CoffeeProbability summaries independently verified against checksummed daily CSV artifacts."
    a.output.parent.mkdir(parents=True,exist_ok=True)
    a.output.write_text(json.dumps(data,indent=2,allow_nan=False,ensure_ascii=False)+"\n")
if __name__=="__main__":main()
