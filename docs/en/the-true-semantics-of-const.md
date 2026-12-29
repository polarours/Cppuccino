# The True Semantics of `const`

`const` is a type-level restriction, not a promise that an object is
"immutable" in every possible sense. It is enforced by the compiler for the
access path it qualifies: through a `const` pointer, reference, or member
function, non-`mutable` subobjects cannot be modified. That guarantee is
stronger than a comment and weaker than a claim about the whole program.

## What `const` actually constrains

A `const` object cannot be modified through that object's name except for its
`mutable` subobjects. A `const` member function treats `this` as a pointer to
a const-qualified object, so it cannot assign to ordinary data members or
call non-const member functions on them. `mutable` members are the explicit
exception: they may be changed even when the containing object is accessed
through a `const` path.

```cpp
#include <iostream>

class Counter {
public:
    void increment() {
        ++count_;
    }

    int getCount() const {
        if (!cache_valid_) {
            cached_value_ = count_;
            cache_valid_ = true;
        }
        return cached_value_;
    }

private:
    int count_ = 0;
    mutable bool cache_valid_ = false;
    mutable int cached_value_ = 0;
};

int main() {
    Counter counter;
    counter.increment();
    std::cout << counter.getCount() << '\n';
}
```

`getCount()` is a `const` member function, yet it writes the `mutable` cache.
The compiler accepts that because `cache_valid_` and `cached_value_` are
explicitly marked. `count_` is not `mutable`, so `getCount()` cannot change
the counter's value.

`const` is not a statement that the bytes occupied by the object never change.
It is a restriction on the access path. The class above does not make its
cache thread-safe: two threads calling `getCount()` through the same object
can race on the mutable fields. `const` never implies "safe to call
concurrently". Synchronization must be designed separately.

## Logical state, physical state, and `mutable`

Designers often describe an object as having:

- **logical state**: the externally observable value or behavior;
- **physical state**: implementation details such as capacity, caches, or
  diagnostics.

That distinction is useful, but it is a design model, not a language rule.
The compiler knows which members are `mutable`; it does not know which members
are semantically important to your users. A `const` member function can call a
non-const function on a pointer member, write a global, perform I/O, or modify
a `mutable` field; the compiler cannot infer that all those effects preserve
your intended logical state.

Use `mutable` only for state that is genuinely an implementation detail, such
as a lazily computed cache or instrumentation counter. Document why the member
is mutable and how concurrent access is handled. A `mutable` member is not a
license to hide a meaningful state change behind a `const` method.

## Const at the type level

The position of `const` matters:

```cpp
void inspect(const int& value) {
    (void)value;
}

int main() {
    int x = 0;

    const int* p1 = &x;        // pointer to const int
    int* const p2 = &x;        // const pointer to int
    const int* const p3 = &x;  // const pointer to const int

    inspect(x);
    (void)p1;
    (void)p2;
    (void)p3;
}
```

- `const int*` means the pointee cannot be modified through this pointer;
  the pointer itself can be reassigned.
- `int* const` means the pointer cannot be reassigned; the pointee can be
  modified through it.
- `const int* const` combines both restrictions.
- `const T&` binds to temporaries and avoids copies, and prevents mutation
  through that reference. A `const` value parameter at the top level is part
  of the function definition but does not distinguish overloads.

`const` overloads are common for containers: a non-const `operator[]` may
return a mutable reference, while a const overload returns a const reference.
The constness of `*this` selects the overload and determines what the caller
can do with the result.

`const` is also not `constexpr`. A `const` object may be initialized at
runtime and can still contain mutable state; a `constexpr` object is usable in
constant expressions and is implicitly const. Use `constexpr` for compile-time
values and `consteval` for immediate functions; use `const` for runtime
read-only interfaces.

## Casting `const` away

`const_cast` removes a const qualifier from a pointer or reference. It is
sometimes required to interoperate with a C API that takes a non-const pointer
while the underlying object is documented not to be modified. That is a
different situation from mutating an object that was originally defined as
`const`.

Modifying an object that was originally declared `const` through a
`const_cast` is undefined behavior. The compiler may place such an object in
read-only memory or assume that its value does not change. Calling a non-const
member function through a `const_cast` is safe only if that function does not
actually modify a non-mutable subobject and the object's lifetime and storage
permit the access. Review the actual object definition, not just the local
type.

Prefer a `const`-correct API, a `mutable` implementation detail, or an
explicit ownership transfer over casting constness away.

## Performance, readability, and API design

`const` on a reference parameter communicates that the function does not
modify the argument through that reference, and it lets callers pass
temporaries without an extra copy. `const` member functions make the read-only
part of an interface visible and allow const objects to be used where a
read-only view is expected. These are primarily correctness and API benefits.

Do not assume that a `const` member function is faster than a non-const one.
`const` is not a purity annotation: a const method can perform I/O, mutate
mutable members, or call functions with side effects. A compiler may optimize
a particular const object when it can see the whole definition and prove no
modification, but a benchmark comparing two identical methods with different
const qualifiers is not a meaningful test of the language. In fact, a benchmark
of `const` versus non-const methods can easily measure noise or inlining
decisions rather than constness.

A const-qualified interface is valuable when it accurately describes what the
function does to the object it receives. An inaccurate const method is worse
than an honest non-const one because it misleads callers and reviewers.

## Example, review checklist, and references

- Runnable example:
  [const-vs-non-const.cpp](../../examples/const-vs-non-const.cpp)
- Related: [References and Binding Rules](reference-binding-rules.md),
  [RAII and Exception Safety](raii-and-exception-safety.md),
  [Noexcept and Move Operations](noexcept-and-move-operations.md)

Review checklist:

- [ ] Does every `const` member function avoid changing non-mutable state?
- [ ] Is every `mutable` member documented as physical state, with a
      synchronization rule if it can be shared?
- [ ] Are pointer/reference const levels placed intentionally?
- [ ] Is `const_cast` used only at a documented C-API boundary, never to
      modify an originally const object?
- [ ] Does the API communicate read-only intent without claiming thread safety
      or a performance guarantee?

References:

- [const qualifier](https://en.cppreference.com/w/cpp/language/cv)
- [const member functions](https://en.cppreference.com/w/cpp/language/member_functions)
- [mutable](https://en.cppreference.com/w/cpp/language/data_members#mutable)
- [const_cast](https://en.cppreference.com/w/cpp/language/const_cast)
- [constexpr](https://en.cppreference.com/w/cpp/language/constexpr)
- Standard clauses: `[dcl.type.cv]`, `[class.this]`, `[expr.const.cast]`,
  `[dcl.constexpr]`

## Summary

`const` is a compiler-enforced restriction on an access path, not a claim that
an object can never change. `mutable` is an explicit escape hatch for physical
state, `const_cast` is not a way to modify an originally const object, and
`const` says nothing by itself about thread safety or speed. Use it to express
read-only interfaces precisely, and keep the design contract about logical
state explicit in documentation and review.
