import copy
import json
import unittest
from coffee_shade_models import derive

def example(model, metrics):
    return {"territory":"SV-05","execution_run":12,"original_revision":"fixture","period":["2025-01-01","2026-04-30"],"results":[{"model":model,"weather":"cell","days":485,"metrics":metrics}]}
def metric(variable, value, unit=None):
    m={"variable":variable,"min":value,"max":value,"mean":value,"last":value,"finite_days":485}
    if unit:m["unit"]=unit
    return m
class ShadeModelTest(unittest.TestCase):
    def setUp(self):
        self.caf=example("CAF2021 v1.1",[metric("Shade_f",.05,"(-)"),metric("CabgT_f",.05,"(kgC m-2)"),metric("CT_f",.08,"(kgC m-2)")])
        self.dyn=example("DynACof 1.5.1",[metric("LAI_Tree",.5),metric("Stocking_Tree",.025)])
    def test_separate_scenarios_and_units(self):
        r=derive(self.caf,self.dyn)
        self.assertEqual(len(r["scenarios"]),2)
        self.assertAlmostEqual(r["scenarios"][0]["metrics"]["aboveground_carbon_tC_ha"]["last"],.5)
        self.assertEqual(r["scenarios"][1]["metrics"]["model_stocking_trees_ha"]["last"],250)
        self.assertIsNone(r["inventory"]["non_coffee_tree_count"])
        self.assertFalse(r["scenarios"][1]["species_identified"])
    def test_panama_excluded(self):
        self.caf["territory"]="PA-ANCON-01"
        with self.assertRaises(ValueError):derive(self.caf,self.dyn)
    def test_full_sun_control_not_imported(self):
        zero=copy.deepcopy(self.caf["results"][0]);zero["scenario"]="full_sun"
        for x in zero["metrics"]:
            for k in ("min","max","mean","last"):x[k]=0
        self.caf["results"].append(zero)
        self.assertEqual(len(derive(self.caf,self.dyn)["scenarios"]),2)
        zero["metrics"][0]["max"]=.1
        with self.assertRaises(ValueError):derive(self.caf,self.dyn)
    def test_unverified_rejected(self):
        self.dyn["results"][0]["metrics"][0]["finite_days"]=484
        with self.assertRaises(ValueError):derive(self.caf,self.dyn)
if __name__=="__main__":unittest.main()
