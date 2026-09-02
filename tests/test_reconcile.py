"""Tests for the reconcile engine, driven through an in-memory provider.

No network, no credentials. Run from the repo root:

    python -m unittest
"""

from __future__ import annotations

import unittest
from typing import Optional

from bridge.providers.base import IdentityProvider
from bridge.reconcile import reconcile


class FakeProvider(IdentityProvider):
    """Records every write so a test can assert on exactly what happened."""

    name = "fake"

    def __init__(self, members: dict[str, str], directory: dict[str, str]) -> None:
        self.members = dict(members)        # email -> user id, current group state
        self.directory = dict(directory)    # email -> user id, every known account
        self.added: list[str] = []
        self.removed: list[str] = []

    def get_group_members(self, group_id: str) -> dict[str, str]:
        return dict(self.members)

    def resolve_user_id(self, email: str) -> Optional[str]:
        return self.directory.get(email)

    def add_user_to_group(self, group_id: str, user_id: str) -> None:
        self.added.append(user_id)

    def remove_user_from_group(self, group_id: str, user_id: str) -> None:
        self.removed.append(user_id)


class ReconcileTests(unittest.TestCase):
    def test_dry_run_computes_the_diff_without_writing(self):
        p = FakeProvider(members={"a@x.com": "1", "b@x.com": "2"},
                         directory={"a@x.com": "1", "b@x.com": "2", "c@x.com": "3"})
        result = reconcile(p, {"a@x.com", "c@x.com"}, "g1")
        self.assertEqual(result.to_add, ["c@x.com"])
        self.assertEqual(result.to_remove, ["b@x.com"])
        self.assertFalse(result.applied)
        self.assertEqual(p.added, [])
        self.assertEqual(p.removed, [])

    def test_apply_writes_adds_and_removes(self):
        p = FakeProvider(members={"a@x.com": "1", "b@x.com": "2"},
                         directory={"a@x.com": "1", "b@x.com": "2", "c@x.com": "3"})
        result = reconcile(p, {"a@x.com", "c@x.com"}, "g1", apply=True)
        self.assertTrue(result.applied)
        self.assertEqual(p.added, ["3"])
        self.assertEqual(p.removed, ["2"])

    def test_unknown_account_is_skipped_not_fatal(self):
        p = FakeProvider(members={}, directory={"known@x.com": "9"})
        result = reconcile(p, {"known@x.com", "ghost@x.com"}, "g1", apply=True)
        self.assertTrue(result.applied)
        self.assertEqual(p.added, ["9"])

    def test_empty_compliant_set_refuses_to_empty_the_group(self):
        p = FakeProvider(members={"a@x.com": "1"}, directory={"a@x.com": "1"})
        result = reconcile(p, set(), "g1", apply=True)
        self.assertIsNotNone(result.skipped_reason)
        self.assertFalse(result.applied)
        self.assertEqual(p.removed, [])

    def test_allow_empty_overrides_the_safety_valve(self):
        p = FakeProvider(members={"a@x.com": "1"}, directory={"a@x.com": "1"})
        result = reconcile(p, set(), "g1", apply=True, allow_empty=True)
        self.assertIsNone(result.skipped_reason)
        self.assertEqual(p.removed, ["1"])


if __name__ == "__main__":
    unittest.main()
