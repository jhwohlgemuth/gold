# PLN-WIKI-04

## valid: single-file plans


## invalid: second entrypoint in a folder plan

### .wiki/folder/index.md

~~~markdown
---
type: Plan
title: Example
description: Example plan.
difficulty: low
impact: medium
package: [workspace]
tags: [example]
status: ready
created: "2026-12-20"
updated: "2026-12-20"
execution: phased
phase_budget_hours: 5
---

# Goal

Example.

# Execution phases

## FO-01 — Example outcome

- Status: ready
- Budget: 5 active hours maximum
- Prerequisites: none
- Exact write set: `example.txt`
- Primary integration lock: none
- Outcome: Produce the example.
- Focused validation: `true`
- Handoff: Record the result.

## FO-02 — Follow-on outcome

- Status: planned
- Budget: 3 active hours maximum
- Prerequisites: FO-01
- Exact write set: `follow-on.txt`
- Primary integration lock: none
- Outcome: Produce the follow-on.
- Focused validation: `true`
- Handoff: Record the follow-on.
~~~
### .wiki/folder/other.md

~~~markdown
---
type: Plan
title: Idea
description: A proposed plan that is not yet executable.
difficulty: not-assessed
impact: not-assessed
package: [workspace]
tags: [example]
status: proposed
created: "2026-12-20"
updated: "2026-12-20"
execution: phased
phase_budget_hours: 5
---

# Goal

An idea to consider. [Example](example.md) may cite it as a consideration.
~~~
