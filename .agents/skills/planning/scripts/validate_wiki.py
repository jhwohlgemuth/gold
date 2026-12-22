#!/usr/bin/env python3
"""Validate a planning wiki against the PLN rubric (references/rubric.md).

Single-document rules are ast-grep Markdown rules in `rubric/`, run here through the pinned ast-grep CLI ($AST_GREP,
defaulting to the npm package Praxis pins). Rules that compare documents (prerequisites, Epic children, portfolio tables,
links, indexes) are Python checks below. Every finding carries a stable `PLN-*` rule ID and a severity; `error`
findings fail the run and `warning` findings are reported only. references/states.md defines the state machine the
rules enforce, with proofs.
"""

from __future__ import annotations

import argparse
import json
import os
import re
import shlex
import subprocess
from dataclasses import dataclass
from pathlib import Path


ALLOWED_OS_LABELS = {
    "os:android",
    "os:debian",
    "os:fedora",
    "os:freebsd",
    "os:ios",
    "os:ipados",
    "os:linux",
    "os:macos",
    "os:red-hat",
    "os:ubuntu",
    "os:windows",
}
EXECUTABLE_WORK = {"in-progress", "ready", "waiting-on-validation"}
FIELD_PATTERN = re.compile(r"^- ([A-Za-z ]+):\s*(.*)$", re.MULTILINE)
LINK_PATTERN = re.compile(r"\[[^\]]*\]\(([^)]+)\)")
PHASE_HEADING_PATTERN = re.compile(r"^## ([A-Z][A-Z0-9]*-\d{2}[A-Z]?) [—-] (.+)$", re.MULTILINE)
PHASE_ID_PATTERN = re.compile(r"\b[A-Z][A-Z0-9]*-\d{2}[A-Z]?\b")
PROPOSED = "proposed"
# Phase statuses in urgency order, most urgent first. A plan's status is the first of these that any phase holds.
URGENCY = ("in-progress", "ready", "blocked", "waiting-on-validation", "planned")
ALLOWED_PLAN_STATUSES = set(URGENCY) | {PROPOSED}
# The rubric: rule ID -> (severity, enforcer, summary). `ast-grep:<id>` names a rule in rubric/<id>.yml; `python` is a
# check in this file. references/rubric.md mirrors this table and test_rubric.py checks both.
RULES = {
    "PLN-DEP-01": ("error", "python", "A prerequisite phase ID names an existing phase"),
    "PLN-DEP-02": ("error", "python", "A prerequisite never names a phase of a proposed plan"),
    "PLN-DEP-03": ("warning", "python", "A ready, in-progress or waiting phase names no remaining phase as a prerequisite"),
    "PLN-DEP-04": ("warning", "python", "Phase prerequisites are acyclic"),
    "PLN-EPIC-01": ("error", "ast-grep:epic-shape", "An Epic uses coordination execution and has no phases or phase budget"),
    "PLN-EPIC-02": ("error", "ast-grep:epic-code", "An Epic has a `code` of `E-` and two to six uppercase letters; executable plans have none"),
    "PLN-EPIC-03": ("error", "python", "An Epic's status is derived from its executable child plans"),
    "PLN-EPIC-04": ("error", "python", "Epic codes are unique across the wiki"),
    "PLN-META-01": ("error", "ast-grep:required-frontmatter", "Required front matter is present"),
    "PLN-META-02": ("error", "ast-grep:frontmatter-values", "Difficulty, impact and execution use allowed values"),
    "PLN-META-03": ("error", "ast-grep:package-list", "`package` is a non-empty list"),
    "PLN-META-04": ("error", "python", "Operating-system tags use canonical `os:` labels"),
    "PLN-META-05": ("error", "ast-grep:phase-budget-hours", "Phased plans set `phase_budget_hours: 5`"),
    "PLN-PHASE-01": ("error", "ast-grep:phase-required", "A phased plan that is not proposed has at least one phase"),
    "PLN-PHASE-02": ("error", "ast-grep:phase-fields", "A phase of a plan that is not proposed has every required field"),
    "PLN-PHASE-03": ("error", "ast-grep:phase-budget", "A phase budget is positive and at most five active hours"),
    "PLN-PHASE-04": ("error", "ast-grep:write-set", "An exact write set is resolved and has no glob"),
    "PLN-PHASE-05": ("error", "python", "Phase IDs are unique across the wiki"),
    "PLN-PORT-01": ("error", "python", "The portfolio count matches executable plans that are not proposed"),
    "PLN-PORT-02": ("error", "python", "Proposed plans follow every other plan in the Order table"),
    "PLN-PORT-03": ("error", "python", "The top 10 table lists no proposed plan or Epic"),
    "PLN-PRUNE-01": ("error", "ast-grep:checked-task", "No checked checklist items remain"),
    "PLN-PRUNE-02": ("error", "ast-grep:completed-section", "No Completed or Done sections remain"),
    "PLN-STAT-01": ("error", "ast-grep:plan-status", "A plan status is one of the plan statuses"),
    "PLN-STAT-02": ("error", "ast-grep:phase-status", "A phase status is one of the phase statuses; `proposed` is a plan status only"),
    "PLN-STAT-03": ("error", "ast-grep:derived-status", "A plan's status equals the status derived from its phases"),
    "PLN-STAT-04": ("error", "ast-grep:proposed-no-work", "A proposed plan has no ready, in-progress or waiting phase"),
    "PLN-WIKI-01": ("error", "python", "Internal links resolve"),
    "PLN-WIKI-02": ("error", "python", "A plan is listed in its nearest index and in every portfolio guide"),
    "PLN-WIKI-03": ("error", "python", "Non-Markdown artifacts live in an adjacent `_assets` directory"),
    "PLN-WIKI-04": ("error", "python", "A folder-format plan has one entrypoint"),
}
SKILL = Path(__file__).resolve().parent.parent
PINNED_AST_GREP = "npx --yes --package=@ast-grep/cli@0.51.4 ast-grep"


@dataclass(frozen=True)
class Finding:
    message: str
    path: str
    rule: str

    @property
    def severity(self) -> str:
        return RULES[self.rule][0]

    def __str__(self) -> str:
        return f"{self.path}: {self.severity}[{self.rule}] {self.message}"


@dataclass(frozen=True)
class Phase:
    fields: dict[str, str]
    identifier: str
    title: str


@dataclass(frozen=True)
class Plan:
    fields: dict[str, object]
    path: Path
    phases: tuple[Phase, ...]
    text: str

    @property
    def coordination(self) -> bool:
        return self.fields.get("execution") == "coordination"

    @property
    def status(self) -> str:
        """Derived status: `proposed` as declared, otherwise the most urgent phase status (D0)."""
        return PROPOSED if self.proposed else derive([phase.fields.get("Status", "") for phase in self.phases])

    @property
    def executable(self) -> bool:
        return self.fields.get("execution") == "phased" and not self.proposed

    @property
    def proposed(self) -> bool:
        return self.fields.get("status") == PROPOSED and not self.coordination


def derive(statuses: list[str]) -> str:
    """Most urgent status held, or `planned` when none is held (references/states.md, D0)."""
    return next((status for status in URGENCY if status in statuses), "planned")


def derive_epic(children: list[str]) -> str:
    """Most urgent status among executable children, or `proposed` when there are none (E0)."""
    executable = [status for status in children if status != PROPOSED]
    return derive(executable) if executable else PROPOSED


def _clean_scalar(value: str) -> str:
    cleaned = value.strip()
    if len(cleaned) >= 2 and cleaned[0] == cleaned[-1] and cleaned[0] in {'"', "'"}:
        return cleaned[1:-1]
    return cleaned


def _frontmatter(text: str) -> dict[str, object]:
    if not text.startswith("---\n"):
        return {}
    boundary = text.find("\n---\n", 4)
    if boundary < 0:
        return {}
    fields: dict[str, object] = {}
    current: str | None = None
    for line in text[4:boundary].splitlines():
        field = re.match(r"^([A-Za-z_][A-Za-z0-9_-]*):(?:\s*(.*))?$", line)
        if field:
            current = field.group(1)
            raw = (field.group(2) or "").strip()
            if raw.startswith("[") and raw.endswith("]"):
                fields[current] = [_clean_scalar(item) for item in raw[1:-1].split(",") if item.strip()]
            else:
                fields[current] = _clean_scalar(raw) if raw else []
            continue
        item = re.match(r"^\s+-\s+(.+)$", line)
        if item and current:
            existing = fields.get(current)
            values = existing if isinstance(existing, list) else []
            fields[current] = [*values, _clean_scalar(item.group(1))]
    return fields


def _link_targets(plan: Plan) -> list[tuple[str, Path]]:
    targets = []
    for raw_target in LINK_PATTERN.findall(plan.text):
        target = raw_target.strip().strip("<>").split("#", 1)[0].split("?", 1)[0]
        if not target or target.startswith(("#", "http://", "https://", "mailto:")):
            continue
        targets.append((raw_target, (plan.path.parent / target).resolve()))
    return targets


def _parse_phases(text: str) -> tuple[Phase, ...]:
    section = text.partition("# Execution phases")[2]
    matches = list(PHASE_HEADING_PATTERN.finditer(section))
    return tuple(
        Phase(
            fields={key: value.strip() for key, value in FIELD_PATTERN.findall(section[match.end() : matches[index + 1].start() if index + 1 < len(matches) else None])},
            identifier=match.group(1),
            title=match.group(2).strip(),
        )
        for index, match in enumerate(matches)
    )


def _plan_files(wiki: Path) -> tuple[Path, ...]:
    return tuple(
        sorted(
            path
            for path in wiki.rglob("*.md")
            if _frontmatter(path.read_text(encoding="utf-8")).get("type") in {"Plan", "Epic"}
        )
    )


def _read_plan(path: Path) -> Plan:
    text = path.read_text(encoding="utf-8")
    return Plan(fields=_frontmatter(text), path=path, phases=_parse_phases(text), text=text)


def _table_links(markdown: str, header: tuple[str, str]) -> list[str]:
    """Link targets in the second column of every table whose first two headers match, in row order."""
    links: list[str] = []
    in_table = False
    for line in markdown.splitlines():
        cells = [cell.strip() for cell in line.strip().strip("|").split("|")]
        if line.strip().startswith("|") and len(cells) > 1 and (cells[0].lower(), cells[1].lower()) == header:
            in_table = True
            continue
        if not line.strip().startswith("|"):
            in_table = False
            continue
        target = LINK_PATTERN.search(cells[1]) if in_table and len(cells) > 1 else None
        if target:
            links.append(target.group(1).split("#", 1)[0])
    return links


def _membership(plan: Plan, label: str, wiki: Path) -> list[Finding]:
    relative = plan.path.relative_to(wiki).as_posix()
    folder_plan = plan.path.name == "index.md"
    nearest_dir = plan.path.parent.parent if folder_plan else plan.path.parent
    nearest_link = plan.path.relative_to(nearest_dir).as_posix()
    candidates = (
        (nearest_dir / "index.md", nearest_link, "nearest index"),
        (wiki / "index.md", relative, "portfolio index"),
        (wiki / "parallel-execution.md", relative, "parallel guide"),
        (wiki / "plan-network.md", relative, "dependency network"),
    )
    return [
        Finding(f"missing from {name}", label, "PLN-WIKI-02")
        for path, needle, name in candidates
        if path.exists() and needle not in path.read_text(encoding="utf-8")
    ]


def _plan_findings(plan: Plan, root: Path, wiki: Path) -> list[Finding]:
    """Python checks of one plan; its single-document rules run in ast-grep (see `_ast_grep_findings`)."""
    label = str(plan.path.relative_to(root))
    parent_entrypoint = plan.path.parent / "index.md"
    findings = []
    if plan.path.name != "index.md" and parent_entrypoint.exists() and _frontmatter(parent_entrypoint.read_text(encoding="utf-8")).get("type") in {"Plan", "Epic"}:
        findings.append(Finding("adjacent Markdown in a folder-format plan or epic cannot be a second entrypoint", label, "PLN-WIKI-04"))
    tags = plan.fields.get("tags", [])
    findings += [
        Finding(f"unsupported operating-system label `{tag}`", label, "PLN-META-04")
        for tag in (tags if isinstance(tags, list) else [])
        if isinstance(tag, str) and tag.startswith("os:") and tag not in ALLOWED_OS_LABELS
    ]
    findings += [Finding(f"broken link `{raw}`", label, "PLN-WIKI-01") for raw, destination in _link_targets(plan) if not destination.exists()]
    findings += _membership(plan, label, wiki)
    return findings


def _ast_grep_findings(plans: tuple[Plan, ...], root: Path) -> list[Finding]:
    """Run the ast-grep rules in rubric/ over the plan entrypoints and label each finding with its PLN-* ID."""
    if not plans:
        return []
    ids = {rule: re.search(r"\bPLN-[A-Z]+-\d{2}\b", (SKILL / "rubric" / f"{rule}.yml").read_text(encoding="utf-8")).group(0) for rule in (path.stem for path in (SKILL / "rubric").glob("*.yml"))}
    command = shlex.split(os.environ.get("AST_GREP", PINNED_AST_GREP), posix=os.name != "nt")
    arguments = [*command, "scan", "--config", str(SKILL / "sgconfig.yml"), "--json=compact", *(str(plan.path) for plan in plans)]
    try:
        result = subprocess.run(arguments, capture_output=True, text=True, encoding="utf-8", shell=os.name == "nt")
    except FileNotFoundError as error:
        raise RuntimeError(f"ast-grep is unavailable ({error}); install Node.js for npx or set AST_GREP") from error
    output = result.stdout.strip()
    if not output.startswith("["):
        raise RuntimeError(f"ast-grep failed:\n{result.stderr.strip()}")
    return [
        Finding(f"line {match['range']['start']['line'] + 1}: {match['message']}", str(Path(match["file"]).resolve().relative_to(root)), ids[match["ruleId"]])
        for match in json.loads(output)
    ]


def _dependency_findings(plans: tuple[Plan, ...], root: Path) -> list[Finding]:
    owners = {phase.identifier: plan for plan in plans for phase in plan.phases}
    requires = {
        phase.identifier: [identifier for identifier in PHASE_ID_PATTERN.findall(phase.fields.get("Prerequisites", "")) if identifier != phase.identifier]
        for plan in plans
        for phase in plan.phases
    }
    findings = []
    for plan in plans:
        label = str(plan.path.relative_to(root))
        for phase in plan.phases:
            where = f"{label}:{phase.identifier}"
            named = requires[phase.identifier]
            findings += [Finding(f"unknown prerequisite `{identifier}`", where, "PLN-DEP-01") for identifier in named if identifier not in owners]
            findings += [
                Finding(f"prerequisite `{identifier}` belongs to a proposed plan; cite it as a consideration instead", where, "PLN-DEP-02")
                for identifier in named
                if identifier in owners and owners[identifier].proposed and owners[identifier] is not plan
            ]
            if phase.fields.get("Status") in EXECUTABLE_WORK:
                findings += [Finding(f"`{phase.fields.get('Status')}` but prerequisite `{identifier}` is still a remaining phase", where, "PLN-DEP-03") for identifier in named if identifier in owners]
    findings += [Finding(f"prerequisite cycle through `{identifier}`", str(owners[identifier].path.relative_to(root)), "PLN-DEP-04") for identifier in _cycle_members(requires, owners)]
    return findings


def _cycle_members(requires: dict[str, list[str]], owners: dict[str, Plan]) -> list[str]:
    """Phases left after repeatedly removing phases with no remaining prerequisite lie on, or behind, a cycle."""
    pending = {node: {edge for edge in edges if edge in owners} for node, edges in requires.items()}
    while True:
        free = {node for node, edges in pending.items() if not edges & pending.keys()}
        if not free:
            break
        pending = {node: edges for node, edges in pending.items() if node not in free}
    on_cycle = [node for node, edges in pending.items() if any(node in _reach(edge, pending) for edge in edges & pending.keys())]
    return sorted(on_cycle)


def _reach(start: str, graph: dict[str, set[str]]) -> set[str]:
    seen: set[str] = set()
    frontier = [start]
    while frontier:
        node = frontier.pop()
        if node not in seen:
            seen.add(node)
            frontier.extend(graph.get(node, set()) & graph.keys())
    return seen


def _epic_findings(plans: tuple[Plan, ...], root: Path) -> list[Finding]:
    by_path = {plan.path.resolve(): plan for plan in plans}
    findings = []
    for epic in (plan for plan in plans if plan.coordination):
        children = {destination: by_path[destination] for _, destination in _link_targets(epic) if destination in by_path and by_path[destination].fields.get("execution") == "phased"}
        derived = derive_epic([child.status for child in children.values()])
        status = str(epic.fields.get("status", ""))
        if status in ALLOWED_PLAN_STATUSES and status != derived:
            findings.append(Finding(f"Epic status is `{status}` but its {len(children)} child plan(s) derive `{derived}`", str(epic.path.relative_to(root)), "PLN-EPIC-03"))
    return findings


def _portfolio_findings(plans: tuple[Plan, ...], wiki: Path) -> list[Finding]:
    index_path = wiki / "index.md"
    if not index_path.exists():
        return []
    index = index_path.read_text(encoding="utf-8")
    label = ".wiki/index.md"
    executable = sum(plan.executable for plan in plans)
    count = re.search(r"contains (\d+) executable plans?", index)
    findings = [Finding(f"portfolio count does not match {executable} executable plans", label, "PLN-PORT-01")] if count and int(count.group(1)) != executable else []
    by_path = {plan.path.resolve(): plan for plan in plans}
    ordered = [by_path.get((wiki / link).resolve()) for link in _table_links(index, ("order", "plan"))]
    ordered = [plan for plan in ordered if plan is not None]
    first_proposed = next((position for position, plan in enumerate(ordered) if plan.proposed), len(ordered))
    findings += [
        Finding(f"`{plan.path.relative_to(wiki).as_posix()}` is listed after a proposed plan", label, "PLN-PORT-02")
        for plan in ordered[first_proposed:]
        if not plan.proposed
    ]
    top = [by_path.get((wiki / link).resolve()) for link in _table_links(index, ("rank", "plan"))]
    findings += [
        Finding(f"top 10 lists `{plan.path.relative_to(wiki).as_posix()}`, which is {'proposed' if plan.proposed else 'an Epic'}", label, "PLN-PORT-03")
        for plan in top
        if plan is not None and not plan.executable
    ]
    return findings


def _asset_findings(wiki: Path, root: Path) -> list[Finding]:
    findings = []
    for path in wiki.rglob("*"):
        if not path.is_file() or path.suffix.lower() == ".md":
            continue
        parts = path.relative_to(wiki).parts
        asset_dir = parts.index("_assets") if "_assets" in parts[:-1] else -1
        valid = asset_dir == 0
        if asset_dir > 0:
            entrypoint = wiki.joinpath(*parts[:asset_dir]) / "index.md"
            valid = entrypoint.exists() and _frontmatter(entrypoint.read_text(encoding="utf-8")).get("type") in {"Plan", "Epic"}
        if not valid:
            findings.append(Finding("non-Markdown artifact must be in an adjacent _assets directory", str(path.relative_to(root)), "PLN-WIKI-03"))
    return findings


def findings(root: Path) -> list[Finding]:
    """Every rubric finding for the wiki under `root`, sorted by path, rule and message."""
    resolved_root = root.resolve()
    wiki = resolved_root / ".wiki"
    if not wiki.is_dir():
        return [Finding(".wiki directory not found", str(resolved_root), "PLN-WIKI-01")]
    plans = tuple(_read_plan(path) for path in _plan_files(wiki))
    found = [finding for plan in plans for finding in _plan_findings(plan, resolved_root, wiki)]
    phase_ids = [phase.identifier for plan in plans for phase in plan.phases]
    found += [Finding(f"duplicate phase ID `{identifier}`", ".wiki", "PLN-PHASE-05") for identifier in sorted({identifier for identifier in phase_ids if phase_ids.count(identifier) > 1})]
    codes = [str(plan.fields["code"]) for plan in plans if plan.coordination and plan.fields.get("code")]
    found += [Finding(f"duplicate Epic code `{code}`", ".wiki", "PLN-EPIC-04") for code in sorted({code for code in codes if codes.count(code) > 1})]
    found += _ast_grep_findings(plans, resolved_root)
    found += _dependency_findings(plans, resolved_root)
    found += _epic_findings(plans, resolved_root)
    found += _portfolio_findings(plans, wiki)
    found += _asset_findings(wiki, resolved_root)
    return sorted(set(found), key=lambda finding: (finding.path, finding.rule, finding.message))


def validate_repository(root: Path) -> list[str]:
    """Error findings only, as display strings; an empty list means the wiki passes."""
    return [str(finding) for finding in findings(root) if finding.severity == "error"]


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("root", nargs="?", default=".", type=Path)
    arguments = parser.parse_args()
    try:
        found = findings(arguments.root)
    except RuntimeError as error:
        print(f"error: {error}")
        return 2
    for finding in found:
        print(finding)
    errors = sum(finding.severity == "error" for finding in found)
    if errors:
        print(f"Planning wiki validation failed: {errors} error(s), {len(found) - errors} warning(s)")
        return 1
    print(f"Planning wiki validation passed ({len(found)} warning(s))")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
