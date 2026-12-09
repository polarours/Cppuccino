# Rvalue References

## What is an Rvalue Reference?

An rvalue reference (`T&&`) binds to rvalues: prvalues such as `42` and `x + 1`,
and xvalues such as the result of `std::move(x)`. It is not synonymous with
“temporary”: an xvalue can still refer to a named, live object.

```cpp
#include <utility>

int x = 42;
int&& rref = 42;      // OK: 42 is a prvalue
int&& rref2 = x + 1;  // OK: x + 1 produces a prvalue

// int&& bad = x;      // ERROR: x is an lvalue
int&& xvalue = std::move(x); // xvalue: still refers to x
```

## Key Properties

### 1. Binding Rules

Rvalue references bind to rvalues only (with special rules for forwarding references):

```cpp
int x = 10;
// int&& r1 = x;      // ERROR: x is an lvalue
int&& r2 = 42;        // OK: 42 is an rvalue
int&& r3 = x + 1;     // OK: temporary result

// Exception: forwarding references
template <typename T>
void wrapper(T&& arg);  // Can bind to both lvalues and rvalues
```

### 2. Enables Move Semantics

Rvalue references allow stealing resources from temporaries:

```cpp
#include <cstddef>

class Buffer {
    int* data_ = nullptr;
    std::size_t size_ = 0;
public:
    Buffer() = default;

    Buffer(Buffer&& other) noexcept
        : data_(other.data_), size_(other.size_) {
        other.data_ = nullptr;
        other.size_ = 0;
    }

    Buffer(const Buffer&) = delete;
    Buffer& operator=(const Buffer&) = delete;
    ~Buffer() { delete[] data_; }
};
```

### 3. Lifetime Extension

A temporary bound directly to an rvalue reference has its lifetime extended to
the reference's scope:

```cpp
{
    int&& ref = 42;  // temporary lives until the end of this scope
    // ref is valid here
}
```

This is direct binding, not a general guarantee. A reference returned from a
function does not extend the temporary that lived inside the callee.

## Move Semantics

### The Problem

Before C++11, returning a large named local could not rely on move construction.
Copy elision was permitted but not guaranteed, so a copy remained possible:

```cpp
std::vector<int> createVector() {
    std::vector<int> result(1000);
    // ... fill result
    return result;  // possible copy before move semantics
}
```

### The Solution

Move semantics allow transferring resources instead of copying:

```cpp
std::vector<int> createVector() {
    std::vector<int> result(1000);
    // ... fill result
    return result;  // Move (or NRVO) instead of copy
}
```

C++17 guarantees elision when returning a prvalue. NRVO for a named local is
still an optimization, not a guarantee; if it does not happen, the return uses
move construction when available.

### std::move

`std::move` doesn't move anything — it casts an lvalue to an xvalue, which is an
rvalue expression:

```cpp
#include <utility>

int x = 42;
int&& rref = std::move(x);  // x is now treated as movable
```

## Common Use Cases

### Move Constructor

Transfer resources from one object to another:

```cpp
class SmartBuffer {
    int* data_;
    size_t size_;
public:
    SmartBuffer(SmartBuffer&& other) noexcept
        : data_(other.data_), size_(other.size_) {
        other.data_ = nullptr;
        other.size_ = 0;
    }
};
```

### Move Assignment Operator

```cpp
SmartBuffer& operator=(SmartBuffer&& other) noexcept {
    if (this != &other) {
        delete[] data_;
        data_ = other.data_;
        size_ = other.size_;
        other.data_ = nullptr;
        other.size_ = 0;
    }
    return *this;
}
```

### Perfect Forwarding

Preserve the value category of arguments:

```cpp
template <typename T>
void wrapper(T&& arg) {
    // Forward arg maintaining its value category
    target(std::forward<T>(arg));
}
```

## Pitfalls

### Using Moved-From Objects

After moving, the source object is in a valid but unspecified state:

```cpp
std::string s = "hello";
std::string moved = std::move(s);
// s is valid but unspecified; do not rely on its value
```

### Moving from const Objects

`std::move` on a const object produces a const rvalue reference, which falls back to copying:

```cpp
const std::string s = "hello";
std::string target = std::move(s);  // Copies, not moves!
```

### Moving Fundamental Types

Moving integers, pointers, etc. has no benefit:

```cpp
int x = 42;
int y = std::move(x);  // Same as copy
```

## Rvalue Reference vs Lvalue Reference

| Feature | Lvalue Reference (`T&`) | Rvalue Reference (`T&&`) |
|---------|------------------------|--------------------------|
| Binds to | lvalues | rvalues (prvalues and xvalues) |
| Rebinding | Not allowed | Not allowed |
| Primary use | Function parameters | Move semantics |
| Syntax | `T& ref = obj;` | `T&& ref = temp;` |

## Standard references

- `[basic.lval]` — value categories
- `[dcl.ref]` — reference types
- `[class.temporary]` — temporary objects and lifetime extension
- `[class.copy.ctor]` — copy and move constructors
- `[class.copy.assign]` — copy and move assignment
- `[temp.deduct.call]` — template deduction and forwarding references
- [cppreference: rvalue references](https://en.cppreference.com/w/cpp/language/reference#Rvalue_references)
- [cppreference: move constructor](https://en.cppreference.com/w/cpp/language/move_constructor)

## Example

A runnable version of this topic:

- [lvalue-rvalue-references.cpp](../../examples/lvalue-rvalue-references.cpp)

## Summary

- Rvalue references bind to rvalues (`prvalue`/`xvalue`), not only temporaries
- They enable move semantics for efficient resource transfer
- `std::move` casts an lvalue to an xvalue, enabling moves
- `noexcept` on move operations helps containers choose moves during reallocation
- Moved-from objects are valid but unspecified
