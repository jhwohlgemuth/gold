#!/usr/bin/env python3
"""Tests for the planning wiki validator."""

from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from validate_wiki import validate_repository


PLAN = """---
type: Plan
title: Example
description: Example plan.
difficulty: low
impact: medium
package: [workspace]
tags: [example]
status: ready
execution: phased
phase_budget_hours: 5
---

# Goal

Example.

# Execution phases

## EX-01 — Example outcome

- Status: ready
- Budget: 5 active hours maximum
- Prerequisites: none
- Exact write set: `example.txt`
- Primary integration lock: none
- Outcome: Produce the example.
- Focused validation: `true`
- Handoff: Record the result.
"""

COORDINATION = """---
type: Plan
title: Coordination
code: E-CO
description: Coordination record.
difficulty: high
impact: critical
package: [workspace]
tags: [coordination]
status: proposed
execution: coordination
---

# Goal

Coordinate child plans.
"""

DUPLICATE_PHASE = """

## EX-01 — Duplicate outcome

- Status: planned
- Budget: 5 active hours maximum
- Prerequisites: none
- Exact write set: `duplicate.txt`
- Primary integration lock: none
- Outcome: Produce the duplicate.
- Focused validation: `true`
- Handoff: Record the duplicate.
"""


class ValidatorTests(unittest.TestCase):
    def _repository(self, plan: str = PLAN) -> Path:
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        root = Path(temporary.name)
        wiki = root / ".wiki"
        feature = wiki / "features"
        feature.mkdir(parents=True)
        (feature / "example.md").write_text(plan, encoding="utf-8")
        (feature / "index.md").write_text("[Example](example.md)\n", encoding="utf-8")
        (wiki / "coordination.md").write_text(COORDINATION, encoding="utf-8")
        (wiki / "index.md").write_text(
            "The portfolio contains 1 executable plan and one coordination record.\n"
            "[Example](features/example.md)\n[Coordination](coordination.md)\n",
            encoding="utf-8",
        )
        membership = "[Example](features/example.md)\n[Coordination](coordination.md)\n"
        (wiki / "parallel-execution.md").write_text(membership, encoding="utf-8")
        (wiki / "plan-network.md").write_text(membership, encoding="utf-8")
        return root

    def test_budget_over_five_hours_is_rejected(self) -> None:
        root = self._repository(PLAN.replace("5 active hours maximum", "6 active hours maximum"))
        self.assertTrue(any("[PLN-PHASE-03]" in error for error in validate_repository(root)))

    def test_broken_link_is_rejected(self) -> None:
        root = self._repository(PLAN + "\n[Missing](missing.md)\n")
        self.assertTrue(any("broken link" in error for error in validate_repository(root)))

    def test_completed_checklist_is_rejected(self) -> None:
        root = self._repository(PLAN + "\n- [x] old task\n")
        self.assertTrue(any("[PLN-PRUNE-01]" in error for error in validate_repository(root)))

    def test_completed_section_is_rejected(self) -> None:
        root = self._repository(PLAN + "\n## Completed work\n\nHistorical record.\n")
        self.assertTrue(any("[PLN-PRUNE-02]" in error for error in validate_repository(root)))

    def test_completed_phase_status_is_rejected(self) -> None:
        root = self._repository(PLAN.replace("Status: ready", "Status: complete"))
        self.assertTrue(any("[PLN-STAT-02]" in error for error in validate_repository(root)))

    def test_unknown_operating_system_label_is_rejected(self) -> None:
        root = self._repository(PLAN.replace("tags: [example]", "tags: [example, os:window]"))
        self.assertTrue(any("unsupported operating-system label `os:window`" in error for error in validate_repository(root)))

    def test_supported_operating_system_label_is_accepted(self) -> None:
        root = self._repository(PLAN.replace("tags: [example]", "tags: [example, os:windows]"))
        self.assertFalse(any("operating-system label" in error for error in validate_repository(root)))

    def test_in_progress_plan_requires_an_in_progress_phase(self) -> None:
        root = self._repository(PLAN.replace("status: ready", "status: in-progress"))
        self.assertTrue(any("[PLN-STAT-03]" in error for error in validate_repository(root)))

    def test_in_progress_plan_with_an_active_phase_passes(self) -> None:
        active = PLAN.replace("status: ready", "status: in-progress").replace("- Status: ready", "- Status: in-progress")
        self.assertEqual(validate_repository(self._repository(active)), [])

    def test_dangling_prerequisite_is_rejected(self) -> None:
        root = self._repository(PLAN.replace("Prerequisites: none", "Prerequisites: XX-99"))
        self.assertTrue(any("unknown prerequisite" in error for error in validate_repository(root)))

    def test_duplicate_phase_id_is_rejected(self) -> None:
        root = self._repository(PLAN + DUPLICATE_PHASE)
        self.assertTrue(any("duplicate phase ID" in error for error in validate_repository(root)))

    def test_epic_is_validated_as_a_coordination_entry(self) -> None:
        root = self._repository()
        epic = root / ".wiki" / "coordination.md"
        epic.write_text(COORDINATION.replace("type: Plan", "type: Epic"), encoding="utf-8")
        self.assertEqual(validate_repository(root), [])
        epic.write_text(COORDINATION.replace("type: Plan", "type: Epic").replace("execution: coordination", "execution: phased"), encoding="utf-8")
        self.assertTrue(any("[PLN-EPIC-01]" in error for error in validate_repository(root)))

    def test_empty_package_is_rejected(self) -> None:
        root = self._repository(PLAN.replace("package: [workspace]", "package: []"))
        self.assertTrue(any("[PLN-META-03]" in error for error in validate_repository(root)))

    def test_glob_write_set_is_rejected(self) -> None:
        root = self._repository(PLAN.replace("`example.txt`", "`src/*.rs`"))
        self.assertTrue(any("[PLN-PHASE-04]" in error for error in validate_repository(root)))

    def test_missing_metadata_is_rejected(self) -> None:
        root = self._repository(PLAN.replace("impact: medium\n", ""))
        self.assertTrue(any("[PLN-META-01]" in error for error in validate_repository(root)))

    def test_missing_phase_field_is_rejected(self) -> None:
        root = self._repository(PLAN.replace("- Handoff: Record the result.\n", ""))
        self.assertTrue(any("[PLN-PHASE-02]" in error for error in validate_repository(root)))

    def test_missing_portfolio_membership_is_rejected(self) -> None:
        root = self._repository()
        (root / ".wiki" / "parallel-execution.md").write_text("[Coordination](coordination.md)\n", encoding="utf-8")
        self.assertTrue(any("missing from parallel guide" in error for error in validate_repository(root)))

    def test_portfolio_count_mismatch_is_rejected(self) -> None:
        root = self._repository()
        index = root / ".wiki" / "index.md"
        index.write_text(index.read_text(encoding="utf-8").replace("contains 1 executable", "contains 2 executable"), encoding="utf-8")
        self.assertTrue(any("portfolio count" in error for error in validate_repository(root)))

    def test_unresolved_write_set_is_rejected(self) -> None:
        root = self._repository(PLAN.replace("`example.txt`", "TBD"))
        self.assertTrue(any("[PLN-PHASE-04]" in error for error in validate_repository(root)))

    def test_progress_note_in_wiki_passes(self) -> None:
        root = self._repository()
        (root / ".wiki" / "progress.md").write_text("## Implementation\n\nNext: CALC-02 in [Example](features/example.md).\n", encoding="utf-8")
        self.assertEqual(validate_repository(root), [])

    def test_valid_repository_passes(self) -> None:
        self.assertEqual(validate_repository(self._repository()), [])

    def test_waiting_on_validation_phase_derives_plan_status(self) -> None:
        waiting = PLAN.replace("- Status: ready", "- Status: waiting-on-validation").replace("status: ready", "status: waiting-on-validation")
        self.assertEqual(validate_repository(self._repository(waiting)), [])

    def test_zero_budget_is_rejected(self) -> None:
        root = self._repository(PLAN.replace("5 active hours maximum", "0 active hours maximum"))
        self.assertTrue(any("[PLN-PHASE-03]" in error for error in validate_repository(root)))


if __name__ == "__main__":
    unittest.main()
