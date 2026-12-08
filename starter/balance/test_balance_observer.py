import io
import unittest
from contextlib import redirect_stdout

from transaction.transaction import Transaction
from transaction.transaction_category import TransactionCategory
from balance.balance import Balance
from balance.balance_observer import (
    IBalanceObserver,
    LowBalanceAlertObserver,
    PrintObserver,
)


class RecordingObserver(IBalanceObserver):
    """Test double that records every notification it receives."""

    def __init__(self):
        self.calls = []

    def update(self, balance, transaction):
        self.calls.append((balance.get_balance(), transaction))


class TestLowBalanceAlertObserver(unittest.TestCase):

    def setUp(self):
        self.balance = Balance.get_instance()
        self.balance.reset()

    def tearDown(self):
        self.balance.clear_observers()
        self.balance.reset()

    def test_alert_triggers_on_low_balance(self):
        observer = LowBalanceAlertObserver(threshold=50)
        self.balance.register_observer(observer)

        self.balance.apply_transaction(
            Transaction(100, TransactionCategory.INCOME)
        )
        self.assertFalse(observer.alert_triggered)

        self.balance.apply_transaction(
            Transaction(60, TransactionCategory.EXPENSE)
        )
        self.assertTrue(observer.alert_triggered)

        self.balance.apply_transaction(
            Transaction(100, TransactionCategory.INCOME)
        )
        self.assertFalse(observer.alert_triggered)

        self.balance.apply_transaction(
            Transaction(60, TransactionCategory.EXPENSE)
        )
        self.assertFalse(observer.alert_triggered)

        self.balance.apply_transaction(
            Transaction(60, TransactionCategory.EXPENSE)
        )
        self.assertTrue(observer.alert_triggered)

    def test_alert_starts_untriggered(self):
        observer = LowBalanceAlertObserver(threshold=50)
        self.assertEqual(observer.threshold, 50)
        self.assertFalse(observer.alert_triggered)

    def test_no_alert_at_exactly_the_threshold(self):
        observer = LowBalanceAlertObserver(threshold=50)
        self.balance.register_observer(observer)

        with redirect_stdout(io.StringIO()):
            self.balance.apply_transaction(
                Transaction(50, TransactionCategory.INCOME)
            )

        self.assertEqual(self.balance.get_balance(), 50)
        self.assertFalse(observer.alert_triggered)

    def test_alert_message_printed_once_while_balance_stays_low(self):
        observer = LowBalanceAlertObserver(threshold=100)
        self.balance.register_observer(observer)

        buffer = io.StringIO()
        with redirect_stdout(buffer):
            self.balance.apply_transaction(
                Transaction(10, TransactionCategory.EXPENSE)
            )
            self.balance.apply_transaction(
                Transaction(10, TransactionCategory.EXPENSE)
            )

        self.assertEqual(buffer.getvalue().count("[ALERT]"), 1)
        self.assertTrue(observer.alert_triggered)


class TestBalanceObserverRegistration(unittest.TestCase):

    def setUp(self):
        self.balance = Balance.get_instance()
        self.balance.reset()
        self.balance.clear_observers()

    def tearDown(self):
        self.balance.clear_observers()
        self.balance.reset()

    def test_interface_update_is_not_implemented(self):
        with self.assertRaises(NotImplementedError):
            IBalanceObserver().update(self.balance, None)

    def test_observer_receives_post_transaction_balance(self):
        observer = RecordingObserver()
        self.balance.register_observer(observer)

        txn = Transaction(100, TransactionCategory.INCOME)
        self.balance.apply_transaction(txn)

        self.assertEqual(observer.calls, [(100, txn)])

    def test_all_registered_observers_are_notified(self):
        first, second = RecordingObserver(), RecordingObserver()
        self.balance.register_observer(first)
        self.balance.register_observer(second)

        self.balance.apply_transaction(
            Transaction(10, TransactionCategory.INCOME)
        )

        self.assertEqual(len(first.calls), 1)
        self.assertEqual(len(second.calls), 1)

    def test_duplicate_registration_notifies_once(self):
        observer = RecordingObserver()
        self.balance.register_observer(observer)
        self.balance.register_observer(observer)

        self.balance.apply_transaction(
            Transaction(10, TransactionCategory.INCOME)
        )

        self.assertEqual(len(observer.calls), 1)

    def test_remove_observer_stops_notification(self):
        observer = RecordingObserver()
        self.balance.register_observer(observer)
        self.balance.apply_transaction(
            Transaction(10, TransactionCategory.INCOME)
        )
        self.balance.remove_observer(observer)
        self.balance.apply_transaction(
            Transaction(10, TransactionCategory.INCOME)
        )

        self.assertEqual(len(observer.calls), 1)

    def test_remove_unregistered_observer_is_silent(self):
        self.balance.remove_observer(RecordingObserver())

    def test_invalid_transaction_notifies_nobody(self):
        class FakeCategory:
            pass

        observer = RecordingObserver()
        self.balance.register_observer(observer)

        with self.assertRaises(ValueError):
            self.balance.apply_transaction(Transaction(10, FakeCategory()))

        self.assertEqual(observer.calls, [])

    def test_print_observer_reports_transaction_and_balance(self):
        self.balance.register_observer(PrintObserver())

        buffer = io.StringIO()
        with redirect_stdout(buffer):
            self.balance.apply_transaction(
                Transaction(50, TransactionCategory.EXPENSE)
            )

        output = buffer.getvalue()
        self.assertIn(
            "Transaction($50, category='TransactionCategory.EXPENSE')",
            output,
        )
        self.assertIn("$-50.00", output)


if __name__ == "__main__":
    unittest.main()
