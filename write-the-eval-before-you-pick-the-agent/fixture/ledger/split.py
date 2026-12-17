"""Splitting a bill between people."""


def split_bill(total_cents, people):
    """Split total_cents between `people` (a list of names). Returns {name: cents}."""
    if not people:
        raise ValueError("need at least one person")
    share = total_cents // len(people)
    return {p: share for p in people}
