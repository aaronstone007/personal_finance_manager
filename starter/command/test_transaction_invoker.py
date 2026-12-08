import unittest

from balance.balance import Balance
from balance.balance_observer import LowBalanceAlertObserver
from command.transaction_command import ApplyTransactionCommand
from command.transaction_invoker import TransactionInvoker
from transaction.transaction import Transaction
from transaction.transaction_category import TransactionCategory


class TestTransactionInvoker(unittest.TestCase):

    def setUp(self):
        self.balance = Balance.get_instance()
        self.balance.reset()
        self.balance.clear_observers()
        self.invoker = TransactionInvoker()

    def tearDown(self):
        self.balance.clear_observers()
        self.balance.reset()

    def _command(self, amount, category):
        return ApplyTransactionCommand(
            self.balance,
            Transaction(amount, category),
        )

    def test_execute_runs_command_and_records_it(self):
        command = self._command(100, TransactionCategory.INCOME)
        self.invoker.execute(command)

        self.assertEqual(self.balance.get_balance(), 100)
        self.assertEqual(self.invoker.history(), [command])

    def test_history_is_ordered_oldest_to_newest(self):
        first = self._command(100, TransactionCategory.INCOME)
        second = self._command(50, TransactionCategory.EXPENSE)
        self.invoker.execute(first)
        self.invoker.execute(second)

        self.assertEqual(self.invoker.history(), [first, second])

    def test_history_returns_a_copy(self):
        self.invoker.execute(self._command(100, TransactionCategory.INCOME))
        snapshot = self.invoker.history()
        snapshot.clear()

        self.assertEqual(len(self.invoker.history()), 1)

    def test_failed_command_does_not_enter_history(self):
        class FakeCategory:
            pass

        with self.assertRaises(ValueError):
            self.invoker.execute(self._command(10, FakeCategory()))

        self.assertEqual(self.invoker.history(), [])

    def test_undo_last_reverses_newest_command(self):
        self.invoker.execute(self._command(100, TransactionCategory.INCOME))
        self.invoker.execute(self._command(30, TransactionCategory.EXPENSE))
        self.assertEqual(self.balance.get_balance(), 70)

        self.invoker.undo_last()

        self.assertEqual(self.balance.get_balance(), 100)
        self.assertEqual(len(self.invoker.history()), 1)

    def test_repeated_undo_unwinds_in_reverse_order(self):
        self.invoker.execute(self._command(100, TransactionCategory.INCOME))
        self.invoker.execute(self._command(30, TransactionCategory.EXPENSE))
        self.invoker.execute(self._command(200, TransactionCategory.INCOME))
        self.assertEqual(self.balance.get_balance(), 270)

        self.invoker.undo_last()
        self.assertEqual(self.balance.get_balance(), 70)

        self.invoker.undo_last()
        self.assertEqual(self.balance.get_balance(), 100)

        self.invoker.undo_last()
        self.assertEqual(self.balance.get_balance(), 0.0)
        self.assertEqual(self.invoker.history(), [])

    def test_undo_last_on_empty_history_is_a_no_op(self):
        self.balance.add_income(42)

        self.assertIsNone(self.invoker.undo_last())
        self.assertEqual(self.balance.get_balance(), 42)

    def test_undo_last_returns_the_undone_command(self):
        command = self._command(100, TransactionCategory.INCOME)
        self.invoker.execute(command)

        self.assertIs(self.invoker.undo_last(), command)

    def test_undo_keeps_low_balance_alert_consistent(self):
        observer = LowBalanceAlertObserver(threshold=50)
        self.balance.register_observer(observer)

        self.invoker.execute(self._command(100, TransactionCategory.INCOME))
        self.invoker.execute(self._command(80, TransactionCategory.EXPENSE))
        self.assertTrue(observer.alert_triggered)

        self.invoker.undo_last()

        self.assertEqual(self.balance.get_balance(), 100)
        self.assertFalse(observer.alert_triggered)

    def test_clear_history_does_not_change_balance(self):
        self.invoker.execute(self._command(100, TransactionCategory.INCOME))
        self.invoker.clear_history()

        self.assertEqual(self.invoker.history(), [])
        self.assertEqual(self.balance.get_balance(), 100)


if __name__ == "__main__":
    unittest.main()
