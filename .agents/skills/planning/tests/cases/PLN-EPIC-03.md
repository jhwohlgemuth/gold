# PLN-EPIC-03

## valid: Epic status follows its executable child


## valid: an Epic whose children are all proposed is proposed

### .wiki/coordination.md

~~~replace
status: ready
=>
status: proposed
~~~
### .wiki/coordination.md

~~~replace
- [Example](features/example.md) — the executable child.

=>

~~~

## invalid: Epic status ignores its child

### .wiki/coordination.md

~~~replace
status: ready
=>
status: planned
~~~
