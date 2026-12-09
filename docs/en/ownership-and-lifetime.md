# Ownership and Lifetime

## 1. What is a Lifetime?

In C++, an object is not considered "alive" simply because it exists in memory. A lifetime describes the period during which an object of a given type exists at a storage location and may be used as that type. The rules are in `[basic.life]`.

For a class type, the lifetime begins when initialization (construction) is complete and ends when the destructor call starts. For a scalar or trivial type, it begins when storage with the right alignment and size is obtained and initialization, if any, is complete; it ends when the storage is reused or released. The two cases look similar in everyday code, but they are not the same rule.

This distinction explains why "the memory is still there" is not the same as "the object is still alive". It also explains why a pointer can retain its numeric address after the object it named has ceased to exist.

| Concept | Question it answers | Example |
|---|---|---|
| Scope | Where is the name visible? | `x` is visible from its declaration to the end of the block |
| Lifetime | When may the object be used as its type? | From construction/initialization to destruction/storage reuse |
| Storage duration | When is storage allocated and released? | automatic, static, thread, dynamic |

### Lifetime is not Scope, but Often Determined by Scope

Scope describes the range in which names (variable names, function names, etc.) are visible in the code, while lifetime describes the period during which an object is "alive" in memory. The two are related but not identical.

Let's first look at a simple example:

```cpp
void foo() {
    int x = 42; // x's lifetime begins here
    // use x
} // x's lifetime ends here
```

In this example, variable `x`'s lifetime is the same as its scope: from declaration to function end.

This is the most common case in C++, but not the only case.

```cpp
int* createInteger() {
    int localVar = 1024; // localVar's lifetime is limited to this function
    return &localVar;    // Error! Returning the address of a local variable
}
```

In this example, `localVar`'s lifetime ends when the function returns. Although its memory address may still exist, the object itself is no longer valid. Returning that address directly leads to a **dangling pointer** problem.

### Construction and Destruction Define the Boundaries of Object Existence

For a class object, lifetime is tied to construction and destruction. For a scalar object, initialization and storage release play the same role. In both cases, the important point is that lifetime is a language-level property, not a property of the bytes in memory.

For a class type, the relevant events are:

- When the constructor completes
- When the destructor call begins

```cpp
class MyClass {
public:
    MyClass() { /* construction logic */ }
    ~MyClass() { /* destruction logic */ }
};

void example() {
    MyClass obj; // obj's lifetime begins here
    // use obj
} // obj's lifetime ends here, destructor is called
```

In this example, `obj`'s lifetime begins when it's created and ends when it leaves scope, with the destructor being called at the end of the lifetime.

After the lifetime ends:
- Memory may still be retained, but the object is no longer legal
- The pointer value may still point to the original address
- But the object is no longer a valid object instance

This is one of the most important rules in C++:

> After an object's lifetime ends, using the storage as an object of that type is undefined behavior. Limited operations on the storage itself, such as obtaining its address, are allowed; accessing it as the old object is not.

The exact boundary matters when storage is reused. A placement-`new` object can start a new lifetime in the same storage; code that still holds a pointer to the old object may then need `std::launder` before using the pointer as the new object. This is an advanced case, but it shows why "same address" and "same object" are different claims.

## 2. Who Determines Lifetime?

In C++, a lifetime does not happen by accident, but it is not always controlled by an explicit line of code either. Storage duration and initialization rules decide when an object begins and ends; the programmer controls those rules through scope, allocation, and ownership design.

For an automatic variable, scope is the main control. For a dynamic object, an allocation and a matching deallocation are required. For a static object, the program's startup and shutdown sequence controls the object. The design question is not "who magically keeps it alive", but "which rule or owner is responsible for ending it".

### Lifetime is Not Determined by the Object Itself

An object doesn't "born itself" or "die itself." The beginning and ending of lifetime are always controlled by the code that created it.

```cpp
void example() {
    int x = 1024;
}
```

In this example:
- `x`'s lifetime begins when execution reaches the declaration statement
- `x`'s lifetime ends when leaving scope

Determining all of this is not `x` itself, but the scope rules.

### Different Storage Durations Have Different Lifetime Rules

- **Automatic storage duration** ("stack objects" in everyday speech): lifetime is tied to the block; destruction is automatic when control leaves the block.
- **Dynamic storage duration** ("heap objects"): storage is obtained by an allocation function and released by a deallocation function; destruction is explicit or managed by an owner such as `std::unique_ptr`.
- **Static storage duration**: includes namespace-scope objects, static data members, and function-local `static` objects; destruction happens during program termination, not necessarily "at the same time" as program start.
- **Thread storage duration**: `thread_local` objects have one instance per thread and are destroyed when that thread exits.

The standard's storage-duration rules are in `[basic.stc]`.

### "Owner" is a Design Role, Not a Language Keyword

The C++ standard does not define an "owner". Ownership is a design convention that answers: which entity is responsible for ending a dynamic object's lifetime? It is useful precisely because the language does not track that responsibility for a raw pointer.

| Situation | Who ends the lifetime? | Is there an owner object? |
|---|---|---|
| Automatic object | the enclosing scope | no separate owner |
| `std::unique_ptr<T>` | the `unique_ptr` (or its deleter) | yes, one owner |
| `std::shared_ptr<T>` | the last `shared_ptr` in the shared group | yes, shared ownership |
| `std::weak_ptr<T>` | nobody; it only observes | no ownership |
| Namespace-scope static | program termination | no owner object |
| Raw `T*` from `new` | some code must call `delete` | not encoded in the type |

This table is the practical bridge between lifetime and ownership: ownership is how we make dynamic lifetime deterministic in a program, not a fourth kind of lifetime in the standard.

#### Stack Objects: Lifetime Determined by Scope

```cpp
void foo() {
    MyClass obj;
    // obj is a valid object here
}
// Leaving scope, obj's destructor is called, lifetime ends
```

In this case:
- Lifetime is deterministic
- Destruction timing is predictable
- No explicit management needed

This is why `RAII` naturally fits stack objects.

> Strictly speaking, the term "stack object" does not exist in the C++ standard. A more accurate term is **Automatic Storage Duration object**, whose lifetime is automatically managed by entering and exiting scopes. Most implementations allocate them on the call stack, so in engineering practice, they are habitually called "stack objects."

#### Dynamic Objects: Lifetime Requires an Owner

Once an object is allocated with a `new` expression, storage duration is dynamic: the allocation obtains storage and constructs the object, and a matching `delete` expression calls the destructor and releases the storage.

```cpp
MyClass* ptr = new MyClass();
// ...
delete ptr;
// Using smart pointers (such as std::unique_ptr or std::shared_ptr) can automatically manage dynamic object lifetimes, avoiding the problems we will discuss next—memory leaks and double frees.
```

Here:
- The object's lifetime begins when the `new` expression completes construction
- The destructor call begins when `delete` evaluates its operand
- The storage is released after destruction
- An owner must decide when the object is no longer needed

If `delete` never runs, the object is not destroyed and its storage is not reclaimed during the program's lifetime. At process exit the operating system reclaims the pages, but the destructor does not run; this is still a leak in a long-running program.

If `delete` runs twice on the same allocation, the behavior is undefined. After the first `delete`, the pointer's value is an invalid pointer value; do not dereference it, pass it to `delete`, or treat it as a live object.

> For dynamic objects, lifetime is no longer implicitly determined by scope. The design question is "who is responsible for ending it?"

#### Static Objects: Lifetime is Tied to the Program, With Important Exceptions

Static storage duration includes namespace-scope objects, static data members, and function-local `static` objects.

A simple example:

```cpp
static MyClass staticObj; // This is a static object
```

The details depend on which kind of static object it is:

- A namespace-scope object is initialized before `main` or before the first odr-use, depending on the initialization form; it is destroyed during program termination.
- A function-local `static` object is initialized the first time control passes through its declaration (thread-safe since C++11); it is destroyed at program termination, not at the end of the function call.
- Destruction order across translation units is not fully controllable. A static object must not depend on another static object from a different translation unit still being alive.

None of these objects has an "owner object" in the sense of `unique_ptr`; their lifetime is a property of the program.

## 3. Deep Understanding of Lifetime

In the previous sections, we learned that lifetime spans construction/initialization to destruction/storage reuse, and that storage duration changes the rules. But if we stop here, lifetime remains just a "language mechanism". The important engineering question is:

> Why is lifetime almost always tied to resource safety?

Part of the answer is **ownership**, but ownership is a design technique, not a language rule.

### Lifetime is Not an Isolated Concept

In C++, lifetime is determined by the standard's object model. Ownership is the engineering layer on top: it makes the end of a dynamic object's lifetime predictable and reviewable.

> For dynamic objects, an owner is the entity responsible for calling `delete` (directly or through a deleter). The standard does not track this responsibility; the type system does only when you use an ownership type such as `std::unique_ptr`.

This distinction matters:

- An automatic object does not need an "owner"; the scope ends its lifetime.
- A static object does not need an "owner"; program termination ends its lifetime.
- A dynamic object does need a policy for who ends it, because a raw pointer does not encode that policy.
- An observer (`T*`, `T&`, `weak_ptr`) must not be confused with an owner.

When we re-examine the storage categories from this perspective:

- Automatic objects: scope controls lifetime; no separate owner object.
- Dynamic objects: an owner or RAII wrapper should control lifetime; `unique_ptr` for exclusive ownership, `shared_ptr` for genuinely shared ownership.
- Static objects: program duration controls lifetime; initialization and destruction order are the real hazards.

## 4. Ownership Can Lead to Lifetime Errors

In actual engineering, the vast majority of lifetime errors are not "syntax errors," but:

> The user of an object is not equal to the owner of the object.

### Dangling Pointer

A dangling pointer occurs precisely because the user of an object still attempts to access the object after its lifetime has ended.

```cpp
int* createInteger() {
    int localVar = 1024; // localVar's lifetime is limited to this function
    return &localVar;    // Error! Returning the address of a local variable
}
```

The root of the problem is not "returning a local variable address," but:
- The caller of `createInteger` function attempts to use an object it doesn't own.
- `localVar`'s owner is the `createInteger` function. Once the function returns, `localVar`'s lifetime ends, and the caller accessing it again is undefined behavior.

When ownership ends while the user still exists, dangling pointers are inevitable.

### Double Free

Double free occurs precisely because object ownership is held by multiple entities simultaneously, causing the same object to be freed multiple times.

```cpp
int* ptr = new int(42);
delete ptr; // First free
delete ptr; // Error! Second free, undefined behavior
// If multiple pointers point to the same object, ensure only one pointer is responsible for freeing
```

The root of the problem lies in:
- `ptr`'s ownership has no clear attribution, causing the same object to be freed by multiple entities.
- After the first `delete`, `ptr` is an invalid pointer value. The second `delete` operates on an object whose lifetime has already ended, which is undefined behavior.
- The fix is not "remember not to delete twice"; it is to encode unique ownership in the type, normally with `std::unique_ptr`.

When ownership is unclear and multiple entities attempt to manage the same object, double frees are inevitable.

### Memory Leak

A memory leak occurs when the program loses the last way to reach a dynamic object and never releases its storage.

```cpp
int* ptr = new int(42);
// Forgot to delete ptr, causing a memory leak
```

Why must we `delete`?

Because:
- The `new` expression created an object with dynamic storage duration; no scope will destroy it automatically.
- If no owner calls `delete`, the destructor does not run and the storage is not reclaimed while the program runs.
- At process exit the operating system reclaims the memory, but that is not a substitute for deterministic cleanup: file handles, locks, and other resources may still be left in an inconsistent state.

When ownership is unclear and the object is not explicitly released, leaks become likely. `std::unique_ptr` and other RAII wrappers make the release automatic on every normal exit path.

### Common Modern Solutions

The problems we mentioned above, including dangling pointers, double frees, and memory leaks, are all caused by improper ownership management. Modern C++ provides various tools to help us better manage ownership, thereby avoiding lifetime errors.

We can use:
- `std::unique_ptr`: exclusive ownership; the object is destroyed when the owner goes away, preventing double frees and leaks on normal paths.
- `std::shared_ptr`: shared ownership; the object is destroyed when the last `shared_ptr` in the group goes away.
- `std::weak_ptr`: non-owning observation of a `shared_ptr` group; `lock()` returns a `shared_ptr` or an empty one. It does not keep the object alive, and it does not make a separate raw pointer safe.
- `RAII`: bind a resource to an object's lifetime so that scope exit performs cleanup.

Two warnings that are easy to miss:

- A `shared_ptr` cycle keeps the object alive forever, because each `shared_ptr` counts the other. Break the cycle with `weak_ptr` where the relationship is not ownership.
- `weak_ptr::lock()` only tells you that the object was alive at the moment of the call. If another thread drops the last `shared_ptr` immediately afterwards, the returned `shared_ptr` is what keeps the object alive for your use; a raw pointer obtained earlier is still unprotected.

> For more specific code and the rules in full, see [ownership-starts-here.md](ownership-starts-here.md) and the [ownership-and-lifetime.cpp](../../examples/ownership-and-lifetime.cpp) example.

## Example

A runnable version of this topic:

- [ownership-and-lifetime.cpp](../../examples/ownership-and-lifetime.cpp)
- [smart-pointers-ownership.cpp](../../examples/smart-pointers-ownership.cpp)


## 5. Summary

- Lifetime is the interval in which an object of its type exists at a storage location; it is not the same as scope or "memory still being present".
- Storage duration sets the default rules: automatic, dynamic, static, thread.
- For dynamic objects, an ownership policy decides who ends the lifetime; the standard does not track that policy for a raw pointer.
- Dangling pointers, double frees, and leaks are different failures: use after lifetime, two releases, and no release.
- Use `unique_ptr` for exclusive ownership, `shared_ptr` for genuinely shared ownership, and `weak_ptr` only for non-owning observation.

## Review checklist

- Is this an automatic, dynamic, static, or thread-local object?
- For a dynamic object, which type or owner is responsible for releasing it?
- Is the pointer still valid after the object's lifetime ends?
- Does a `shared_ptr` graph contain a cycle?
- Is a function-local `static` initialized on first use, and does its destruction order matter?
- Does a placement-`new` object require `std::launder` at the old pointer?

## Standard references

- `[basic.life]` — object lifetime, storage reuse, and the limits of pointer use
- `[basic.stc]` — storage duration (automatic, static, thread, dynamic)
- `[expr.new]` — allocation and construction
- `[expr.delete]` — destruction and deallocation
- `[util.smartptr.weak]` — `weak_ptr` observation and `lock()`
- [cppreference: object lifetime](https://en.cppreference.com/w/cpp/language/lifetime)
- [cppreference: storage duration](https://en.cppreference.com/w/cpp/language/storage_duration)

## See Also

- **Related docs:** [RAII and Exception Safety](raii-and-exception-safety.md), [The True Semantics of `const`](the-true-semantics-of-const.md), [Lvalue and Rvalue References](lvalue-and-rvalue-references.md)
- **Pitfalls:** [Dangling Pointer](../../pitfalls/en/dangling-pointer.md), [Use After Move](../../pitfalls/en/use-after-move.md), [Returning Reference to Local Object](../../pitfalls/en/returning-reference-to-local-object.md), [Object Lifetime and Destruction Order](../../pitfalls/en/object-lifetime-and-destruction-order-pitfalls.md)
- **Examples:** [ownership-and-lifetime.cpp](../../examples/ownership-and-lifetime.cpp), [smart-pointer-unique.cpp](../../examples/smart-pointer-unique.cpp), [smart-pointer-shared.cpp](../../examples/smart-pointer-shared.cpp)
