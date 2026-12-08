import unittest
from balance.balance import Balance
from transaction.transaction import Transaction
from transaction.transaction_category import TransactionCategory


class TestBalance(unittest.TestCase):

    def setUp(self):
        self.balance = Balance.get_instance()
        self.balance.reset()

    def test_initial_balance(self):
        self.assertEqual(self.balance.get_balance(), 0.0)

    def test_singleton_instance(self):
        balance1 = Balance.get_instance()
        balance2 = Balance.get_instance()
        self.assertIs(balance1, balance2)

    def test_add_income(self):
        self.balance.add_income(100)
        self.assertEqual(self.balance.get_balance(), 100)

    def test_add_expense(self):
        self.balance.add_expense(40)
        self.assertEqual(self.balance.get_balance(), -40)

    def test_apply_transaction_income(self):
        t = Transaction(150, TransactionCategory.INCOME)
        self.balance.apply_transaction(t)
        self.assertEqual(self.balance.get_balance(), 150)

    def test_apply_transaction_expense(self):
        t = Transaction(60, TransactionCategory.EXPENSE)
        self.balance.apply_transaction(t)
        self.assertEqual(self.balance.get_balance(), -60)

    def test_apply_transaction_invalid_category(self):
        class FakeCategory:
            pass
        t = Transaction(100, FakeCategory())
        with self.assertRaises(ValueError):
            self.balance.apply_transaction(t)

    def test_reset(self):
        self.balance.add_income(100)
        self.balance.add_expense(50)
        self.balance.reset()
        self.assertEqual(self.balance.get_balance(), 0.0)

    def test_direct_construction_returns_singleton(self):
        self.assertIs(Balance(), Balance.get_instance())

    def test_direct_construction_does_not_discard_balance(self):
        self.balance.add_income(250)
        Balance()
        self.assertEqual(self.balance.get_balance(), 250)

    def test_reset_preserves_singleton_identity(self):
        before = Balance.get_instance()
        before.reset()
        self.assertIs(before, Balance.get_instance())

    def test_expense_may_drive_balance_negative(self):
        self.balance.add_income(30)
        self.balance.add_expense(100)
        self.assertEqual(self.balance.get_balance(), -70)

    def test_cumulative_transactions(self):
        for txn in [
            Transaction(100, TransactionCategory.INCOME),
            Transaction(50, TransactionCategory.EXPENSE),
            Transaction(200, TransactionCategory.INCOME),
            Transaction(75, TransactionCategory.EXPENSE),
        ]:
            self.balance.apply_transaction(txn)
        self.assertEqual(self.balance.get_balance(), 175)

    def test_apply_transaction_invalid_category_leaves_balance_unchanged(self):
        class FakeCategory:
            pass

        self.balance.add_income(100)
        with self.assertRaises(ValueError):
            self.balance.apply_transaction(Transaction(40, FakeCategory()))
        self.assertEqual(self.balance.get_balance(), 100)

    def test_summary_reports_current_balance(self):
        self.balance.add_income(1325)
        self.assertEqual(self.balance.summary(), "Net balance: $1325.00")

    def test_summary_reports_negative_balance(self):
        self.balance.add_expense(40.5)
        self.assertEqual(self.balance.summary(), "Net balance: $-40.50")


if __name__ == "__main__":
    unittest.main()
