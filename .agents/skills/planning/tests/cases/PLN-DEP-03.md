# PLN-DEP-03

## valid: a planned phase may wait on a remaining phase


## invalid: a ready phase waits on a remaining phase

### .wiki/features/example.md

~~~replace
- Status: planned
- Budget: 3
=>
- Status: ready
- Budget: 3
~~~
