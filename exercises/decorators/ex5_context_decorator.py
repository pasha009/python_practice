"""
EX5: @contextmanager + decorator hybrid

Write `managed_transaction` using @contextmanager that:
- prints "BEGIN"
- yields a mock transaction object (just a dict {'log': []})
- on clean exit: prints "COMMIT"
- on exception: prints "ROLLBACK: <error message>", suppresses the exception

Then write a decorator `@transactional` (using your context manager)
that wraps any function so it runs inside a managed_transaction automatically.
The wrapped function receives the transaction as its LAST argument.

Expected output when running this file:
    BEGIN
    doing work, txn log: ['step1']
    COMMIT
    ---
    BEGIN
    ROLLBACK: something went wrong
    ---
    BEGIN
    auto work done, txn log: ['auto']
    COMMIT
"""

import functools
from contextlib import contextmanager


@contextmanager
def managed_transaction():
    raise NotImplementedError


def transactional(func):
    raise NotImplementedError


# ── test scaffold (don't modify) ──────────────────────────────────────────────
if __name__ == "__main__":
    # manual context manager use
    with managed_transaction() as txn:
        txn['log'].append('step1')
        print(f"  doing work, txn log: {txn['log']}")

    print("  ---")

    # exception path
    with managed_transaction() as txn:
        raise ValueError("something went wrong")

    print("  ---")

    # decorator use
    @transactional
    def do_work(x, txn):
        txn['log'].append('auto')
        print(f"  auto work done, txn log: {txn['log']}")

    do_work(42)
