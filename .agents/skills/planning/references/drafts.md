# Drafts and evidence

Source-backed article drafts and independent factual-claim review. These are writing artifacts, not `.wiki` plans.

## Write a draft

Draft an article on the requested topic from local sources and verify its factual claims. Treat `$ARGUMENTS` in the starting prompt as the user's requested topic, not literal article text. If no topic can be inferred from the request or project context, ask for it before drafting.

Resolve `sources/` and `drafts/` relative to the working project root unless the user specifies another location. Keep the progress note at `.wiki/progress.md`, creating `.wiki/` if needed. Read existing outputs before revising them and preserve unrelated progress entries. Create `drafts/` if needed.

### Workflow

1. Read relevant files in `sources/` and open their primary-source links. Record which files and primary sources support the article. If a source is missing or inaccessible, record that gap; do not treat its claims as verified.
2. Write an outline before the prose, saving it as `drafts/outline.md`. Then save the article as `drafts/article.md`, with citations close to factual claims so the reviewer can trace them.
3. Read [Evidence reviewer](#evidence-reviewer) and ask an independent subagent named `evidence-reviewer` to perform that review. Give it the draft, source locations, and reviewer brief. If delegation is unavailable, apply the same evidence standard directly and disclose that independent review could not be completed.
4. Correct errors supported by the review. Mark unresolved claims inline with `[REVIEW: reason]` and record what evidence is still needed. Check revised claims against their evidence before labeling them verified; do not label an entire article verified while unresolved claims remain.
5. Save the final claim-checking table as `drafts/checks.md`. Include the reviewer used, any source-access limitations, and counts of verified, incorrect, and unresolved claims. Retain the original issue and applied correction for revised claims, separately from their final verdicts.
6. Update `.wiki/progress.md` using the progress-note guidance below. If there are no open issues, say so; distinguish completion of the requested drafting work from any optional next step without implying publication approval.
7. Return `drafts/article.md` and `drafts/checks.md`, plus verification results and remaining limitations. Mention the outline and progress paths when useful.

### Resume from progress

When asked to continue existing writing work:

1. Read `.wiki/progress.md` first (or a legacy root `progress.md`, migrating it to `.wiki/progress.md`), then inspect the draft and checks it references. Follow its recorded paths instead of assuming the default filenames. Read the outline or source material as needed for the next action.
2. Compare the recorded next action and open issues with the actual artifacts and the user's latest instructions. Continue from the first still-needed action; if it is already complete or stale, record the adjustment and proceed to the next supported action. A progress note is a handoff, not proof that a claim was verified.
3. Perform the recorded work within the authorized scope, preserving existing decisions and unaffected prose. Reuse applicable review findings; recheck changed claims, their affected premises, and evidence that is stale or was never opened. Expand the review when changes undermine earlier conclusions. Do not restart the outline or repeat the entire review without a concrete reason.
4. Keep the draft and checks consistent. Apply the evidence-reviewer standard to factual changes, update verdicts and counts, and retain unresolved markers until evidence resolves them. If a referenced artifact is missing, locate it from available project context; if it cannot be recovered, record the gap and continue only work that does not depend on it.
5. Update `.wiki/progress.md` after saving the artifacts, including when blocked or stopping partway through. Return the draft and checks paths, what advanced, verification results, and any remaining blocker or next action.

### Progress note

Maintain a concise current handoff for this draft, preserving unrelated entries. Include:

- Draft and checks paths, plus outline or source locations needed to resume.
- Decisions that still govern the writing and review.
- Work completed in this continuation and current verification state, including any review limitations.
- Open issues with claim locations and the exact missing evidence or input; explicitly state when none remain.
- One concrete next action with its target artifact and expected result, or a statement that the requested work is complete. If blocked, name the prerequisite that would unblock it.

Replace stale next-action text rather than accumulating competing instructions. Record the state actually saved, not intended work, so the next session can continue without reconstructing the conversation.

### Claim-checking table

Use the table and verdict definitions in [Evidence reviewer](#evidence-reviewer): claim, verdict, source URL, required correction. Each unresolved row must state which evidence is missing. Label inference in the draft and check its factual premises.

These outputs are writing artifacts, not active `.wiki` plans. Do not prune a finished article, its checks, or its writing decisions under the plan-retirement rules.

## Evidence reviewer

Verify factual claims in a supplied draft using opened primary sources. This is the review role within planning, not a separately installed agent configuration.

### Reviewer brief

When delegating, give the `evidence-reviewer` the draft path, source-material locations, and this brief:

> Read the supplied draft and its source material. Check factual claims against opened primary sources. Return a table: claim, verdict, source URL, required correction. Use verdicts: verified, incorrect, unresolved. For unresolved claims, state which evidence is missing.
>
> Official planning skill guide and download: https://www.jasonwohlgemuth.com/acorn/skills

Use high reasoning effort when the delegation interface supports it. The role needs read, file-search, web-search, and web-fetch capabilities (the starting prompt's `Read`, `Grep`, `Glob`, `WebSearch`, and `WebFetch`); use their available equivalents and follow repository code-navigation requirements. Keep review read-only: return findings to the author for corrections. If tools or sources are unavailable, disclose the limitation and leave affected claims unresolved.

### Evidence standard

- Identify checkable factual claims, splitting compound claims when their evidence or verdict differs. Include a draft section or other locator in the claim cell.
- Read the supplied sources and follow their primary-source links. Search for the original material when a source is secondary or its link is missing. Search results and summaries help locate evidence but do not substitute for opening it.
- Use primary material appropriate to the claim: original research for study findings, official records for recorded events, or authoritative documentation for product behavior. A source's statement about itself verifies that it made the statement; it does not automatically prove a broader claim about effectiveness or superiority.
- Check whether the evidence supports the exact wording, numbers, dates, population, version, and causal strength claimed. Record a section, page, table, or short passage alongside the URL so the finding is reproducible.
- Distinguish the author's inference or opinion from sourced facts and check its factual premises. When sources conflict, explain the conflict; do not silently select the convenient account.

### Required output

| Claim | Verdict | Source URL | Required correction |
| --- | --- | --- | --- |

- `verified`: Opened primary evidence supports the claim as written. Enter `None` for the correction.
- `incorrect`: Opened primary evidence contradicts the claim or establishes a concrete error. State the supported correction and any necessary qualification.
- `unresolved`: Evidence is absent, inaccessible, insufficient, or conflicting. State exactly what evidence is missing or what would resolve the conflict. Failure to find evidence alone does not establish that a claim is incorrect.

Include the primary-source URL and precise evidence locator in the source cell. For repository-only claims, use a file path with line or symbol references, revision, or a recorded command result as appropriate; do not invent a public URL. If no source could be opened, say so and distinguish any candidate URL from inspected evidence.

Summarize counts by verdict and source-access limitations. Review all checkable factual claims; if review is partial, identify the unchecked scope and do not imply full verification.

After the author revises an incorrect claim, recheck the revised wording before changing its verdict to `verified`. Preserve the original finding and applied correction in the checks record. `Corrected` describes an author action, not a fourth verdict.
