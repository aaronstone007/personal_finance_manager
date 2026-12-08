# balance_observer.py

class IBalanceObserver:
    """
    Interface for objects that react to balance changes.

    Implementations receive the Balance instance itself, so they can read the
    post-transaction balance and anything else the subject exposes.
    """

    def update(self, balance, transaction):
        """Handle balance updates."""
        raise NotImplementedError("Subclasses must implement update method.")


class PrintObserver(IBalanceObserver):
    """Observer that reports each applied transaction to standard output."""

    def update(self, balance, transaction):
        """Print balance update message."""
        print(
            f"[update] Applied {transaction} "
            f"-> balance is now ${balance.get_balance():.2f}"
        )


class LowBalanceAlertObserver(IBalanceObserver):
    """
    Observer that warns when the balance falls below a threshold.

    Attributes:
        threshold: The balance at or above which no alert is raised.
        alert_triggered (bool): Whether the balance is currently below the
            threshold. This is recomputed on every notification.
    """

    def __init__(self, threshold):
        """Store the threshold and start in the untriggered state."""
        self.threshold = threshold
        self.alert_triggered = False

    def update(self, balance, transaction):
        """
        Alert if balance drops below threshold.

        alert_triggered is derived state: it is recomputed from the current
        balance on every notification, so it clears when the balance recovers
        and re-arms if the balance falls below the threshold again. A balance
        exactly equal to the threshold is not an alert.

        The message is printed only on the False -> True edge so a balance
        that stays low does not repeat the same line.
        """
        current = balance.get_balance()
        is_low = current < self.threshold

        if is_low and not self.alert_triggered:
            print(
                f"[ALERT] Balance ${current:.2f} is below "
                f"${self.threshold:.2f}"
            )

        self.alert_triggered = is_low
