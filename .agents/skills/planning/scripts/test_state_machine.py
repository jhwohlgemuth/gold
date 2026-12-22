#!/usr/bin/env python3
"""The planning state machine model passes its checks and catches seeded defects."""

from __future__ import annotations

import contextlib
import io
import unittest
from unittest import mock

import state_machine


def check() -> int:
    with contextlib.redirect_stdout(io.StringIO()):
        return state_machine.main()


class StateMachineTests(unittest.TestCase):
    def test_model_passes(self) -> None:
        self.assertEqual(check(), 0)

    def test_ready_before_in_progress_is_caught(self) -> None:
        with mock.patch.object(state_machine, "URGENCY", ("ready", "in-progress", "blocked", "waiting-on-validation", "planned")):
            self.assertEqual(check(), 1)

    def test_waiting_before_blocked_is_caught(self) -> None:
        with mock.patch.object(state_machine, "URGENCY", ("in-progress", "ready", "waiting-on-validation", "blocked", "planned")):
            self.assertEqual(check(), 1)

    def test_starting_work_in_a_proposed_plan_is_caught(self) -> None:
        original = state_machine.successors

        def leaky(plan):
            moves = original(plan)
            extra = [
                ("leak", state_machine.replace(plan, phases=state_machine.with_status(plan, phase.identifier, "ready"), status=plan.status))
                for phase in plan.phases
                if plan.proposed and phase.status == "planned"
            ]
            return moves + extra

        with mock.patch.object(state_machine, "successors", leaky):
            self.assertEqual(check(), 1)


if __name__ == "__main__":
    unittest.main()
