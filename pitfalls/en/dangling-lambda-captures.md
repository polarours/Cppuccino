# Dangling Lambda Captures

## 1. Problem Statement

A lambda can capture by value, by reference, or through an init-capture. When a
lambda that captured by reference outlives the referenced object, its closure
contains a dangling reference. Calling it is undefined behavior.

The failure is subtle because the closure object itself is valid; only the
captured binding is invalid. The code may appear to work in local tests, then
fail after an optimization, a different stack layout, or a change in scheduling.

---

## 2. Scope and Non-Goals

### 2.1 Scope

This article covers:

1. why dangling captures happen,
2. common escape scenarios,
3. async and threading amplifiers,
4. safe capture and ownership patterns,
5. practical review checks.

### 2.2 Non-Goals

This article does not discourage lambdas. The goal is explicit lifetime
reasoning, not stylistic restriction.

---

## 3. Minimal Failing Example

```cpp
#include <functional>

std::function<int()> make_bad() {
    int x = 7;
    return [&x]() { return x; };  // x dies when make_bad returns
}
```

When `make_bad` returns, the local `x` is destroyed. The returned closure still
contains a reference to that dead object. Calling it is undefined behavior.

---

## 4. Why Reference Captures Dangle

A closure stores capture state:

- by-value capture stores a member copy;
- by-reference capture stores a binding to the external object;
- init-capture can store a value, a reference, or a moved object.

The language does not extend the lifetime of an object merely because a lambda
captured it by reference. The closure's lifetime and the referenced object's
lifetime are independent.

A reference capture is safe only when the referenced object outlives every use
of the closure. That is a lifetime contract, not a syntactic guarantee.

---

## 5. “Looks Fine” Is Not Evidence

A dangling reference can produce a plausible value when the old stack slot or
heap block has not been reused. The same program can fail when:

1. optimization changes register allocation or stack reuse,
2. a different call path overwrites the storage,
3. timing shifts under load,
4. the compiler or standard library changes.

Correctness must come from lifetime reasoning, not from observing one run.

---

## 6. Escape Scenarios That Commonly Trigger Dangling

### 6.1 Returning a Lambda

Returning a lambda that captured local references leaves those references
pointing into the caller's dead frame.

### 6.2 Storing in a Longer-Lived Object

Assigning the lambda to a class member, global callback table, event bus, or
deferred work queue extends the closure's lifetime beyond the captured scope.

### 6.3 Async Execution

Passing the lambda to a thread pool, timer, coroutine continuation, or executor
means invocation may happen after the capture scope has ended.

### 6.4 Detached Threads

A detached worker that captures local references is especially dangerous because
the parent scope may finish before the worker runs.

---

## 7. Safe Baseline: Capture by Value for Escaping Lambdas

```cpp
#include <functional>

std::function<int()> make_good() {
    int x = 7;
    return [x]() { return x; };  // the closure owns a copy
}
```

The closure owns its copy of `x`, so invoking it after the function returns is
valid. This is the default safe choice when a lambda escapes.

---

## 8. Capture Defaults and Their Risks

### 8.1 `[&]`

Captures every odr-used outer variable by reference. It is convenient for
in-place algorithms, but it is high risk when the lambda escapes.

### 8.2 `[=]`

Captures by value. Before C++20, `[=]` could also implicitly capture `this` by
pointer; C++20 deprecated that implicit capture. Modern code should make `this`
capture explicit. Use `[*this]` when the closure needs a snapshot of the object.

### 8.3 Recommendation

Avoid broad capture defaults in nontrivial callbacks. An explicit capture list
records ownership intent: `[x]` owns a copy, `[&x]` borrows, `[p = std::move(p)]`
transfers ownership.

---

## 9. `this` Capture Pitfall

Capturing `this` copies a pointer, not the object. If the object is destroyed
before the callback runs, the closure holds a dangling `this`.

```cpp
class Worker {
public:
    void schedule();
private:
    int value_ = 0;
};

void Worker::schedule() {
    submit([this] { use(value_); });  // unsafe if *this may die first
}
```

`[*this]` is different: it captures a copy of the object. Use it only when a
snapshot is the intended semantics, and remember that copied pointer or view
members still obey their own ownership rules.

---

## 10. Safer `this` Strategies

### 10.1 Capture a Snapshot by Value

```cpp
submit([v = value_] { use(v); });
```

This works when the callback needs only an immutable snapshot.

### 10.2 Shared Ownership Lifetime Extension

```cpp
class Worker : public std::enable_shared_from_this<Worker> {
public:
    void schedule() {
        auto self = shared_from_this();
        submit([self] { self->do_work(); });
    }
    void do_work();
};
```

The closure keeps the object alive. This changes the ownership graph; avoid
cycles where the object owns the callback that owns the object.

### 10.3 Weak Ownership for Observers

```cpp
class Worker : public std::enable_shared_from_this<Worker> {
public:
    void schedule() {
        auto weak = weak_from_this();
        submit([weak] {
            if (auto self = weak.lock()) {
                self->do_work();
            }
        });
    }
    void do_work();
};
```

This avoids both dangling and forced extension. It requires the object to be
owned by a `std::shared_ptr`; `weak_from_this()` on a stack object is not valid
for this purpose.

---

## 11. `std::reference_wrapper` Is Not a Fix

`std::ref(x)` stores reference semantics explicitly, but it does not extend the
lifetime of `x`.

```cpp
#include <functional>

std::function<int()> make_bad_with_ref() {
    int x = 5;
    return [r = std::ref(x)] { return r.get(); };  // still borrows x
}
```

After `x` is destroyed, the wrapper still refers to dead storage. Use
`reference_wrapper` only when an external lifetime contract already guarantees
that the referenced object outlives the callable.

---

## 12. Moving into Capture

Init-capture with `std::move` transfers ownership into the closure:

```cpp
#include <memory>

auto make_owner() {
    auto p = std::make_unique<int>(99);
    return [p = std::move(p)] { return *p; };  // closure owns the pointee
}
```

The resulting closure is move-only. It cannot be stored in `std::function`,
which requires a copyable callable; keep it in `auto`, use a move-only wrapper,
or use `std::move_only_function` in C++23.

---

## 13. Value Capture Is Not Always Ownership

Copying a pointer or a view does not copy the pointed-to object:

```cpp
#include <functional>

std::function<int()> capture_pointer() {
    int value = 42;
    int* p = &value;
    return [p] { return *p; };  // p points to a dead local
}
```

The closure owns the pointer value, but not the `int` it points to. The same
applies to `std::string_view`, `std::span`, iterators, and references. Value
capture is ownership only when the captured value itself owns its data.

---

## 14. Async and Threaded Callbacks

With async frameworks, execution may happen later and on another thread. That
widens the lifetime window and adds a synchronization requirement.

A `shared_ptr` capture keeps the object alive, but it does not synchronize access
to the object's mutable state. Protect that state separately, or pass immutable
snapshots.

Design assumptions such as “this callback runs immediately” are unsafe unless the
API explicitly guarantees synchronous invocation.

---

## 15. Coroutines and Lambda Captures

A lambda that is itself a coroutine can suspend. Its closure object must remain
alive across suspension points, and reference captures can become invalid when
the enclosing scope exits.

If a coroutine continuation may run after the caller's scope ends, capture by
value or use explicit ownership. Do not assume that a suspended coroutine keeps
referenced locals alive.

---

## 16. Performance Considerations

Value capture may copy data, but reference-capture bugs usually cost more than a
small copy.

Optimization sequence:

1. make the lifetime safe,
2. profile,
3. optimize heavy captures with move, smart pointers, or immutable shared state.

Do not trade correctness for a speculative micro-optimization.

---

## 17. Detection and Tooling

Useful layers:

1. AddressSanitizer for many use-after-free manifestations;
2. UBSan for broader undefined-behavior signals;
3. ThreadSanitizer for races in async paths;
4. static analysis for escaping lambda references;
5. code review with an explicit capture checklist.

For stack-local captures, ASan may need `detect_stack_use_after_return=1` to
catch the invalid access. No single tool proves the absence of lifetime bugs.

```bash
g++ -std=c++20 -fsanitize=address,undefined -g -O1 main.cpp -o main
ASAN_OPTIONS=detect_stack_use_after_return=1 ./main
```

On the project toolchain, the minimal example reports `stack-use-after-return`
at the lambda's `return x`.

---

## 18. Code Smells

1. An escaping lambda uses `[&]`.
2. A callback captures local references and is stored beyond scope.
3. A member callback captures raw `this` in an async path.
4. A large API uses default captures with unclear ownership semantics.
5. Lifetime assumptions exist only in comments, not in types or contracts.

---

## 19. Safer Design Rules

1. If a lambda may escape, default to value capture.
2. For object methods, choose `shared_ptr` or `weak_ptr` explicitly.
3. Keep capture lists explicit and minimal.
4. Prefer immutable snapshots over shared mutable references.
5. Document callback lifetime contracts in the API.

---

## 20. API Contract Example

A callback-taking API should specify:

1. whether the callback can run asynchronously,
2. whether it may outlive the caller's scope,
3. required lifetime of referenced arguments,
4. thread or executor context.

Clear contracts prevent accidental dangling by API users.

---

## 21. Review Checklist

- [ ] Does the lambda escape the current scope?
- [ ] Are any references captured in an escaping lambda?
- [ ] Is `this` captured in a deferred or async path?
- [ ] Is the ownership model explicit (`value`, `shared`, `weak`)?
- [ ] Are capture defaults avoided for nontrivial callbacks?
- [ ] Are lifetime assumptions documented in the API contract?
- [ ] If the lambda is move-only, is the storage type compatible?

If any answer is unclear, redesign the capture strategy.

---

## 22. Migration Guidance

For existing codebases:

1. search for `[&]` in callback-heavy modules,
2. classify escaping versus non-escaping lambdas,
3. convert escaping captures to value or owned forms,
4. introduce shared or weak ownership where needed,
5. add sanitizer-backed async tests.

This process removes a large class of nondeterministic production bugs.

---

## Standard references

- `[expr.prim.lambda]` — lambda expressions and closure types
- `[expr.prim.lambda.capture]` — capture semantics
- `[func.wrap.func]` — `std::function` requirements
- `[func.wrap.move.only]` — `std::move_only_function` (C++23)
- `[util.smartptr.shared]` — `std::shared_ptr`
- `[util.smartptr.weak]` — `std::weak_ptr`
- [cppreference: lambda capture](https://en.cppreference.com/w/cpp/language/lambda)
- [cppreference: `std::function`](https://en.cppreference.com/w/cpp/utility/functional/function)
- [cppreference: `std::enable_shared_from_this`](https://en.cppreference.com/w/cpp/memory/enable_shared_from_this)
- [cppreference: `std::weak_ptr`](https://en.cppreference.com/w/cpp/memory/weak_ptr)

---

## Example

A runnable version of this topic:

- [pitfall-dangling-lambda-captures.cpp](../../examples/pitfall-dangling-lambda-captures.cpp)

---

## 23. Summary

Dangling lambda captures are lifetime-contract failures. The pattern is simple,
but the consequences are severe and nondeterministic.

Practical baseline:

1. escaping lambda -> no implicit reference capture,
2. async callback -> explicit ownership strategy,
3. `this` capture -> treat it as a pointer lifetime problem,
4. value capture of a pointer or view is still non-owning,
5. verify with tooling and review checklists.

Lambdas are safe and expressive when lifetime is explicit. They become dangerous
when capture semantics are implicit and assumptions are undocumented.
