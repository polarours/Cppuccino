# `noexcept` and Move Operations

`noexcept` is not a performance hint attached to a function name. It is part
of the function's interface contract: if an exception tries to leave a
`noexcept` function, the program calls `std::terminate`. That contract is also
visible to type traits and generic algorithms, so it changes which operations
a container or wrapper is allowed to select.

## What `noexcept` promises

A `noexcept` function has a non-throwing exception specification. If an
exception exits through its boundary, `std::terminate` is invoked; the caller
does not get a chance to catch it. This is defined by `[except.spec]`.

The operator `noexcept(expr)` asks a compile-time question: is evaluating
`expr` known not to throw? It is different from declaring a function
`noexcept`:

```cpp
static_assert(noexcept(1 + 1));
```

The specification can be conditional. A template can mirror the capabilities
of its members:

```cpp
#include <type_traits>

template <class Member>
struct Wrapper {
    Wrapper() = default;

    Wrapper(Wrapper&&)
        noexcept(std::is_nothrow_move_constructible_v<Member>) = default;

    Wrapper& operator=(Wrapper&&)
        noexcept(std::is_nothrow_move_assignable_v<Member>) = default;

    Member value{};
};

static_assert(std::is_nothrow_move_constructible_v<Wrapper<int>>);
```

A defaulted move constructor already receives an exception specification
derived from its subobjects. The explicit conditional form is useful for
user-defined moves, or when the contract needs to be visible and checked. Do
not replace it with an unconditional `noexcept` simply because a container
looks faster that way.

## Why move operations care about the contract

During `std::vector` reallocation, the container must move or copy existing
elements into new storage. If an element move can throw, a naive move sequence
can leave the container with some elements already moved and no easy rollback.
Standard containers therefore use the **move-if-noexcept** policy in
reallocation-sensitive operations: prefer move when it is non-throwing (or
copy is unavailable), otherwise use copy when copying can preserve the strong
exception guarantee.

`std::move_if_noexcept(x)` exposes that policy directly:

```cpp
#include <utility>

template <class T>
void relocate(T& x) {
    T y(std::move_if_noexcept(x));
}
```

For an lvalue `x`, `std::move_if_noexcept(x)` returns:

- `T&&` when `std::is_nothrow_move_constructible_v<T>` is true, or when `T`
  is not copy-constructible;
- `const T&` otherwise, so a copy can be selected.

This is why `noexcept` on a move operation changes generic behavior. A type
with a potentially throwing move and an available copy may be copied during
`vector` growth; a type with a non-throwing move is eligible for the move path.
The exact implementation strategy is still an implementation detail, but the
trait and utility semantics are part of the language and library interface.

## When a move should be `noexcept`

A move constructor or move assignment should be marked `noexcept` only when its
entire implementation is non-throwing:

- pointer/handle stealing without allocation;
- moving members that are themselves nothrow-movable;
- operations whose failure is handled before the move contract begins.

Typical examples include `std::unique_ptr`, simple smart handles, and
aggregates of nothrow-movable members. A move that allocates memory, invokes a
fallible user callback, or delegates to a member with a throwing move is not
automatically non-throwing.

If a class has a user-declared move constructor, do not add `noexcept` as a
muscle-memory annotation. Check the members, or let a defaulted special member
derive its exception specification automatically. A declaration such as
`Node(Node&&) noexcept = default;` is safe only when every moved subobject is
known to be non-throwing; an unconditional annotation can turn an ordinary
exception into `std::terminate`.

Move construction and move assignment have different failure surfaces. Move
construction builds a new object from the source. Move assignment first has to
deal with the destination's existing state, which may involve destroying or
releasing resources. A type can legitimately be nothrow-move-constructible but
not nothrow-move-assignable. Check
`std::is_nothrow_move_constructible_v<T>` and
`std::is_nothrow_move_assignable_v<T>` separately.

## `std::move_if_noexcept` in practice

The trait used by `move_if_noexcept` is about construction from an rvalue, not
just about the spelling of a move constructor:

```cpp
#include <type_traits>
#include <utility>

struct Nothrow {
    Nothrow() = default;
    Nothrow(Nothrow&&) noexcept = default;
    Nothrow(const Nothrow&) = default;
};

struct Throwing {
    Throwing() = default;
    Throwing(Throwing&&) noexcept(false) = default;
    Throwing(const Throwing&) = default;
};

static_assert(std::is_nothrow_move_constructible_v<Nothrow>);
static_assert(!std::is_nothrow_move_constructible_v<Throwing>);
static_assert(std::is_rvalue_reference_v<
    decltype(std::move_if_noexcept(std::declval<Nothrow&>()))>);
static_assert(std::is_lvalue_reference_v<
    decltype(std::move_if_noexcept(std::declval<Throwing&>()))>);
```

`std::is_nothrow_move_constructible_v<T>` asks whether `T` can be constructed
from `T&&` without throwing. If a type has no separate move constructor, an
available copy constructor may satisfy that construction expression, so read
the trait as a property of the expression rather than as proof that a
particular constructor was selected.

## Exception safety and moved-from state

`noexcept` move operations are useful because they make the strong exception
guarantee easier to enforce in generic code. They do not make ownership
automatic. A moved-from object must still be destructible and assignable as
required by its type's contract; its value is valid but unspecified unless the
type documents a stronger guarantee.

A move operation should transfer ownership exactly once and leave the source
in a state from which destruction is safe. If a member move could throw after
partial ownership transfer, a `noexcept` annotation does not repair the design;
the operation needs a different ownership strategy or must honestly remain
potentially throwing.

Rule of Zero is often the best starting point: if ownership is held by
standard members such as `std::unique_ptr` and `std::vector`, defaulted special
members propagate the right move/copy behavior and exception specifications.
Write custom special members only when the class has a real resource protocol
that the standard members cannot express.

## Testing and review

Do not test `noexcept` only by reading the source. Test both the compile-time
contract and the runtime state:

- compile-time assertions for the traits a generic component requires;
- tests that a moved-from object can be destroyed and reassigned;
- container-growth tests under allocation and exception pressure;
- sanitizer runs for leaks and lifetime errors;
- a deliberate throwing-move test to verify fallback or documented failure.

A `noexcept` declaration is an API promise. If a member changes from a
nothrow-movable type to a potentially throwing one, the trait and possibly the
container strategy change. Treat that as an interface review event, not a
local refactoring detail.

## References

- [noexcept specifier](https://en.cppreference.com/w/cpp/language/noexcept_spec)
- [noexcept operator](https://en.cppreference.com/w/cpp/language/noexcept)
- [std::move_if_noexcept](https://en.cppreference.com/w/cpp/utility/move_if_noexcept)
- [std::is_nothrow_move_constructible](https://en.cppreference.com/w/cpp/types/is_move_constructible)
- [std::vector](https://en.cppreference.com/w/cpp/container/vector)
- Standard clauses: `[except.spec]`, `[class.copy.ctor]`,
  `[class.copy.assign]`, `[utility.move_if_noexcept]`, `[vector.modifiers]`,
  `[res.on.exception.handling]`
- Runnable example: [noexcept-move.cpp](../../examples/noexcept-move.cpp)

## Summary

`noexcept` is a contract, not a decoration. Mark a move only after checking
its whole path, prefer defaulted special members with compiler-derived
specifications, inspect move construction and move assignment separately, and
remember that moved-from objects are valid but unspecified. `std::move_if_noexcept`
and the standard container policies explain why this contract matters beyond
micro-optimization.
