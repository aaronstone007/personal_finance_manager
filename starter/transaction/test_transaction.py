import unittest
from transaction.transaction import Transaction
from transaction.transaction_category import TransactionCategory


class TestTransaction(unittest.TestCase):

    def test_transaction_creation(self):
        t = Transaction(100, TransactionCategory.EXPENSE)
        self.assertEqual(t.amount, 100)
        self.assertEqual(t.category, TransactionCategory.EXPENSE)

    def test_transaction_str(self):
        t = Transaction(50, TransactionCategory.INCOME)
        self.assertEqual(
            str(t),
            "Transaction($50, category='TransactionCategory.INCOME')"
        )

    def test_transaction_equality(self):
        t1 = Transaction(20, TransactionCategory.EXPENSE)
        t2 = Transaction(20, TransactionCategory.EXPENSE)
        t3 = Transaction(30, TransactionCategory.EXPENSE)
        self.assertEqual(t1, t2)
        self.assertNotEqual(t1, t3)

    def test_transaction_inequality_on_category(self):
        same_amount_income = Transaction(20, TransactionCategory.INCOME)
        same_amount_expense = Transaction(20, TransactionCategory.EXPENSE)
        self.assertNotEqual(same_amount_income, same_amount_expense)

    def test_transaction_not_equal_to_unrelated_type(self):
        t = Transaction(20, TransactionCategory.EXPENSE)
        self.assertNotEqual(t, "Transaction($20, category='expense')")
        self.assertNotEqual(t, 20)
        self.assertNotEqual(t, None)

    def test_transaction_str_with_float_amount(self):
        t = Transaction(75.5, TransactionCategory.EXPENSE)
        self.assertEqual(
            str(t),
            "Transaction($75.5, category='TransactionCategory.EXPENSE')"
        )

    def test_transaction_repr_matches_str(self):
        t = Transaction(10, TransactionCategory.INCOME)
        self.assertEqual(repr(t), str(t))

    def test_equal_transactions_hash_alike(self):
        t1 = Transaction(20, TransactionCategory.EXPENSE)
        t2 = Transaction(20, TransactionCategory.EXPENSE)
        self.assertEqual(hash(t1), hash(t2))
        self.assertEqual(len({t1, t2}), 1)


if __name__ == "__main__":
    unittest.main()
