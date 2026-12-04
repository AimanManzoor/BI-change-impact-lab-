import unittest

from src.contract_check import validate


class TestDataContracts(unittest.TestCase):

    def statuses(self, scenario):
        return {
            row["view"]: row["status"]
            for row in validate(scenario)
        }

    def test_baseline(self):

        self.assertEqual(
            self.statuses("baseline"),
            {
                "order_summary": "PASS",
                "regional_sales": "PASS",
                "customer_directory": "PASS"
            }
        )

    def test_column_rename(self):

        results = self.statuses("rename")

        self.assertEqual(results["order_summary"], "FAIL")
        self.assertEqual(results["regional_sales"], "FAIL")
        self.assertEqual(results["customer_directory"], "PASS")

    def test_calculation_change(self):

        results = self.statuses("calculation")

        self.assertEqual(results["order_summary"], "FAIL")
        self.assertEqual(results["regional_sales"], "FAIL")
        self.assertEqual(results["customer_directory"], "PASS")

    def test_invalid_scenario(self):

        with self.assertRaises(ValueError):
            validate("unsupported")


if __name__ == "__main__":
    unittest.main()
