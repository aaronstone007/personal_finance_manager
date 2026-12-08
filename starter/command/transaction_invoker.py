# transaction_invoker.py


class TransactionInvoker:
    """
    Runs transaction commands and keeps an undo history.

    The invoker holds no reference to the balance; each command carries its
    own receiver, which keeps the invoker usable for any future command.
    """

    def __init__(self):
        """Start with an empty undo history."""
        self._history = []

    def execute(self, command):
        """
        Execute a command and record it for later undo.

        The command is appended only after execute() returns, so a command
        that raises never enters the history.
        """
        command.execute()
        self._history.append(command)
        return command

    def undo_last(self):
        """
        Undo the most recently executed command.

        An empty history is a normal state, not an error: this returns None
        and leaves the balance untouched.

        Returns:
            The undone command, or None if there was nothing to undo.
        """
        if not self._history:
            return None
        command = self._history.pop()
        command.undo()
        return command

    def history(self):
        """Return the executed commands, oldest first, as a copy."""
        return list(self._history)

    def clear_history(self):
        """Forget all recorded commands without undoing them."""
        self._history.clear()
