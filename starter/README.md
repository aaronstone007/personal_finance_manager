# Design Reflection

Four patterns shape this application. The domain itself is deliberately thin — a signed
net balance and a stream of transactions — so nearly every decision worth defending is
structural: who owns the balance, how foreign data gets in, how side effects fire, and
how an action can be taken back.

## Singleton — `Balance`

**Problem.** The net balance is the one piece of state every other component reads and
writes. If two `Balance` objects can exist, then a transaction applied to one is invisible
to the other, and the bug surfaces far from its cause — an observer reporting a balance
that no longer matches the summary, for instance.

**Implementation choice.** Instance control lives in `__new__` rather than only in
`get_instance()`. `__new__` caches the object on the class and returns the cached one
thereafter, and `__init__` guards itself with an `_initialized` flag.

The common alternative is to leave `__new__` alone and have `__init__` raise on direct
construction. I rejected it because it makes the invariant advisory rather than
structural: it depends on every caller being told to use `get_instance()`. The `__new__`
approach means `Balance()` and `Balance.get_instance()` are simply the same thing, so
there is no code path that produces a second balance.

The `_initialized` guard matters for a subtler reason. Without it, a stray `Balance()`
re-runs initialization on the shared object and silently resets `_net_balance` to zero —
a balance that quietly loses its transactions is far worse than one that raises. The test
`test_direct_construction_does_not_discard_balance` exists specifically to pin that down.

**Trade-off, stated plainly.** This is global mutable state, with the usual costs. The
instance survives for the lifetime of the interpreter, so tests leak into one another
unless each one calls `reset()` in `setUp` — every `TestCase` here does, and the observer
tests also clear subscriptions in `tearDown`, because an observer left registered by an
earlier test keeps firing during later ones. It also makes `Balance` awkward to
substitute: a test that wants a throwaway balance cannot simply construct one. In a
larger system I would pass a single balance instance down from the composition root via
dependency injection and get the same "exactly one" guarantee without the global reach.
Singleton is the right answer to the assignment and an acceptable answer at this size;
it would not scale.

## Adapter — `TransactionAdapter`

**Problem.** `ExternalFreelanceIncome` is shaped for someone else's system. It carries
fields the domain has no use for (`invoice_id`, `description`), it names the transaction
direction `typ` instead of `category`, and it encodes that direction as the lowercase
string `"income"` rather than a `TransactionCategory`. Three mismatches, and the external
class is not mine to change.

**Implementation choice.** An object adapter that wraps the foreign instance instead of
inheriting from it. Wrapping is what keeps `ExternalFreelanceIncome` untouched and lets a
single adapter class absorb more than one external shape later.

The mapping is a class-level dictionary, not an `if typ == "income"` branch. Because
`ExternalFreelanceIncome` hard-codes `typ` to `"income"`, I could have ignored the field
entirely and returned `TransactionCategory.INCOME` unconditionally — and the provided test
would still pass. That is exactly why I did not: the test passing would have told me
nothing about whether the adapter actually translates. A lookup table with an explicit
`ValueError` on an unmapped type turns a future external expense record into a loud
failure instead of income with the wrong sign.

**Trade-off.** The adapter discards `invoice_id` and `description`. That is deliberate:
the domain has nowhere to put them, and adding fields to `Transaction` to carry external
metadata would leak a third party's schema into the core model. If provenance ever needs
tracking, it belongs in a separate record keyed by transaction, not bolted onto the value
object.

## Observer — `Balance` and `IBalanceObserver`

**Problem.** Things need to happen when the balance moves — log the change, warn about low
funds — and the list of those things will grow. Putting the printing and the threshold
check inside `apply_transaction` would mean editing the balance every time a new reaction
is needed, and would couple the core domain to console I/O.

**Implementation choice.** `Balance` keeps a list of observers and notifies them after a
successful update. Two details are load-bearing:

Notification happens *after* the mutation and *after* validation. Observers therefore
always read the post-transaction balance, and a transaction rejected for a bad category
notifies nobody. Validating the category before touching `_net_balance` is what gives that
second guarantee for free — there is no partial update to roll back.

`update()` receives the `Balance` instance, not a bare number. Passing the subject lets an
observer reach `summary()` or anything else it needs without widening the signature later.

**Trade-off.** The notification loop is synchronous and unguarded: an observer that raises
aborts the rest of the notifications, and one that blocks stalls the caller. Observers here
only print, so I left it simple rather than wrapping each call in a `try`. Swallowing
observer exceptions would hide real bugs in a project this size. I did iterate over a copy
of the list, so an observer that unsubscribes itself mid-notification cannot corrupt the
loop — a cheap fix for a genuinely confusing failure.

## Low-balance alerting: derived state, not latched

This deserves its own note, because it is the one place where the obvious implementation
is wrong.

`LowBalanceAlertObserver.alert_triggered` is recomputed on every notification as
`balance.get_balance() < threshold`. It is a statement about the balance *now*, not a
record of what has happened. So it clears by itself when income lifts the balance back
over the line, and re-arms when the balance falls again.

A latched flag — set `True` on the first dip and leave it — passes the first assertion in
the provided test and fails the third, where income restores the balance and the flag must
go back to `False`. The flag answers "am I low?", not "have I ever been low?".

The comparison is strictly `<`, so a balance exactly equal to the threshold is not an
alert. Printing is gated on the `False → True` edge so a balance that sits below the
threshold across several transactions does not repeat an identical line, while the flag
itself still reflects current state on every update.

## Command — `ApplyTransactionCommand` and `TransactionInvoker` (fourth pattern)

**Problem.** The three required patterns produce a correct balance but nothing can be taken
back. Once `apply_transaction` has folded an amount into `_net_balance`, the information
needed to reverse it is gone. For a finance tracker that is a real gap: mistyped entries
are the most ordinary thing a user does.

**Why Command over Strategy.** Strategy was the obvious alternative — a pluggable summary
formatter, or swappable interest calculations. I rejected it because it would have been
decorative. No requirement asks for summary formatting to vary, so a Strategy interface
here would add a seam around a variation point that does not exist, and the test for it
would amount to testing that a dictionary lookup works. Command earns its place by
enabling behavior that is otherwise impossible: it reifies each request as an object that
retains its own input, and that retained input is precisely what undo needs.

**Implementation choice: undo by inversion.** `undo()` does not snapshot and restore
`_net_balance`. It builds the inverse transaction — same amount, opposite category — and
pushes it back through `balance.apply_transaction()`.

Two consequences, both of which I wanted. The reversal is exact because it reuses the
balance's own arithmetic, so there is no second implementation of the math to drift out of
sync. And because it travels the normal path, observers are notified on undo, which keeps
`alert_triggered` consistent with the balance afterward instead of stale — the test
`test_undo_keeps_low_balance_alert_consistent` locks that behavior in. Snapshot-and-restore
would have been fewer lines but would clobber any change made after the snapshot and
bypass notification entirely.

The invoker appends to its history only after `execute()` returns, so a command that raises
never becomes undoable. `undo_last()` on an empty history returns `None` rather than
raising: having nothing left to undo is a normal state, not an error. The invoker holds no
reference to `Balance` — each command carries its own receiver — which keeps it reusable
for commands that have nothing to do with the balance.

**Trade-off.** Undo history lives in memory and dies with the process, and the invoker is
the only path that records history. A caller using `balance.apply_transaction()` directly
gets no undo. I kept that direct path working on purpose, since not every caller needs the
ceremony, but it does mean "undoable" is a property of how you call rather than of the
balance itself. A stricter design would make the command layer the only way in.

## Error handling philosophy

Two conditions raise, and both are cases where guessing would be worse than failing: an
unrecognized transaction category (the sign of the amount cannot be inferred) and an
unmapped external type (a gap in the adapter's translation table). Both are programmer
errors that should be loud.

A negative balance is not one of them. Overdraft is a real financial state, so
`add_expense` permits it and the low-balance observer is the mechanism for surfacing it.
Raising there would conflate "this is bad news" with "this is invalid."

Amount types are not validated. The value object stays free of defensive clutter, and a
non-numeric amount surfaces as a `TypeError` from the arithmetic itself, which is clear
enough.

## What I would change with more time

- Replace the Singleton with an injected balance, keeping one instance per run but removing
  the global reach and the test-isolation burden.
- Store amounts in integer cents. Floats are fine for this exercise, but repeated
  `+=` on floats accumulates representation error, and money deserves exact arithmetic.
- Give `Transaction` a timestamp and description so the balance can produce a real
  statement rather than only a net figure.
- Add redo on top of the invoker. The command objects already hold everything needed; it
  is a second stack.
