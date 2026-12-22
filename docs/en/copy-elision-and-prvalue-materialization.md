# Copy Elision and prvalue Materialization

Copy elision is not just "the compiler removed a copy". Since C++17, several
return and initialization forms are defined in terms of a result object, and
no copy or move operation is performed at all. Reasoning from a chain of
temporary objects is therefore misleading for modern code.

This chapter separates three ideas that are often mixed together:

- copy elision: an allowed omission of a copy or move in specified contexts;
- prvalue materialization: creating an object from a prvalue when an object is
  actually needed;
- NRVO: an optional optimization for a named local object.

## What copy elision actually means

A copy or move constructor can have observable side effects. The standard
therefore does not allow an implementation to remove arbitrary copy/move
operations. It permits elision only in the cases listed by
`[class.copy.elision]`, and it separately defines prvalue initialization in
`[dcl.init]` and temporary materialization in `[conv.rval]`.

The terms are often used loosely:

- **RVO** is commonly used for returning an unnamed temporary. For a prvalue
  return in C++17 and later, there may be no copy or move to optimize away.
- **NRVO** is the optional optimization that constructs a named local object
  directly in the return object. It is not guaranteed.

The useful distinction is not "which compiler optimization happens", but
"which object is being initialized, and is a copy/move required by the
language rules".

## The C++17 prvalue model

A prvalue is a value expression, not an object with an address. It can compute
a value, or it can be used to initialize an object. A temporary object is
created only when a prvalue must be materialized, for example when it is bound
to a reference or when an object identity is required. This is the temporary
materialization conversion `[conv.rval]`.

```cpp
#include <iostream>

struct T {
    T() { std::cout << "T\n"; }
    T(const T&) = delete;
    T(T&&) = delete;
    ~T() { std::cout << "~T\n"; }
};

int main() {
    T a = T{};        // directly initializes a; no copy/move
    const T& b = T{}; // materializes a temporary, lifetime extended to b
    (void)a;
    (void)b;
}
```

With C++17 or later this compiles even though both copy and move constructors
are deleted. The output is two `T` constructions followed by two `~T`
destructions. If a copy or move were required, the program would be ill-formed.
Binding a prvalue to `const T&` or `T&&` materializes a temporary whose
lifetime follows the reference rules in `[class.temporary]`; binding does not
make the prvalue itself an object.

## Guaranteed and optional cases

The clearest guaranteed case is returning a prvalue of the same class type.
The result object is initialized directly from the operand; there is no
separate temporary to copy or move.

```cpp
#include <iostream>

struct Widget {
    Widget() { std::cout << "Widget\n"; }
    Widget(const Widget&) = delete;
    Widget(Widget&&) = delete;
    ~Widget() { std::cout << "~Widget\n"; }
};

Widget make_widget() {
    return Widget{};
}

int main() {
    Widget w = make_widget();
    (void)w;
}
```

This is valid C++17 code. In C++14 the same program is rejected because the
copy/move constructor is required before the optional optimization is
considered. A compiler may still print exactly one `Widget` construction in
the C++17 case; the important point is that the language no longer relies on
the optimization to make the program valid.

Returning a named local is different:

```cpp
struct Named {
    Named() = default;
    Named(const Named&) = default;
    Named(Named&&) = default;
};

Named make_named() {
    Named n;
    return n;  // NRVO candidate; not guaranteed
}
```

NRVO may construct `n` directly in the return object. If the implementation
does not elide, the return expression must be movable or copyable. If both
constructors are deleted, `return n;` is ill-formed; do not depend on an
optimizer choosing NRVO. This is why "it works on my compiler" is not a
portable rule for named returns.

## Returning locals and the std::move trap

The rule of thumb is simple: return the local object by name and let the
language perform the implicit move when needed. Explicit `std::move` in a
return statement is not a performance switch; it changes the expression to an
xvalue and prevents NRVO, because the operand is no longer a named local
object.

```cpp
#include <iostream>
#include <utility>

struct T {
    T() { std::cout << "T\n"; }
    T(const T&) { std::cout << "copy\n"; }
    T(T&&) { std::cout << "move\n"; }
};

T make_prvalue() {
    return T{};       // guaranteed prvalue result; no copy/move
}

T make_named() {
    T t;
    return t;         // NRVO candidate; otherwise implicit move
}

T force_move() {
    T t;
    return std::move(t); // explicit xvalue; NRVO is not available
}

int main() {
    T a = make_prvalue();
    T b = make_named();
    T c = force_move();
    (void)a;
    (void)b;
    (void)c;
}
```

On a typical optimized build, `make_named()` may construct only one `T`
because NRVO applies; with `-fno-elide-constructors` it may also construct a
temporary and move from it. `force_move()` requires an accessible move
constructor and is not a substitute for NRVO. Use `std::move` when you
actually need to transfer ownership of a named object, not by habit.

## Side effects, debugging, and benchmarks

Constructor counters and logs are useful for observing what a particular build
does, but they are not a proof of the language rule. Results vary with
optimization level, compiler, and whether optional elision is enabled. A debug
build may show more copies or moves than a release build; `-fno-elide-constructors`
can deliberately expose optional NRVO candidates.

To test a guarantee, make the copy and move constructors deleted (or otherwise
unavailable) and compile the intended form. If it compiles in the target
language mode, the compiler has no copy/move operation available to call; that
is stronger evidence than a log count. For performance, measure representative
workloads with production flags rather than a tiny constructor-print example.
Do not claim that a copy was "optimized away" when the standard requires
direct initialization and no copy exists.

## API design and exception safety

Returning by value is the default for value-semantic APIs: it is clear at the
call site and does not force an output parameter or a manual heap allocation.
Do not add `std::move` or a raw pointer merely to avoid a copy that the
language already does not require. If a function returns a named local and
relies on NRVO for a type that is not copyable or movable, the API is relying
on an optional optimization; make the type movable or change the design.

Exception safety does not depend on a hidden temporary existing. If a
constructor throws while initializing the result object, the object is not
constructed and its subobjects that were already constructed are destroyed
according to normal rules. A value-returning function should establish its
invariants through constructors and release resources through destructors
regardless of whether NRVO or a move occurs. A `noexcept` move constructor is
still valuable for container reallocation, but it is not what makes the
C++17 return guarantee work.

## Review checklist and references

- [ ] Is the discussion about a prvalue return, a named local, or a
      materialized temporary?
- [ ] Does the code rely on NRVO for correctness rather than performance?
- [ ] Are `std::move` calls in return statements justified by ownership
      transfer?
- [ ] Is the target language mode at least C++17 for guaranteed prvalue
      initialization?
- [ ] Are copy/move counts being used only as observations, not as the
      semantic argument?
- [ ] Are API correctness and exception safety independent of optional
      optimization?
- [ ] Are performance conclusions based on realistic builds and workloads?

References:

- [Copy elision](https://en.cppreference.com/w/cpp/language/copy_elision)
- [Value categories](https://en.cppreference.com/w/cpp/language/value_category)
- [Reference initialization](https://en.cppreference.com/w/cpp/language/reference_initialization)
- [return statement](https://en.cppreference.com/w/cpp/language/return)
- Standard clauses: `[class.copy.elision]`, `[dcl.init]`, `[conv.rval]`,
  `[class.temporary]`, `[basic.lval]`

## Example

A runnable version of this topic:

- [copy-elision.cpp](../../examples/copy-elision.cpp)

## Summary

C++17 made prvalue initialization part of the language model rather than an
optimization detail. Return values directly, keep NRVO optional, avoid
habitual `std::move` in return statements, and test guarantees with deleted
copy/move operations instead of constructor-count folklore.
