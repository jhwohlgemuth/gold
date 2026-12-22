# PLN-DEP-02

## valid: a consideration link to a proposed plan is not a prerequisite


## valid: phases inside a proposed plan may require each other

### .wiki/features/idea.md

~~~append

# Execution phases

## ID-01 — Possible outcome

- Status: planned
- Outcome: Sketch only; fields are optional until promotion.

~~~
### .wiki/features/idea.md

~~~append

## ID-02 — Next

- Status: planned
- Prerequisites: ID-01

~~~

## invalid: a phase requires a phase of a proposed plan

### .wiki/features/idea.md

~~~append

# Execution phases

## ID-01 — Possible outcome

- Status: planned
- Outcome: Sketch only; fields are optional until promotion.

~~~
### .wiki/features/example.md

~~~replace
- Prerequisites: EX-01
=>
- Prerequisites: EX-01, ID-01
~~~
