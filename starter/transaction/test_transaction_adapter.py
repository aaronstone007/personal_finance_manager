import unittest
from balance.balance import Balance
from transaction.external_income_transaction import ExternalFreelanceIncome
from transaction.transaction_adapter import TransactionAdapter
from transaction.transaction import Transaction
from transaction.transaction_category import TransactionCategory


class TestTransactionAdapter(unittest.TestCase):

    def test_adapter_converts_freelance_income(self):
        ext_txn = ExternalFreelanceIncome(
            500,
            "INV-12345",
            "Website development",
        )
        adapter = TransactionAdapter(ext_txn)
        txn = adapter.to_transaction()
        self.assertEqual(txn, Transaction(500, TransactionCategory.INCOME))

    def test_adapter_returns_internal_transaction_type(self):
        ext_txn = ExternalFreelanceIncome(
            500,
            "INV-12345",
            "Website development",
        )
        txn = TransactionAdapter(ext_txn).to_transaction()
        self.assertIsInstance(txn, Transaction)
        self.assertNotIsInstance(txn, ExternalFreelanceIncome)

    def test_adapter_keeps_external_record_reference(self):
        ext_txn = ExternalFreelanceIncome(
            500,
            "INV-12345",
            "Website development",
        )
        adapter = TransactionAdapter(ext_txn)
        self.assertIs(adapter.external_transaction, ext_txn)

    def test_adapted_transaction_applies_to_balance(self):
        balance = Balance.get_instance()
        balance.reset()
        ext_txn = ExternalFreelanceIncome(
            1200,
            "INV-98765",
            "Mobile App Project",
        )
        balance.apply_transaction(TransactionAdapter(ext_txn).to_transaction())
        self.assertEqual(balance.get_balance(), 1200)

    def test_adapter_maps_external_expense_type(self):
        class ExternalExpense:
            def __init__(self):
                self.amount = 80
                self.typ = "expense"

        txn = TransactionAdapter(ExternalExpense()).to_transaction()
        self.assertEqual(txn, Transaction(80, TransactionCategory.EXPENSE))

    def test_adapter_rejects_unsupported_external_type(self):
        class ExternalRefund:
            def __init__(self):
                self.amount = 25
                self.typ = "refund"

        adapter = TransactionAdapter(ExternalRefund())
        with self.assertRaises(ValueError) as ctx:
            adapter.to_transaction()
        self.assertIn("refund", str(ctx.exception))


if __name__ == "__main__":
    unittest.main()
