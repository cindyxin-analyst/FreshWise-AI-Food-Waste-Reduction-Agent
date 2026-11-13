import unittest
from tempfile import TemporaryDirectory
from pathlib import Path
from agent.batch import run_portfolio

class PortfolioTests(unittest.TestCase):
    def test_portfolio_all_lots_and_verified(self):
        with TemporaryDirectory() as d:
            result = run_portfolio(Path(d))
            self.assertEqual(result["inventory_rows"], 603)
            self.assertEqual(result["eligible_decisions"] + result["statuses"].get("escalated", 0),603)
            self.assertEqual(result["independent_verification_failures"],0)
            self.assertGreaterEqual(result["modeled_contribution_difference_usd"],0)
            self.assertLessEqual(result["modeled_unsold_difference_units"],0)
if __name__ == "__main__": unittest.main()
