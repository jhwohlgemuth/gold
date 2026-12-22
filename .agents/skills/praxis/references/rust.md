# Rust for sustainable scientific software

The rules for sustainable scientific software written in Rust. Each numbered rule has an ID in the [rule catalog](rubric.md), which also says whether a tool enforces it. When this file and the repository's root `AGENTS.md` disagree, AGENTS.md wins.

## Control flow and shape

These rules are stricter than general Rust practice and override any idiom below.

- **PRX-ERR-01 — no `?`.** Handle each `Result` or `Option` explicitly: `match`, or a combinator such as `map_err`, `and_then`, `map_or_else` or `unwrap_or_else`. Existing `?` is legacy; don't add more, and don't copy it from examples.
- **PRX-ERR-02 — no bare `.unwrap()` outside tests.** Use the strategies in [Fixing `clippy::unwrap_used`](#fixing-clippyunwrap_used).
- **PRX-FLOW-01 — no early returns.** A `return` may only be the last expression of a function or closure body. Shape the body with `if`/`else`, `match` or combinators so the result is its tail expression. `let … else { return … }` is an early return.
- **PRX-FLOW-02 — one-line conditions.** An `if` or `while` condition, a `match` scrutinee, a match arm's guard, and a match arm's pattern, guard, `=>` and non-block body each fit on one line within rustfmt's `max_width = 150`. Name an intermediate value or move work into a method when they don't. Two exceptions: an arm whose body is a block, `match`, `if`, loop or `async` block may open its body on the arm's line and continue below, and a pattern made only of `|` alternatives may wrap one alternative per line, as rustfmt formats it.
- **PRX-FLOW-03 — `Err` arms last.** In a `match`, put `Err(…)` arms after every other arm except a final `_`. Keep several `Err` arms in their existing relative order, and don't move an arm past a wildcard or guard when that would change which arm matches.
- **PRX-SHAPE-01 — prefer a method.** When a free function's first parameter is a type this crate declares (`T`, `&T` or `&mut T`), make it a method on that type, or a trait impl when a trait already describes the operation. Exceptions: functions a trait or framework requires to be free (`#[component]`, `#[wasm_bindgen]`, `#[tauri::command]`, `main`), tests, and functions over several types where none is the clear receiver.
- **PRX-SHAPE-02 — no thin wrappers.** Don't write a function whose body only forwards its arguments to another call (optionally followed by `.into()`). Call the target directly. Exceptions: trait impls, attribute-marked boundary functions, public items documented as a stable re-export or API boundary, and `const fn` constructors.
- **PRX-SAFE-01 — no `unsafe`.** The workspace sets `unsafe_code = "forbid"`. There is no exception; use a safe crate instead.

### Rust habits that fail here

Most violations come from habit. Write the right-hand column instead.

| Habit | Write instead |
| --- | --- |
| `let v = read(path)?;` | `read(path).and_then(\|v\| …)`, or `match` with the `Err` arm last |
| `let Some(v) = x else { return … };` | `x.map_or_else(\|\| …, \|v\| …)` or `match x { Some(v) => …, None => … }` |
| A guard clause: `if bad { return Err(…); }` then the main path | `if bad { Err(…) } else { … }` as the tail expression |
| `return` inside a loop to stop early | `iter().find(…)`, `any`, `position` or `try_fold` |
| `.unwrap()` because "it can't fail" | `expect` with the reason in tests only; in production, a combinator or `match` ([Fixing `clippy::unwrap_used`](#fixing-clippyunwrap_used)) |
| `println!` or `eprintln!` for status | `Label::*()` from `acorn_host::terminal` with `tracing` |
| `if a && (b \|\| c.len() > limit && …)` over several lines | Name the parts: `let fits = …; if fits { … }` |
| `serde_json::from_str` on user input | `eserde::json::from_str` |
| `fn helper(x: &MyType)` | A method on `MyType` (PRX-SHAPE-01) |
| A `mut` accumulator in a `for` loop | `map`, `filter`, `fold` or `collect` |

## Rust-specific principles

These principles complement the repository's language-neutral working style.

- **PRX-RUST-01 — import at the top.** Import modules at the top of the file, not inside functions. Write `use acorn::io::database;` and then `database::clear_cache()`, not `acorn::io::database::clear_cache()` inside the function body.
- **PRX-RUST-02 — avoid `mut`.** Use `mut` only when necessary. Build with `let mut` if you must, then rebind with `let data = data;` so later code can't change it by accident.
- **PRX-RUST-03 — iterators over loops.** Use iterators and combinators (`map`, `filter`, `fold`, `any`, `sum`) instead of loops with mutable state, while the pipeline is short and reads top-down. Bind a long chain to a named variable.
- **PRX-RUST-04 — types carry state.** Use `Option`, `Result` and enums to represent absence, failure and modes, not mutable flags or sentinel values.
- **PRX-RUST-05 — `core` before `std`.** Prefer `core` (then `alloc`) over `std` when the item exists there. This keeps code portable under `make check-wasm`.
- **PRX-RUST-06 — named exit codes.** Use the `exitcode` crate's constants instead of literal `0`, `1` and so on.
- **PRX-RUST-07 — functional style.** Favor pure functions that take inputs and return outputs, immutable data and composition over shared mutable state.

## Mindset

- **Write Rust-shaped code.** Don't port C++, Java, C# or Python constructs one-to-one. Model errors with `Result`, resources with ownership and `Drop`, polymorphism with traits and enums, and nullability with `Option`. `Deref` to a "base" struct, `Manager`/`Factory` types and `throw_if_null` helpers are smells.
- **Make invalid states unrepresentable.** Push invariants into types: enums instead of bool flags and "must be X if Y" comments, newtypes for units and IDs, fallible constructors that validate once.
- **Application code is not library code.** Crates other crates depend on (`acorn-core`, `acorn-schema`, `acorn-lib` and the like) follow the API rules below strictly. Application code (`acorn-cli` commands, app shells) favors concrete types, `color-eyre` errors, `Vec` return values and no speculative generality.
- **Let the tools do the work.** rustfmt owns formatting, clippy owns idiom checks, the compiler owns memory safety, and the ast-grep rules own the shape rules they cover. Spend your attention on design.

## Before you hand back code

### The loop

1. Find the code to imitate in [What to copy](tasks.md#what-to-copy) and the focused test that covers the change.
2. Edit, then run the fast check: `cargo nextest run --package <crate> <filter>`, or `cargo check -p <crate>` before tests exist. Run it after each edit, not once at the end.
3. Read the output and fix one failure at a time. Copy names and suggestions from it.
4. When it passes, **break the code on purpose** for each new or changed test: invert a condition, drop a field, return a wrong value. The test must fail. A test that still passes checks nothing; strengthen it, then undo the break.
5. Run the gates below. You are done when every one passes on the changed lines. A passing focused test alone is no verdict.

Expect several rounds. If a gate can't be made to pass without weakening it, stop and report which one and why (see the operating contract in `SKILL.md`).

### Gates

Run the repository's own gates and fix what they report:

```bash
cargo fmt -p <crate> --check                        # or make lint when nothing else is editing
cargo clippy -p <crate> --no-deps --all-targets     # workspace: cargo clippy --workspace --no-deps --all-targets
cargo nextest run --package <crate> <filter>        # make test for the whole suite
make check-wasm                                     # when portable crates changed
make rubric-check                                    # Praxis ast-grep rules on changed Rust files
```

- Fix a lint rather than silencing it. When a lint is genuinely wrong for one item, use `#[expect(clippy::name, reason = "...")]` on the narrowest item; `expect` warns once the lint stops firing. Use `#[allow]` only in generated code or macro output.
- Never put `#![deny(warnings)]` in source. Warnings-as-errors belongs in CI.
- Lints are configured once in the workspace `Cargo.toml` and `clippy.toml`. Don't add crate-level lint attributes or import another project's lint set.

## Ownership and borrowing

**Prefer unique ownership.** Use `Rc`/`Arc` only when shared ownership is part of the design, and `RefCell`/`Mutex` only when interior mutability is. They move checking from compile time to run time, so use them on purpose.

**Don't clone to make the borrow checker stop complaining.** A clone that exists only to end a borrow produces a silent copy whose later changes are lost. Try these first, roughly in order:

1. Extend a temporary with a named `let`, or shorten a borrow with a block.
2. Split a long expression into typed intermediates so the failing step is visible.
3. Move a field out of `&mut self` with `core::mem::take` (needs `Default`), `core::mem::replace` or `Option::take` instead of cloning it.
4. Split a large struct so disjoint fields can be borrowed separately. The compiler tracks disjoint field borrows inside one function, not across method calls.
5. Clone small, immutable data deliberately, with a comment if it's not obvious why.
6. As a last resort, use indices into an owning `Vec`, or `Rc<RefCell<_>>` with `Weak` back-pointers. Avoid self-referential structs.

```rust
// Move out of a &mut enum without cloning.
fn a_to_b(e: &mut MyEnum) {
    if let MyEnum::A { name, x: 0 } = e {
        *e = MyEnum::B { name: core::mem::take(name) };
    }
}
```

**Accept the most general borrowed type.** `&str` not `&String`, `&[T]` not `&Vec<T>`, `&T` not `&Box<T>`, `Option<&T>` not `&Option<T>`. Where you only read a path, string or byte buffer, `impl AsRef<Path>` / `impl AsRef<str>` / `impl AsRef<[u8]>` is fine on parameters (never on struct fields; store `PathBuf` and `String`). Library code that only iterates can take `impl IntoIterator<Item = T>`; application code may simply take `&[T]`.

**Take ownership only when you need it, and then by value.** If a function stores or consumes its argument, take `T`, not `&T` plus an internal `.clone()`. If it only reads, take `&T`; if it mutates in place, `&mut T`. Return several values as a tuple or struct, not through `&mut` out-parameters (reusing a caller-owned buffer, as `Read::read` does, is the exception).

**Prefer owned data in structs.** A struct holding `&'a T` forces a lifetime onto every container. Owning a `String` or `Vec<u8>` is usually simpler and rarely the bottleneck. When a type does carry a lifetime, give it a descriptive name (`'src`, `'conn`); `'_` and `'a` are fine on simple functions.

**Keep `Rc`, `Arc`, `Box` and `RefCell` out of public signatures.** Take `&T`, `&mut T` or `T` and let callers decide how to own things. A service that must be shared implements a cheap `Clone` by wrapping its state in `Arc<Inner>` internally.

## Naming

| Item | Case | Notes |
|---|---|---|
| Types, traits, enum variants | `UpperCamelCase` | Acronyms are one word: `Uuid`, `HttpClient` |
| Functions, methods, modules, locals | `snake_case` | |
| Constants, statics | `SCREAMING_SNAKE_CASE` | |
| Type parameters | short, from the main bound | `T`, `R: Read`, `W: Write` |
| Lifetimes | short lowercase | descriptive when on a type |

- No `get_` prefix on getters: `fn len(&self)`, `fn name(&self) -> &str`, `fn name_mut(&mut self)`. Use bare `get` only when there is one obvious thing to get. Related: `set_foo(T)`, `take_foo()`, `with_foo(|f| ..)`.
- Conversion prefixes signal cost and ownership: `as_` (free, borrow to borrow), `to_` (expensive, or borrow to owned), `into_` (consumes `self`). Put `mut` in type order: `as_mut_slice`, not `as_slice_mut`.
- Constructors: `new` (primary), `with_capacity` / `new_with_foo` (variants), `try_new` (fallible), `from_foo` (conversion; pair important ones with a `From` impl). I/O resources use domain verbs: `File::open`, `TcpStream::connect`.
- `iter` / `iter_mut` / `into_iter` return types named `Iter` / `IterMut` / `IntoIter`; `keys()` returns `Keys`.
- Error types read verb-object-error: `ParseBoolError`, not `BoolParseError`.
- Avoid the suffixes `Service`, `Manager`, `Factory`, `Helper` and `Util`. Name the thing it is (`Bookings`, `Dispatcher`, `FooBuilder`). Don't repeat the module name in the type (`foo::Id`, not `foo::FooId`), and avoid abbreviations an outsider wouldn't know. Also drop redundant prefixes: `planning::Status`, not `planning::PlanningStatus`.
- If you implement `len()`, implement `is_empty()`.
- Feature names are bare: `std`, `serde`, `alloc`, never `use-std` or `no-std`.

## Model the domain with types

- **Newtypes** for semantic distinctions: `struct Miles(f64)` and `struct Kilometers(f64)` can't be mixed, where a type alias can. A newtype that encodes an invariant validates in a fallible constructor (`TryFrom`, `FromStr`, `try_new`) and never offers an infallible `From` from the raw type.
- **No `bool` parameters in public or shared signatures.** `report(true)` is unreadable at the call site and can't grow a third mode. Use a two-variant enum or two methods. The only exception is a private helper whose call sites sit a few lines away. When refactoring, an existing `bool` parameter is a smell to remove.
- **Named fields over tuples**, except single-field newtypes and very local code.
- **`Option` for absence, never sentinels** such as `-1` or `""`. **Data-carrying enums** instead of "field X is only meaningful when Y is set".
- **Use the strongest standard type:** `PathBuf` / `&Path` for paths, `Duration` for spans, `NonZeroU32` internally (keep plain integers at API boundaries). Reuse shared values from the project or its dependencies, such as `acorn_core::time::Hours`, `acorn_core::Diagnostic` and `MimeType` from ACORN's published crates, rather than a new local type for the same idea.
- **Independent flags** belong in a flag set; an enum models exactly one choice.

## Derive and implement the standard traits

Downstream crates can't add std traits to your types (the orphan rule), so you must. Derive whenever every field supports it: `Debug` (on every public type; hand-write it to redact secrets), `Clone` (except unique resources and key material), `Copy` (only small bitwise-copyable types), `PartialEq` / `Eq`, `PartialOrd` / `Ord` (never `PartialOrd` without `Ord` when a total order exists), `Hash` (consistent with `Eq`), `Default`. Implement `Display` for anything meant to be read. Add `#[must_use]` to pure functions and to types whose discarding is a bug.

Implement `From` / `TryFrom`, never `Into` / `TryInto` directly. Prefer `from` / `into` over `as`, which silently allows lossy casts. Implement `FromStr` rather than an ad-hoc `from_str` method, `FromIterator` and `Extend` on collections, and `IntoIterator` for both owned and borrowed forms. Implement `Deref` only on smart pointers and owning collections, never to fake inheritance. Overload operators only for their mathematical meaning.

Don't put derivable trait bounds on struct definitions: `#[derive(Clone)] struct Good<T>`, not `struct Bad<T: Clone + Debug>`. Bounds belong on the `impl` blocks that need them.

If you hand-write `Ord`, hand-write `PartialEq`, `PartialOrd` and `Hash` to agree with it (compare and ignore the same fields), and say in the docs which fields equality ignores. A derived `PartialEq` beside a custom `Ord` misbehaves in `BTreeMap`, `sort` and `dedup`.

## Constructors and builders

- Provide `new()` even when `Default` exists, and make them agree (one delegates to the other). Bag-of-options structs with public fields should always implement `Default`.
- Up to two optional parameters: inherent constructors (`new`, `with_a`, `with_b`). Beyond that, or when construction validates, use `bon`'s `#[derive(Builder)]`, the workspace's builder. Setters are named after fields, and validation happens once, in the constructor the builder calls.
- A constructor with four or more loose arguments should group them into semantic types: `Deposit::new(account, amount)` rather than four `&str` / `u64` parameters.

## Refactoring existing code

- Fix every smell the request is about, not just the cheap ones: clones that only satisfy the borrow checker, `&String` / `&Vec<T>` parameters, `unwrap` on fallible paths, `Rc<RefCell<_>>` in signatures, `get_` getters, `bool` parameters, `+` string concatenation, `#![deny(warnings)]`, nondeterministic `HashMap` iteration in output.
- Keep public behavior identical unless changing it is the point: the same operations, success and failure semantics, and output bytes. Turning a panic into an `Err` is the change callers want; dropping an error variant, removing a derive or changing what a constructor takes is not. If a signature must change, show the before and after and say why.
- Preserve quirks you don't understand and flag them, rather than silently "fixing" them.
- When the module has no tests, pin its current behavior with a few in its dedicated test file before you touch it.

## Everyday idioms

- **`Option` / `Result` combinators** (`map`, `and_then`, `ok_or_else`, `unwrap_or_else`, `as_ref`, `as_deref`) when they're clearer than `match`, and `match` when they're not. Collect fallible steps into `Result<Vec<_>, E>` and handle that result explicitly.
- **`format!` / `write!`** with inline arguments (`format!("{name}: {count}")`) for concatenation and substitution, not chained `+` or `str::replace`. `write!` into an existing buffer in hot paths.
- **Explicit types where inference obscures intent:** on `.into()`, `.parse()`, `.collect()` and complex iterator results. Prefer `let x: Vec<u32> = ..` to a turbofish.
- **Drop guards for cleanup** that must run on unwind. Bind them to a name (`let _guard = ..`), because `let _ = ..` drops immediately.
- **Closures that capture mixed ownership:** rebind in a block, then `move`:

  ```rust
  let job = {
      let cfg = cfg.clone();
      move || run(cfg, data)
  };
  ```

- **Import style:** one `use` per module path (`use foo::bar::{Bar, Baz};`); types and traits imported and used unqualified (`Regex`); free functions qualified by their module (`mem::take`, `fs::read`). No glob imports except `use super::*` in test modules and the crate's existing prelude.
- **Magic numbers** become named `const`s with a doc comment saying where the value comes from and what changing it affects.
- **Logging:** structured events through `tracing`, and CLI status through `Label::*()` (see [Conventions](#logging-and-cli-output)), never `println!` / `dbg!`.

## Concurrency and async

- Public types, and the futures they return, should be `Send` (and usually `Sync`). Pin it with a compile-time check so a refactor can't silently regress it:

  ```rust
  const _: () = {
      const fn assert_send<T: Send>() {}
      assert_send::<MyClient>();
  };
  ```

  Holding an `Rc` or a `RefCell` borrow across an `.await` makes a future `!Send`.
- Prefer message passing (channels) to shared state. When sharing is necessary, keep data with linked invariants under one lock, keep lock scopes to a few lines, never call user closures while holding a lock, and never return a `MutexGuard` from a public method.
- Write `async fn` rather than `fn -> impl Future`, except in traits or when setup must run outside the async block for a hot path.
- Long CPU-bound work inside async must yield (`tokio::task::yield_now().await`) or move to `spawn_blocking`; batch CPU work belongs on `rayon`.
- Library code doesn't spawn raw threads or assume a runtime; take an executor, a spawn function, or `impl AsyncRead` / `impl Read` from the caller.

## Performance

Design for usability first and optimize after measuring (`make bench`, `make bench-compare`). When you do: `Vec::with_capacity` or `collect()` over push loops; reuse caller-owned buffers in hot APIs (`fn read_into(&mut self, buf: &mut Vec<u8>)`); `Box<[T]>`, `Box<str>`, `Arc<str>` for long-lived immutable sequences; `shrink_to_fit` on long-lived collections built without a reservation; a faster hasher only for trusted keys; batch work instead of per-item locking. Derive `Copy` for small plain types and never for large ones.

## Attribution

The Mindset through Performance sections are adapted from the BeautifulRust `rust-best-practices` skill (<https://github.com/morganlinton/BeautifulRust>, MIT; see [BeautifulRust-LICENSE](../BeautifulRust-LICENSE)), edited to follow this skill's rules.

## Sorting

Formerly the standalone `sort` skill. Load it directly with `/praxis sort`. Rule IDs are `PRX-SORT-*` in the [rule catalog](rubric.md#sorting).

Apply deterministic ordering only within the scope of the requested change. Preserve comments, attributes, visibility, and implementation bodies while reordering.

### Alphabetic sorting

- **PRX-SORT-01:** Sort by the relevant identifier using case-insensitive lexical order unless the language or repository convention requires another order.
- **PRX-SORT-02:** Sort only constructs whose source order does not carry behavior, dependency, or explanatory meaning. Preserve intentional semantic ordering, such as match arms whose order determines behavior, ordered pipeline stages, protocol fields, or examples that build on one another.
- **PRX-SORT-03:** Keep a declaration's documentation comments, attributes, and attached conditional-compilation attributes with that declaration.

### Construct grouping

**PRX-SORT-04:** Group like constructs together before sorting alphabetically:

- Imports: do not edit them; `rustfmt` sorts them.
- Constants, type aliases, traits, enums, structs, implementations, free functions, and tests: keep each kind contiguous when reorganizing a file.
- Tests: group tests with their subject module or feature; sort independent tests alphabetically by name.
- `impl` blocks: group by implemented target type, as below.

Do not create empty narrative sections to sort code. Spacing follows [blank lines](#blank-lines).

### Rust group order

**PRX-SORT-05:** Order the groups as follows, each sorted alphabetically by its identifier:

0. Imports (always at the top of the file, sorted by rustfmt)
1. Constants
2. Type aliases
3. Traits
4. Enums
5. Structs
6. Implementations
7. Free functions
8. Tests

Groups are not separated by blank lines; see [blank lines](#blank-lines) for the only three that remain.

### Blank lines

**PRX-SORT-09:** Remove blank lines between items in the sorted scope, including between groups, between `impl` blocks and between functions. Keep exactly one blank line in only three places:

- after the last import (`use`, `extern crate` and non-test `mod` declarations at the top of the file);
- before a `#[cfg(test)]` test module declaration such as `#[cfg(test)] mod tests;`, which is the module's last item (PRX-SORT-07);
- in a test file, between the last helper function and the first `test_*` function or `proptest!` block.

Doc comments and attributes stay directly above their item. Blank lines inside function bodies are not part of sorting; leave them as they are.

### Rust implementations

**PRX-SORT-06:** Sort top-level `impl` blocks alphabetically by their implemented target type:

- `impl Foo` sorts under `Foo`.
- `impl Bar for Foo` also sorts under `Foo`, not under `Bar`.
- Group every implementation for the same target type together.
- Within a target-type group, sort by the complete `impl` header as a deterministic tie-breaker.
- Keep preceding attributes, such as `#[cfg(...)]`, attached to the implementation block they modify.

For example, order these blocks by `Document`:

```rust
impl Document { ... }
impl From<Input> for Document { ... }
impl MarkdownSupport for Document { ... }
```

### Test modules

- **PRX-SORT-07:** Declare `#[cfg(test)] mod tests;` as the last item of the subject module, preceded by one blank line.
- **PRX-SORT-08:** Name test functions `test_*`, sort them alphabetically within the `tests` module, and put no blank lines between them. `proptest!` blocks come first, directly before the other test functions.

## Errors, unwrap, and eserde

### Error reporting

Use `color-eyre`:

```rust
use color_eyre::eyre::{self, eyre, Result, WrapErr};

Err(eyre!("Configuration file cannot be empty"))
```

Command functions return `Void` (`eyre::Result<(), eyre::Report>`).

### Fixing `clippy::unwrap_used`

The workspace sets `unwrap_used = "warn"`. `clippy.toml` allows `unwrap()`/`expect()` in `#[test]` functions and `#[cfg(test)]` modules, so test code needs no attribute. Production code must not use bare `.unwrap()`. Prefer these strategies in order:

1. **Arithmetic rounding:** `format!("{val:.2}").parse().unwrap()` → `(val * 100.0).round() / 100.0`.
2. **Propagate:** when the function already returns `Result` or `Option`, return the error instead of panicking, without `?` (PRX-ERR-01): handle it with a `match` or a combinator such as `map_err` or `ok_or_else`.
3. **Fallbacks:** `unwrap_or_default()` or `unwrap_or(fallback)` when a sensible default exists.
4. **Iterator-safe alternatives:**
   ```rust
   // Before
   iter.filter(|x| !x.as_ref().unwrap().is_empty())
   // After
   iter.filter_map(Result::ok).filter(|x| !x.is_empty())
   ```
5. **Pattern matching:** replace guarded `.unwrap()` with `if let` or `let else`.
6. **`#[allow(clippy::unwrap_used)]` with a rationale comment:** only for genuinely infallible cases (hardcoded patterns, known-good templates, guarded invariants) where nothing above applies.

### eserde multi-error deserialization

Use `eserde` at user-facing JSON entry points to report every deserialization error instead of the first.

1. Change `#[derive(Deserialize)]` to `#[derive(eserde::Deserialize)]` on top-level structs only; it generates both `serde::Deserialize` and `eserde::EDeserialize`.
2. Every field type must implement `EDeserialize`. Add the field-level `#[eserde(compat)]` to fields whose types still use vanilla `serde::Deserialize`. Primitives, `String`, `Vec<String>`, and `Option<String>` need no compat.
3. Replace `serde_json::from_str` with `eserde::json::from_str`, which returns `DeserializationErrors` (`.iter()`, `.len()`; each error has `.message()` and `.path()`).

```rust
#[derive(eserde::Deserialize, Serialize, JsonSchema, Validate)]
#[serde(deny_unknown_fields)]
pub struct MySchema {
    pub name: String,
    pub count: Option<u32>,
    #[eserde(compat)]
    pub nested: MyNestedType,
}

#[derive(Deserialize, Serialize)]
pub struct MyNestedType { /* ... */ }
```

```rust
fn read_json(path: PathBuf) -> ApiResult<MySchema> {
    read_file(path).and_then(|content| {
        eserde::json::from_str::<MySchema>(&content).map_err(|errors| {
            for error in errors.iter() {
                let path = error.path().map_or("root", |p| p);
                let message = error.message();
                fail!("{path}: {message}");
            }
            eyre!("JSON has {} deserialization error(s)", errors.len().to_string().bold())
        })
    })
}
```

Only user-facing `read_json` entry points use `eserde::json::from_str`. YAML (`serde_norway::from_str`) and internal API calls stay unchanged. Existing examples: `crates/acorn-schema/src/codec.rs` and `crates/acorn-schema/src/standard/ckan.rs`.

## Conventions

### Logging and CLI output

Use `tracing` for logs and `Label::*()` from `acorn_host::terminal` for status markers, with `owo_colors` for extra styling:

```rust
use acorn_host::terminal::Label;
use owo_colors::OwoColorize;
use tracing::{debug, info, instrument, warn};

#[instrument(skip(data))]
fn process_data(data: Vec<u8>) -> eyre::Result<()> {
    debug!("Processing {} bytes", data.len());
    info!("{} {} items processed", Label::pass(), data.len().cyan().bold());
    Ok(())
}
```

Labels include `pass()`, `fail()`, `run()`, `skip()`, and `using()`. Never use bare `println!` for status output.

Verbosity: `-v` info, `-vv` debug, `-vvv`/`-vvvv` trace. The `ACORN_LOG_LEVEL` environment variable (usually set in `.env`) also controls the level.

### Feature flags

`acorn-lib` defaults to `["std"]` and layers features such as `core`, `alloc`, `wasm`, `std`, `net` (HTTP, lychee, tokio), `archive`, `template`, `progress`, `cli`, `db`, `analysis`, and `agentic`. Check `[features]` in `crates/acorn-lib/Cargo.toml` before gating code, and gate host-only code accordingly:

```rust
#[cfg(feature = "std")]
use std::fs::File;
```

Portable code must keep `make check-wasm` passing.

### Parallelism and builders

- Use `rayon` (`par_iter()`) for file and batch parallelism. The `--threads` argument sizes the global pool in `crates/acorn-cli/src/main.rs`.
- Use the `bon` crate (`#[derive(Builder)]`) for type-safe builders.

### Documentation

- All public modules, functions, and types need `///` docs (`missing_docs = "deny"`); intra-doc links must resolve (`broken_intra_doc_links = "forbid"`).
- Add `# Examples`, `# Errors`, and `# Panics` sections to complex public APIs.
- Update `README.md` for user-facing features and `ARCHITECTURE.md` for structural changes.
- Build docs with `make doc`; build or serve the book with `make book` / `make book-write`.

### Dependencies

Shared versions live in `[workspace.dependencies]` in the root `Cargo.toml`. Run `make audit` after changes and update `deny.toml` for new license concerns.

### Untrusted model output

Wrap inference output and fix text in `acorn_core::Untrusted` where it is produced: `Untrusted::new` takes anything `Into<T>`, so pass `&str`, `String` or `&String` directly. Keep the label through transformations with `map`, check it with `satisfies`, release it with `verify` into a validated type, and print it with `terminal()`. Only add `into_unreviewed`/`as_unreviewed` with a written reason:

```rust
#[expect(clippy::disallowed_methods, reason = "read-only diff preview; Plan::from_fixes is the only path to a write")]
fn projection<'a>(expected: &'a Untrusted, replacement: &'a Untrusted) -> (&'a String, &'a String) {
    (expected.as_unreviewed(), replacement.as_unreviewed())
}
```

### Common pitfalls

```rust
// Missing validation
pub name: String,
// Better
#[validate(length(min = 1, max = 100))]
#[serde(deserialize_with = "string_trim")]
pub name: String,

// Missing nested validation
pub contact: ContactPoint,
// Better
#[validate(nested)]
pub contact: ContactPoint,

// Ignoring offline mode
let response = reqwest::get(url)?;
// Better
if offline {
    return Err(eyre!("Network unavailable in offline mode"));
}
let response = network_get_request(url)?;
```

### Performance conventions

- Stream file operations instead of loading whole files where practical.
- Use `fancy_regex` for complex patterns and cache compiled regexes.
