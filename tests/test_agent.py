import unittest
from unittest.mock import patch
from agent.core import run_agent, read_inventory, TOOLS

class FoodWasteAgentTests(unittest.TestCase):
    def test_typical_decision(self):
        r = run_agent({"intent":"recommend_markdown", "lot_id":"STRAW-001"})
        self.assertEqual(r["status"], "recommendation_pending_approval")
        self.assertEqual(r["recommended_option"]["discount_rate"], .2)
        self.assertEqual(r["recommended_option"]["expected_contribution_usd"], 300.)
        self.assertTrue(r["independent_verification"]["pass"])
        self.assertEqual(len(r["all_options"]), 3)

    def test_changed_conditions(self):
        baseline = run_agent({"lot_id":"STRAW-001"})
        boosted = run_agent({"lot_id":"STRAW-001", "demand_multiplier": 2.0})
        self.assertEqual(baseline["recommended_option"]["discount_rate"], .2)
        self.assertEqual(boosted["recommended_option"]["discount_rate"], 0.)
        self.assertTrue(boosted["independent_verification"]["pass"])

    def test_missing_critical_input(self):
        r = run_agent({"intent":"recommend_markdown"})
        self.assertEqual(r["status"], "escalated")
        self.assertEqual(r["reason_code"], "missing_information")

    def test_conflicting_infeasible(self):
        r = run_agent({"lot_id":"STRAW-001", "max_waste_units": 0})
        self.assertEqual(r["status"], "escalated")
        self.assertEqual(r["reason_code"], "infeasible")

    def test_unsupported_action(self):
        r = run_agent({"intent":"apply_markdown", "lot_id":"STRAW-001"})
        self.assertEqual(r["status"], "escalated")
        self.assertEqual(r["reason_code"], "unsupported_request")
        self.assertEqual(len(r["trace"]), 1)

    def test_food_safety_age(self):
        r = run_agent({"lot_id":"SALAD-002"}, today="2026-11-06")
        self.assertEqual(r["reason_code"], "stale_data")

    def test_slash_separated_csv_record_date(self):
        inventory = read_inventory()
        inventory[0]["record_date"] = "2026/11/1"  # The original user-reported failure
        with patch.dict(TOOLS, {"retrieve_inventory": lambda: inventory}):
            result = run_agent({"lot_id": "STRAW-001"})
        self.assertEqual(result["status"], "recommendation_pending_approval")
        self.assertEqual(result["recommended_option"]["discount_rate"], 0.2)
        self.assertTrue(result["independent_verification"]["pass"])

    def test_invalid_calendar_date_is_escalated(self):
        inventory = read_inventory()
        inventory[0]["record_date"] = "2026/13/40"
        with patch.dict(TOOLS, {"retrieve_inventory": lambda: inventory}):
            result = run_agent({"lot_id": "STRAW-001"})
        self.assertEqual(result["reason_code"], "invalid_data")

    def test_expanded_inventory_size_and_uniqueness(self):
        rows = read_inventory()
        self.assertEqual(len(rows), 603)
        self.assertEqual(len({r["lot_id"] for r in rows}), len(rows))
        self.assertEqual(len({r["product"] for r in rows}), 30)
        self.assertEqual(len({r["store_id"] for r in rows}), 20)

    def test_temperature_hold_escalates(self):
        inventory = read_inventory()
        inventory[0]["temperature_check"] = "HOLD"
        with patch.dict(TOOLS,{"retrieve_inventory":lambda:inventory}):
            r=run_agent({"lot_id":"STRAW-001"})
        self.assertEqual(r["reason_code"], "food_safety_review")

    def test_policy_answer_routing(self):
        r = run_agent({"intent":"explain_policy"})
        self.assertEqual(r["status"], "answered")
        self.assertEqual([t["tool"] for t in r["trace"]], ["retrieve_policy", "retrieve_procedure"])

if __name__ == "__main__":
    unittest.main()
