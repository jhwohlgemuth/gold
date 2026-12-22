#!/usr/bin/env python3
"""Run the Praxis rubric (its ast-grep rules).

Commands:
  changed [--base REF]   Report findings on Rust lines changed since the merge base with REF
                         (default main), including uncommitted and untracked files. Error
                         findings fail.
  baseline [--update]    Scan crates/ and compare per-rule counts with baseline.json. A count
                         above its baseline fails; --update rewrites the baseline.
  test                   Run the rule unit tests, check the fixture's expected findings, and
                         check that every rule links to a PRX-* entry in the rule catalog.

The ast-grep command comes from $AST_GREP, defaulting to the pinned npm package.
"""

import argparse
import collections
import json
import os
import re
import shlex
import subprocess
import sys
from pathlib import Path

PINNED = "npx --yes --package=@ast-grep/cli@0.51.4 ast-grep"
SKILL = Path(__file__).resolve().parent.parent
ROOT = SKILL.parent.parent.parent
CONFIG = SKILL / "sgconfig.yml"
BASELINE = SKILL / "baseline.json"
CATALOG = SKILL / "references" / "rubric.md"
FIXTURE = ROOT / "tests" / "fixtures" / "praxis-rubric"
HUNK = re.compile(r"^@@ -\d+(?:,\d+)? \+(\d+)(?:,(\d+))? @@")


def ast_grep(*args):
    command = shlex.split(os.environ.get("AST_GREP", PINNED), posix=os.name != "nt")
    return subprocess.run([*command, *args], cwd=ROOT, capture_output=True, text=True, encoding="utf-8", shell=os.name == "nt")


def scan(paths):
    result = ast_grep("scan", "--config", str(CONFIG), "--json=compact", *[str(path) for path in paths])
    output = result.stdout.strip()
    findings = json.loads(output) if output else []
    if not output and result.returncode not in (0, 1):
        sys.exit(f"ast-grep failed:\n{result.stderr}")
    return findings


def start_line(finding):
    return finding["range"]["start"]["line"] + 1


def git(*args):
    return subprocess.run(["git", *args], cwd=ROOT, capture_output=True, text=True, encoding="utf-8", check=True).stdout


def changed_lines(base):
    merge_base = git("merge-base", base, "HEAD").strip()
    lines = collections.defaultdict(set)
    current = None
    for line in git("diff", "-U0", "--no-color", merge_base, "--", "*.rs").splitlines():
        if line.startswith("+++ "):
            current = None if line == "+++ /dev/null" else line[6:]
        match = HUNK.match(line)
        if match and current:
            start, count = int(match.group(1)), int(match.group(2) or "1")
            lines[current].update(range(start, start + count))
    for path in git("ls-files", "--others", "--exclude-standard", "--", "*.rs").splitlines():
        lines[path].update(range(1, len((ROOT / path).read_text(encoding="utf-8").splitlines()) + 1))
    fixture = FIXTURE.relative_to(ROOT).as_posix() + "/"
    return {path: numbers for path, numbers in lines.items() if numbers and (ROOT / path).exists() and not path.startswith(fixture)}


def report(findings):
    for finding in sorted(findings, key=lambda item: (item["file"], start_line(item), item["ruleId"])):
        print(f"{finding['file']}:{start_line(finding)}: {finding['severity']}[{finding['ruleId']}] {finding['message']}")


def command_changed(arguments):
    lines = changed_lines(arguments.base)
    findings = [
        finding
        for finding in (scan(sorted(lines)) if lines else [])
        if start_line(finding) in lines.get(finding["file"].replace("\\", "/"), set())
    ]
    report(findings)
    errors = [finding for finding in findings if finding["severity"] == "error"]
    print(f"{len(findings)} finding(s) on changed lines in {len(lines)} file(s); {len(errors)} error(s).")
    return 1 if errors else 0


def command_baseline(arguments):
    counts = collections.Counter(finding["ruleId"] for finding in scan([ROOT / "crates"]))
    rules = sorted(path.stem for path in (SKILL / "rubric").glob("*.yml"))
    current = {rule: counts.get(rule, 0) for rule in rules}
    if arguments.update:
        BASELINE.write_text(json.dumps({"scope": "crates/", "tool": "@ast-grep/cli 0.51.4", "counts": current}, indent=2) + "\n", encoding="utf-8")
    baseline = json.loads(BASELINE.read_text(encoding="utf-8"))["counts"]
    rising = {rule: (baseline.get(rule, 0), count) for rule, count in current.items() if count > baseline.get(rule, 0)}
    for rule, count in current.items():
        print(f"{rule:24} {count:6} (baseline {baseline.get(rule, 0)})")
    for rule, (before, after) in rising.items():
        print(f"error: {rule} rose from {before} to {after}")
    return 1 if rising else 0


def catalog_links():
    links = {}
    for line in CATALOG.read_text(encoding="utf-8").splitlines():
        cells = [cell.strip() for cell in line.strip("|").split("|")]
        for rule in re.findall(r"`ast-grep:([a-z-]+)`", line):
            links[rule] = (cells[0], cells[3])
    return links


def command_test(_arguments):
    failures = []
    unit = ast_grep("test", "--config", str(CONFIG), "--skip-snapshot-tests")
    print(unit.stdout.strip().splitlines()[-1] if unit.stdout.strip() else unit.stderr)
    failures += ["ast-grep rule unit tests failed"] if unit.returncode else []
    expected = json.loads((FIXTURE / "expected.json").read_text(encoding="utf-8"))
    found = collections.defaultdict(list)
    for finding in scan([FIXTURE / "fixture.rs"]):
        found[finding["ruleId"]].append(start_line(finding))
    rules = sorted(path.stem for path in (SKILL / "rubric").glob("*.yml"))
    failures += [f"fixture {rule}: expected {expected.get(rule, [])}, found {sorted(found.get(rule, []))}" for rule in rules if sorted(found.get(rule, [])) != expected.get(rule, [])]
    links = catalog_links()
    for rule in rules:
        text = (SKILL / "rubric" / f"{rule}.yml").read_text(encoding="utf-8")
        note = re.search(r"\b(PRX-[A-Z]+-\d{2})\b", text)
        severity = re.search(r"^severity:\s*(\w+)", text, re.MULTILINE)
        catalog = links.get(rule)
        failures += [f"{rule}: no catalog row names ast-grep:{rule}"] if not catalog else []
        failures += [f"{rule}: note names no PRX-* rule ID"] if not note else []
        failures += [f"{rule}: note names {note.group(1)}, catalog row is {catalog[0]}"] if note and catalog and note.group(1) != catalog[0] else []
        failures += [f"{rule}: severity {severity.group(1)} differs from catalog {catalog[1]}"] if severity and catalog and severity.group(1) != catalog[1] else []
        failures += [f"{rule}: missing tests/cases/{rule}-test.yml"] if not (SKILL / "tests" / "cases" / f"{rule}-test.yml").exists() else []
    failures += [f"catalog names ast-grep:{rule} but rubric/{rule}.yml is missing" for rule in links if rule not in rules]
    for failure in failures:
        print(f"error: {failure}")
    print(f"{len(rules)} rule(s): fixture and catalog linkage {'failed' if failures else 'passed'}.")
    return 1 if failures else 0


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    commands = parser.add_subparsers(dest="command", required=True)
    changed = commands.add_parser("changed")
    changed.add_argument("--base", default="main")
    changed.set_defaults(run=command_changed)
    baseline = commands.add_parser("baseline")
    baseline.add_argument("--update", action="store_true")
    baseline.set_defaults(run=command_baseline)
    commands.add_parser("test").set_defaults(run=command_test)
    arguments = parser.parse_args()
    return arguments.run(arguments)


if __name__ == "__main__":
    sys.exit(main())
