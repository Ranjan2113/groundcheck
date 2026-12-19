import unittest
from checker import check, EXAMPLES, split


class Tests(unittest.TestCase):
    def test_examples(self):
        for name, expected in zip(EXAMPLES, [
            ["supported", "contradicted", "unsupported"], ["supported"]*2,
            ["unsupported"], ["contradicted"], ["unsupported"]
        ]):
            with self.subTest(name=name):
                report = check(**EXAMPLES[name])
                self.assertEqual([r["verdict"] for r in report["claims"]], expected)
                if name == "Mixed":
                    self.assertEqual(report["claims"][1]["evidence"], "Refunds take 5 business days.")
                    self.assertEqual(report["missing"], ["Products must be unused."])

    def test_empty(self):
        self.assertIsNone(check("Shipping is free.", "")["support_rate"])
        with self.assertRaises(ValueError):
            check("", "hello")

    def test_clauses(self):
        self.assertEqual(split("It costs $2.50, and shipping is free."), ["It costs $2.50", "shipping is free."])

    def test_coverage(self):
        self.assertFalse(check("ID is required.", "ID is required.", ["ID is required."])["missing"])
