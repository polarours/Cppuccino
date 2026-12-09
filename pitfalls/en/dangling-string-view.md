# Dangling `std::string_view`

## 1. Problem Statement

`std::string_view` is a non-owning view over a character sequence. It stores a
pointer and a length, so it can avoid copies and allocations, but it does not
own storage and does not extend the lifetime of the characters it points to.

That makes the lifetime rule blunt:

> the referenced characters must live at least as long as the view is used.

If the owner is destroyed, reallocated, or mutated in a way that invalidates the
view, reading the view is undefined behavior or a silent logic bug. This pitfall
is easy to miss because `string_view` parameters look safe and efficient while
the lifetime assumption is often left undocumented.

---

## 2. Scope and Non-Goals

### 2.1 Scope

This article covers:

1. why dangling `string_view` happens,
2. high-frequency bug patterns,
3. robust replacement and API-contract strategies,
4. review and migration checklists.

### 2.2 Non-Goals

This article does not discourage `string_view` in general. When the lifetime
contract is explicit, it is an excellent tool.

---

## 3. Minimal Bug Example

```cpp
#include <string>
#include <string_view>

std::string_view bad() {
    return std::string("temporary"); // view to destroyed temporary
}
```

The returned view points to dead memory. Any access is undefined behavior.

---

## 4. Why It Fails

`std::string("temporary")` creates a temporary string object. Its lifetime ends
at the end of the full expression that contains the `return` statement. The
implicit conversion to `std::string_view` happens while the temporary exists,
but the view does not keep it alive.

A `string_view` stores pointer plus length and no ownership token. After the
temporary is destroyed:

1. the pointer is stale,
2. the length is stale metadata,
3. reads through the view are undefined behavior.

This is why `std::to_string(42)`, `std::string("x") + "y"`, and any other
temporary-producing expression are dangerous when the result is captured as a
view.

---

## 5. `string_view` Is a Borrowing Type

Treat `string_view` as a borrow, not as a lightweight owned string value.

Borrow rule:

> the producer's lifetime must dominate the consumer's usage interval.

If this rule cannot be proved at the call site, use an owning `std::string`.

---

## 6. Frequent Dangling Patterns

### 6.1 Returning a View to a Local String

```cpp
std::string_view f() {
    std::string s = "abc";
    return s; // dangling
}
```

### 6.2 Returning a View to a Temporary Result

```cpp
std::string_view g() {
    return std::string("x") + "y"; // temporary destroyed
}
```

### 6.3 Storing a View to Transient Input

```cpp
struct Holder {
    std::string_view v;
};

Holder make_holder() {
    std::string tmp = "abc";
    return Holder{tmp}; // Holder::v dangles
}
```

### 6.4 Capturing a View in an Async Callback

The callback runs later, after the original storage may already be gone.

### 6.5 A View into a String That Reallocates

If the owning `std::string` reallocates, previously created views may dangle.

---

## 7. “Works in Tests” Is Not Evidence

A dangling view may appear valid in a small test because the memory has not yet
been reused. Under optimization, different allocator behavior, or timing shifts,
the same code can fail unpredictably.

Correctness requires a lifetime proof, not empirical luck.

---

## 8. Distinguish Two Classes of Invalidity

### 8.1 Lifetime Invalidity

The backing storage no longer exists. Accessing it is undefined behavior.

### 8.2 Content or Range Invalidity

The storage still exists, but the view no longer describes what the caller
assumes. For example, the owner changed its bytes in place, changed its length,
or violated an encoding invariant. This is not always a memory-safety error, but
it is still a correctness bug.

---

## 9. Safe Return-Type Strategy

If a function must return data that outlives the call, return an owning type:

```cpp
std::string make_name() {
    return std::string("name");
}
```

Return `string_view` only when the view is documented to point at storage the
caller owns and keeps alive, or at static storage such as a string literal.

---

## 10. Good Parameter Use Cases

A `std::string_view` parameter is often ideal when:

1. the callee does not store the view,
2. the callee uses the data only during the call,
3. the API can accept `std::string`, string literals, and substrings without
   creating a temporary `std::string` first.

```cpp
void log_line(std::string_view msg);
```

This avoids overload explosion while leaving ownership with the caller.

### 10.1 C API Boundary

A `string_view` is not guaranteed to be null-terminated. Its valid range is
`[data(), data() + size())`; `data()[size()]` is not part of the contract. If
you need a C string, copy to `std::string` and use `c_str()`.

When printing a bounded sequence, use the length explicitly:

```cpp
#include <cstdio>
#include <string_view>

void print_line(std::string_view text) {
    std::printf("%.*s\n", static_cast<int>(text.size()), text.data());
}
```

Passing `text.data()` to `strlen` is not safe in general; the byte after
`size()` may not be `'\0'`.

---

## 11. Dangerous Storage Patterns

Avoid storing `string_view` in long-lived objects unless the owner lifetime is
explicit and enforced.

High-risk examples:

1. a config registry storing views into temporary parse buffers,
2. cache keys as views into request-local strings,
3. event payload views crossing thread boundaries,
4. a `string_view` key over mutable storage whose bytes can change.

---

## 12. Class Design Rule

If a class stores text beyond a call boundary, prefer a `std::string` member by
default.

Use a `string_view` member only when the class is explicitly a non-owning view
type and its constructor and documentation define the lifetime preconditions
clearly.

---

## 13. API Contract Documentation Template

For any API that takes or returns `string_view`, document:

1. ownership model: borrowed versus owned,
2. required backing-storage lifetime,
3. whether the view is stored internally,
4. thread and async usage constraints,
5. whether the callee needs a null-terminated C string.

Without this contract, misuse is likely.

---

## 14. `substr` and View Chaining

`std::string_view::substr` returns another view. It does not allocate and does
not extend lifetime.

```cpp
std::string owner = "abcdef";
std::string_view whole = owner;
std::string_view part = whole.substr(1, 3); // still borrows owner
```

Chained views are cheap, but lifetime-neutral: every derived view depends on the
original storage remaining valid.

---

## 15. Interaction with `std::string` Mutations

A view into a `std::string` can become invalid if the string is modified in a
way that reallocates, or can become logically stale if the string's bytes or
length change.

```cpp
std::string owner = "enough text to force a heap buffer";
std::string_view view = owner;

owner.reserve(4096);           // may reallocate
// using view here may be UB

std::string_view fresh = owner; // reacquire after mutation
```

Rules:

1. freeze the owner while the view is in use, or
2. reacquire the view after mutation.

---

## 16. Threading and `string_view`

`string_view` is trivially copyable, but copying the view is not copying the
underlying data.

If another thread destroys or mutates the owner concurrently, view consumers can
observe a data race or undefined behavior. Treat owner synchronization as the
primary concern; the view itself provides no synchronization.

---

## 17. Asynchronous Systems Risk Amplifier

In async pipelines, callbacks may execute far from the capture point. Borrowed
views crossing queue boundaries are a frequent failure source.

Safe default at async boundaries:

1. convert to an owning `std::string`,
2. then pass it forward.

---

## 18. Safer Conversion Boundary Pattern

```cpp
void enqueue(std::string s);

void enqueue_view(std::string_view sv) {
    enqueue(std::string(sv)); // ownership boundary explicit
}
```

This introduces a copy cost but removes lifetime ambiguity.

---

## 19. Performance Perspective

`string_view` can reduce copies in hot paths, but dangling bugs are expensive in
production.

Optimization sequence:

1. establish a lifetime-safe baseline,
2. profile,
3. optimize selected paths with clear contracts.

Never trade correctness for a speculative micro-optimization.

---

## 20. Static Analysis and Tooling

Useful checks:

1. compiler warnings for returning references or views to temporaries, where
   available,
2. static analyzers that model escape and lifetime,
3. AddressSanitizer for many dangling-access manifestations.

Tooling helps, but it cannot infer every lifetime contract. The repository's
[Failure Atlas](../../docs/en/failure-atlas.md) keeps a `string_view` example
that is compiled and run under ASan in CI; the broken variant is expected to
report `heap-use-after-free`.

---

## 21. Common Anti-Patterns

1. Returning `string_view` from functions that build temporary strings.
2. Storing a parameter `string_view` directly in a persistent member.
3. Capturing `string_view` by value in an async callback while the owner is
   transient.
4. Using `string_view` as a map key over mutable or transient storage.
5. Assuming string literals and temporary `std::string` objects have equivalent
   lifetimes.
6. Passing `string_view::data()` to an API that expects a null-terminated C
   string.

---

## 22. Migration Guidance for Legacy Code

1. Search for `string_view` return types.
2. Audit member fields of type `string_view`.
3. Mark APIs as borrowing or owning explicitly.
4. Convert risky storage sites to `std::string`.
5. Review C API boundaries for null-termination assumptions.
6. Add tests around async and mutation-heavy paths.

This migration often prevents hard-to-reproduce production incidents.

---

## 23. Review Checklist

- [ ] Does any `string_view` outlive the referenced storage?
- [ ] Are returned views guaranteed to reference stable storage?
- [ ] Are stored views documented as borrowed with explicit lifetime assumptions?
- [ ] Do async paths convert borrowed views to owning strings at the boundary?
- [ ] Do mutating owner operations invalidate active views?
- [ ] Are C API calls relying on an unguaranteed null terminator?
- [ ] Are API contracts explicit about lifetime preconditions?

If any item is uncertain, prefer ownership.

---

## 24. Correct Strategy Summary

1. Return `std::string` when ownership must escape.
2. Use `string_view` for read-only, non-storing call-path parameters.
3. Treat `string_view` members as advanced borrowing design requiring strict
   contracts.
4. Convert to an owning string at async or storage boundaries.
5. Do not assume null termination.
6. Document lifetime assumptions in every public API.

---

## Standard references

- `[string.view.general]` — non-owning view requirements
- `[string.view.access]` — `data()` and `size()`
- `[string.view.ops]` — `substr`, `remove_prefix`, and related operations
- `[string.view.conv]` — conversion from `std::string`
- `[basic.life]` — object lifetime rules
- [cppreference: `std::basic_string_view`](https://en.cppreference.com/w/cpp/string/basic_string_view)
- [cppreference: `operator""sv`](https://en.cppreference.com/w/cpp/string/basic_string_view/operator%22%22sv)
- [cppreference: `substr`](https://en.cppreference.com/w/cpp/string/basic_string_view/substr)

---

## Example

A runnable version of this topic:

- [pitfall-dangling-string-view.cpp](../../examples/pitfall-dangling-string-view.cpp)

---

## 25. Conclusion

`std::string_view` is a high-value performance and API-ergonomics tool, but only
under explicit lifetime discipline.

Its non-owning nature is both strength and hazard.

Engineering rule of thumb:

> when the lifetime is obvious and bounded, `string_view` is excellent;
> when the lifetime is uncertain or crosses a boundary, own the string.

Correctness first, then optimization.
