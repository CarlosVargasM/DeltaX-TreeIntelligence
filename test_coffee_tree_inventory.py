import unittest
from coffee_tree_inventory import summarize
class InventoryTest(unittest.TestCase):
    def test_classes_and_evidence(self):
        result=summarize([
          {"id":"coffee","plant_class":"coffee"},
          {"id":"tree1","plant_class":"non_coffee_tree","validated":True,"scientific_name":"Test species","individual_species_evidence":"fixture"},
          {"id":"tree2","plant_class":"non_coffee_tree","scientific_name":"No evidence"},
          {"id":"unknown","plant_class":"unknown"}],territory_id="fixture",geometry_sha256="fixture",source="unit test",observation_date="2026-01-01",observed_ha=1)
        self.assertEqual(result["candidate_count"],2)
        self.assertEqual(result["verified_subset_count"],1)
        self.assertEqual(result["unidentified_candidate_count"],1)
        self.assertEqual(result["unresolved_plant_class_count"],1)
        self.assertIsNone(result["validated_count"])
    def test_missing_inventory(self):
        r=summarize(None,territory_id="fixture",geometry_sha256="fixture",source="unit test",observation_date="2026-01-01",observed_ha=1)
        self.assertIsNone(r["candidate_count"])
if __name__=="__main__":unittest.main()
