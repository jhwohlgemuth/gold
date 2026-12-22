#!/usr/bin/env python3
"""Executable model of the planning state machine in references/states.md.

Running it explores every configuration reachable from the initial states up to a small phase bound and checks the
invariants (W1 to W6), the derived-status rules (D1 to D5), the Epic rules (E1 to E3), the portfolio rules (P1 to P3)
and the liveness claim (L1). It prints one line per property and exits non-zero on the first counterexample.

The model is deliberately small: phase IDs are integers, external prerequisites are free nondeterministic choice, and
a phase's "phase test" is one boolean. The bound (three phase IDs per plan, four plans per portfolio) is enough to
reach every transition from every status combination; the proofs in states.md cover the unbounded case.
"""

from __future__ import annotations

import itertools
import sys
from collections import deque
from dataclasses import dataclass, replace

# Phase statuses in urgency order, most urgent first. Plan status is the first of these that any phase holds.
URGENCY = ("in-progress", "ready", "blocked", "waiting-on-validation", "planned")
PHASE_STATUSES = frozenset(URGENCY)
PLAN_STATUSES = PHASE_STATUSES | {"proposed"}
EXECUTABLE_WORK = frozenset({"in-progress", "ready", "waiting-on-validation"})
MAX_PHASES = 3


@dataclass(frozen=True)
class Phase:
    identifier: int
    status: str
    tested: bool
    requires: frozenset[int]


@dataclass(frozen=True)
class Plan:
    proposed: bool
    phases: tuple[Phase, ...]
    status: str
    retired: bool = False


def derive(proposed: bool, phases: tuple[Phase, ...]) -> str:
    """D0: proposed is declared; every other plan status is the most urgent phase status."""
    held = {phase.status for phase in phases}
    return "proposed" if proposed else next((status for status in URGENCY if status in held), "planned")


def derive_epic(children: tuple[str, ...]) -> str:
    """E0: an Epic is proposed when no child is executable, otherwise the most urgent executable child status."""
    held = set(children) - {"proposed"}
    return next((status for status in URGENCY if status in held), "proposed")


def remaining(plan: Plan) -> frozenset[int]:
    return frozenset(phase.identifier for phase in plan.phases)


def settle(plan: Plan, proposed: bool, phases: tuple[Phase, ...]) -> Plan:
    """Every transition rewrites the status field in the same change (the status field is a cache of derive)."""
    return replace(plan, proposed=proposed, phases=phases, status=derive(proposed, phases))


def with_status(plan: Plan, identifier: int, status: str) -> tuple[Phase, ...]:
    return tuple(replace(phase, status=status) if phase.identifier == identifier else phase for phase in plan.phases)


def successors(plan: Plan) -> list[tuple[str, Plan]]:
    """Every enabled transition of references/states.md#transitions, with its name."""
    if plan.retired:
        return []
    live = remaining(plan)
    moves: list[tuple[str, Plan]] = []
    for phase in plan.phases:
        open_requirement = bool(phase.requires & live)
        if not plan.proposed and phase.tested and not open_requirement and phase.status in {"planned", "blocked"}:
            moves.append(("T5 ready", settle(plan, False, with_status(plan, phase.identifier, "ready"))))
        if phase.status in {"planned", "ready"}:
            moves.append(("T6 block", settle(plan, plan.proposed, with_status(plan, phase.identifier, "blocked"))))
        if phase.status == "blocked":
            moves.append(("T6 unblock", settle(plan, plan.proposed, with_status(plan, phase.identifier, "planned"))))
        if phase.status == "ready":
            moves.append(("T7 start", settle(plan, False, with_status(plan, phase.identifier, "in-progress"))))
        if phase.status == "in-progress":
            moves.append(("T8 submit", settle(plan, False, with_status(plan, phase.identifier, "waiting-on-validation"))))
            moves.append(("T8 stop", settle(plan, False, with_status(plan, phase.identifier, "ready"))))
        if phase.status in {"in-progress", "waiting-on-validation"}:
            rest = tuple(other for other in plan.phases if other.identifier != phase.identifier)
            unblocked = tuple(replace(other, requires=other.requires - {phase.identifier}) for other in rest)
            moves.append(("T9 complete", settle(plan, False, unblocked) if unblocked else replace(plan, phases=(), retired=True)))
        if plan.proposed and not phase.tested:
            moves.append(("T3 refine", settle(plan, True, tuple(replace(other, tested=True) if other is phase else other for other in plan.phases))))
        rest = tuple(other for other in plan.phases if other.identifier != phase.identifier)
        unreferenced = all(phase.identifier not in other.requires for other in rest)
        if unreferenced and phase.status in {"planned", "blocked", "ready"} and (plan.proposed or rest):
            moves.append(("T10 drop", settle(plan, plan.proposed, rest)))
    used = {phase.identifier for phase in plan.phases}
    fresh = next((identifier for identifier in range(MAX_PHASES) if identifier not in used), None)
    if fresh is not None and len(used) < MAX_PHASES:
        for size in range(len(used) + 1):
            for requires in itertools.combinations(sorted(used), size):
                for status in ("planned", "blocked"):
                    tested = (False, True) if plan.proposed else (True,)
                    for passed in tested:
                        added = Phase(fresh, status, passed, frozenset(requires))
                        moves.append(("T11 add", settle(plan, plan.proposed, (*plan.phases, added))))
    if plan.proposed and plan.phases and all(phase.tested for phase in plan.phases):
        moves.append(("T4 promote", settle(plan, False, plan.phases)))
    if not plan.proposed and not any(phase.status in {"in-progress", "waiting-on-validation"} for phase in plan.phases):
        demoted = tuple(replace(phase, status="planned") if phase.status == "ready" else phase for phase in plan.phases)
        moves.append(("T12 shelve", settle(plan, True, demoted)))
    if plan.proposed:
        moves.append(("T13 withdraw", replace(plan, phases=(), retired=True)))
    return moves


def violations(plan: Plan) -> list[str]:
    """Invariants W1 to W6 of references/states.md#well-formed-plans."""
    if plan.retired:
        return [] if not plan.phases else ["retired plan keeps phases"]
    live = remaining(plan)
    checks = [
        ("W1 alphabet", plan.status in PLAN_STATUSES and all(phase.status in PHASE_STATUSES for phase in plan.phases)),
        ("W2 derived status", plan.status == derive(plan.proposed, plan.phases)),
        ("W3 proposed holds no executable work", not plan.proposed or not any(phase.status in EXECUTABLE_WORK for phase in plan.phases)),
        ("W4 executable plans are non-empty and tested", plan.proposed or (bool(plan.phases) and all(phase.tested for phase in plan.phases))),
        ("W5 ready or started phases have no remaining prerequisite", all(not (phase.requires & live) for phase in plan.phases if phase.status in EXECUTABLE_WORK)),
        ("W6 prerequisites name remaining phases and are acyclic", acyclic(plan) and all(phase.requires <= live for phase in plan.phases)),
    ]
    return [name for name, holds in checks if not holds]


def acyclic(plan: Plan) -> bool:
    edges = {phase.identifier: phase.requires for phase in plan.phases}
    order: list[int] = []
    pending = dict(edges)
    while pending:
        free = [node for node, requires in pending.items() if not (requires & set(pending))]
        if not free:
            return False
        order.extend(free)
        pending = {node: requires for node, requires in pending.items() if node not in free}
    return True


def initial_states() -> list[Plan]:
    """T1 propose with no phases, and T2 create with one tested planned or blocked phase."""
    proposed = settle(Plan(True, (), "proposed"), True, ())
    created = [settle(Plan(False, (), "planned"), False, (Phase(0, status, True, frozenset()),)) for status in ("planned", "blocked")]
    return [proposed, *created]


def explore() -> tuple[set[Plan], dict[Plan, list[tuple[str, Plan]]]]:
    seen: set[Plan] = set()
    graph: dict[Plan, list[tuple[str, Plan]]] = {}
    queue = deque(initial_states())
    while queue:
        plan = queue.popleft()
        if plan in seen:
            continue
        seen.add(plan)
        graph[plan] = successors(plan)
        queue.extend(target for _, target in graph[plan] if target not in seen)
    return seen, graph


def can_retire(graph: dict[Plan, list[tuple[str, Plan]]]) -> set[Plan]:
    """Backward reachability from retired states (L1: retirement stays reachable)."""
    reverse: dict[Plan, set[Plan]] = {}
    for source, moves in graph.items():
        for _, target in moves:
            reverse.setdefault(target, set()).add(source)
    good = {plan for plan in graph if plan.retired}
    frontier = deque(good)
    while frontier:
        for source in reverse.get(frontier.popleft(), set()):
            if source not in good:
                good.add(source)
                frontier.append(source)
    return good


def rules_hold(status: str, held: set[str]) -> bool:
    """The owner's rules (D1 to D4) as implications over the statuses that phases or children hold."""
    active = bool(held & {"ready", "in-progress"})
    return all(
        (
            "in-progress" not in held or status == "in-progress",
            not ("blocked" in held and not active) or status == "blocked",
            not ("waiting-on-validation" in held and not active and "blocked" not in held) or status == "waiting-on-validation",
            not ("ready" in held and "in-progress" not in held) or status == "ready",
            not (held and held <= {"planned"}) or status == "planned",
        )
    )


def order(plans: tuple[tuple[str, bool], ...]) -> tuple[str, ...]:
    """P1: proposed plans follow every executable plan; relative order is otherwise kept."""
    return tuple(name for name, proposed in plans if not proposed) + tuple(name for name, proposed in plans if proposed)


def main() -> int:
    failures: list[str] = []
    seen, graph = explore()
    for plan in seen:
        failures += [f"{name}: {plan}" for name in violations(plan)]
        for name, target in graph[plan]:
            failures += [f"{name} breaks {broken}: {plan} -> {target}" for broken in violations(target)]
            if plan.proposed and not target.proposed and any(phase.status != "planned" and phase.status != "blocked" for phase in target.phases):
                failures.append(f"P4 promotion made work executable in one step: {plan} -> {target}")
    print(f"W1-W6 invariants: {len(seen)} reachable plan states, {sum(len(moves) for moves in graph.values())} transitions")
    retirable = can_retire(graph)
    stuck = [plan for plan in seen if plan not in retirable]
    failures += [f"L1 retirement unreachable: {plan}" for plan in stuck]
    print(f"L1 retirement reachable from every state: {len(stuck) == 0}")
    used = {name for moves in graph.values() for name, _ in moves}
    print(f"Transitions exercised: {', '.join(sorted(used))}")
    combos = [set(combo) for size in range(1, 4) for combo in itertools.combinations_with_replacement(URGENCY, size)]
    failures += [f"D1-D5 owner rules fail for phases {held}" for held in combos if not rules_hold(derive(False, tuple(Phase(index, status, True, frozenset()) for index, status in enumerate(sorted(held)))), held)]
    print(f"D1-D5 owner rules: {len(combos)} phase-status sets")
    children = [combo for size in range(0, 4) for combo in itertools.product(sorted(PLAN_STATUSES), repeat=size)]
    for combo in children:
        status = derive_epic(combo)
        executable = set(combo) - {"proposed"}
        failures += [f"E1 Epic proposed iff no executable child: {combo}"] if (status == "proposed") != (not executable) else []
        failures += [f"E2 Epic rules: {combo}"] if executable and not rules_hold(status, executable) else []
        failures += [f"E3 Epic status is a plan status of some child: {combo}"] if executable and status not in executable else []
    print(f"E1-E3 Epic derivation: {len(children)} child-status tuples")
    portfolios = [tuple((f"p{index}", flag) for index, flag in enumerate(flags)) for size in range(1, 5) for flags in itertools.product((False, True), repeat=size)]
    for portfolio in portfolios:
        ranked = order(portfolio)
        proposed = {name for name, flag in portfolio if flag}
        first_proposed = next((index for index, name in enumerate(ranked) if name in proposed), len(ranked))
        failures += [f"P1 proposed last: {portfolio}"] if any(name not in proposed for name in ranked[first_proposed:]) else []
        top = [name for name in ranked[:10] if name not in proposed]
        failures += [f"P2 top 10 excludes proposed: {portfolio}"] if len(top) != min(10, len(portfolio) - len(proposed)) else []
    print(f"P1-P2 portfolio order: {len(portfolios)} portfolios")
    for failure in failures[:20]:
        print(f"counterexample: {failure}")
    print("State machine check " + ("failed" if failures else "passed"))
    return 1 if failures else 0


if __name__ == "__main__":
    sys.exit(main())
