# PLN-PORT-03

## valid: top 10 lists only executable plans


## invalid: top 10 lists a proposed plan

### .wiki/index.md

~~~replace
| **1** | [Example](features/example.md) | EX-01 (ready) | none |
=>
| **1** | [Example](features/example.md) | EX-01 (ready) | none |
| **2** | [Idea](features/idea.md) | none | none |
~~~

## invalid: top 10 lists an Epic

### .wiki/index.md

~~~replace
| **1** | [Example](features/example.md) | EX-01 (ready) | none |
=>
| **1** | [Example](features/example.md) | EX-01 (ready) | none |
| **2** | [Coordination](coordination.md) | none | none |
~~~
