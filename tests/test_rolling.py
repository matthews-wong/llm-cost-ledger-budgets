import unittest

from costledger.budget import BudgetExceeded
from costledger.rolling import RollingBudgets


class FakeClock:
    def __init__(self) -> None:
        self.now = 0.0

    def __call__(self) -> float:
        return self.now


class RollingBudgetsTest(unittest.TestCase):
    def setUp(self):
        self.clock = FakeClock()
        self.budgets = RollingBudgets({"a": 100}, window_seconds=60, clock=self.clock)

    def test_refuses_over_limit_inside_window(self):
        self.budgets.reserve("a", 70)
        with self.assertRaises(BudgetExceeded):
            self.budgets.reserve("a", 31)

    def test_spend_ages_out_after_the_window(self):
        self.budgets.reserve("a", 100)
        self.clock.now = 61
        self.budgets.reserve("a", 100)
        self.assertEqual(self.budgets.remaining("a"), 0)

    def test_spend_ages_out_one_call_at_a_time(self):
        self.budgets.reserve("a", 60)
        self.clock.now = 30
        self.budgets.reserve("a", 40)
        self.clock.now = 70  # first call is out, second is still in
        self.assertEqual(self.budgets.remaining("a"), 60)

    def test_settle_replaces_the_reservation_with_actual_cost(self):
        self.budgets.reserve("a", 80)
        self.budgets.settle("a", 80, 25)
        self.assertEqual(self.budgets.remaining("a"), 75)

    def test_release_frees_the_reservation(self):
        self.budgets.reserve("a", 80)
        self.budgets.release("a", 80)
        self.assertEqual(self.budgets.remaining("a"), 100)

    def test_settle_after_aging_out_is_a_no_op(self):
        self.budgets.reserve("a", 80)
        self.clock.now = 120
        self.budgets.settle("a", 80, 10)
        self.assertEqual(self.budgets.remaining("a"), 100)

    def test_unknown_key_is_refused(self):
        with self.assertRaises(BudgetExceeded):
            self.budgets.reserve("zzz", 1)

    def test_non_positive_window_is_rejected(self):
        with self.assertRaises(ValueError):
            RollingBudgets({"a": 1}, window_seconds=0)


if __name__ == "__main__":
    unittest.main()
