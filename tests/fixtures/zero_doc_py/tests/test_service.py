import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from ledger.models import Entry  # noqa: E402
from ledger.service import InsufficientFunds, balance, transfer  # noqa: E402


class LedgerTests(unittest.TestCase):
    def test_balance_sums_matching_account(self):
        entries = [Entry("a", "kim", 1000), Entry("b", "kim", -300), Entry("c", "lee", 50)]
        self.assertEqual(balance(entries, "kim"), 700)

    def test_transfer_moves_funds_atomically(self):
        entries = [Entry("seed", "kim", 1000)]
        result = transfer(entries, "kim", "lee", 400, "t1")
        self.assertEqual(balance(result, "kim"), 600)
        self.assertEqual(balance(result, "lee"), 400)

    def test_transfer_rejects_overdraft(self):
        with self.assertRaises(InsufficientFunds):
            transfer([Entry("seed", "kim", 100)], "kim", "lee", 500, "t2")


if __name__ == "__main__":
    unittest.main()
