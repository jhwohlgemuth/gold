# PLN-DEP-04

## valid: prerequisites form a chain


## invalid: two phases require each other

### .wiki/features/example.md

~~~replace
- Prerequisites: none
=>
- Prerequisites: EX-02
~~~
### .wiki/features/example.md

~~~replace
- Status: ready
=>
- Status: planned
~~~
### .wiki/features/example.md

~~~replace
status: ready
=>
status: planned
~~~
### .wiki/coordination.md

~~~replace
status: ready
=>
status: planned
~~~
### .wiki/index.md

~~~replace
EX-01 (ready)
=>
EX-01 (planned)
~~~
