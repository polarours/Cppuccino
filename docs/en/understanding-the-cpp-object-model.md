# Understanding the C++ Object Model

The C++ object model is the set of rules for an object's representation,
storage duration, lifetime, dynamic type, and the operations that are valid on
it. It is a language-level contract, not a portable picture of bytes. The
standard does not require a particular vtable layout, a particular vptr
offset, or a particular member order. Those details belong to an ABI.

## What the standard guarantees

An object occupies a region of storage and has a size, an alignment, a
storage duration, and a lifetime. The standard defines when the lifetime
begins and ends, which operations are valid during that lifetime, and when an
operation is undefined behavior. It also defines when two types are
standard-layout or trivially copyable, which is the limit of what portable
low-level code may assume.

For polymorphic types, the standard defines virtual dispatch and the rules
for construction and destruction. It does not say that the compiler must use
a vtable, although most C++ ABIs do. A useful rule is therefore:

> Learn the observable behavior and the lifetime rules. Treat vtable and
> object-layout diagrams as implementation notes, never as portable code.

Relevant rules include `[basic.types]`, `[basic.compound]`,
`[class.virtual]`, `[class.dtor]`, `[class.cdtor]`, `[class.copy.ctor]`, and
`[expr.delete]`.

## Size, alignment, and layout

`sizeof(T)` is the number of bytes in an object of type `T`; `alignof(T)` is
the alignment required for an object of that type. An implementation may add
padding between members and at the end of an object, so a source-level list
of members is not a wire format.

```cpp
#include <iostream>

struct Point {
    int x;
    int y;
};

int main() {
    std::cout << sizeof(Point) << ' ' << alignof(Point) << '\n';
}
```

On the x86-64 GCC toolchain used for this note, this prints `8 4`. Do not make
that output part of a protocol: another ABI, compiler, or `int` width can
produce a different result. Use `static_assert` only for properties the
standard actually guarantees, and use `offsetof` only with standard-layout
types. If bytes must cross a process or language boundary, define a
fixed-width schema instead of copying the object representation.

## Dynamic dispatch and the vtable model

A virtual function is selected using the dynamic type of the object, not only
the static type of the expression. The following example has a virtual
destructor as well as a virtual query, so deleting the object through the base
pointer is valid.

```cpp
#include <iostream>

class Shape {
public:
    virtual ~Shape() = default;
    virtual double area() const { return 0.0; }
    virtual const char* name() const { return "Shape"; }
};

class Circle : public Shape {
public:
    explicit Circle(double radius) : radius_(radius) {}

    double area() const override {
        return 3.14159 * radius_ * radius_;
    }

    const char* name() const override { return "Circle"; }

private:
    double radius_;
};

int main() {
    Shape* shape = new Circle(2.0);
    std::cout << shape->name() << ' ' << shape->area() << '\n';
    delete shape;  // safe: Shape has a virtual destructor
}
```

The call `shape->name()` uses the dynamic type `Circle`, so it prints
`Circle`. A common ABI implementation stores a vtable pointer in each
polymorphic object and loads a function pointer from the vtable. That is a
useful mental model for reading assembly, but it is not required by the
standard. Multiple inheritance can also require pointer adjustment when a
derived pointer is converted to a base pointer; do not assume that every base
subobject has the same address as the complete object.

## Object slicing

Copying a derived object into a base-class object keeps only the base
subobject. The derived data members and the derived dynamic type are lost.
This is called object slicing.

```cpp
#include <iostream>
#include <memory>
#include <vector>

struct Animal {
    virtual ~Animal() = default;
    virtual const char* sound() const { return "..."; }
};

struct Dog : Animal {
    const char* sound() const override { return "woof"; }
};

int main() {
    Dog dog;
    Animal sliced = dog;              // slices: the Dog part is lost
    std::vector<Animal> values;
    values.push_back(dog);            // slices again
    std::vector<std::unique_ptr<Animal>> objects;
    objects.push_back(std::make_unique<Dog>());

    std::cout << sliced.sound() << ' '
              << values[0].sound() << ' '
              << objects[0]->sound() << '\n';
}
```

`Animal sliced = dog;` calls a copy constructor whose result has type
`Animal`; the `Dog` subobject is not stored. Calling `sound()` on `sliced`
therefore produces the base behavior. A `std::vector<Animal>` has the same
problem because its elements are `Animal` objects. Store
`std::unique_ptr<Animal>` or `Animal&` when polymorphism is required.

If `Animal::sound()` were pure virtual, `Animal` would be abstract and
`Animal sliced = dog;` would be ill-formed. That is useful compile-time
protection, but it does not make by-value polymorphism possible; the design
still needs an indirect owner or reference. Also remember that a vector of
references is not legal; use `std::reference_wrapper` only when the referenced
objects are guaranteed to outlive the vector.

A runnable version of these examples is available in
[virtual-dispatch-and-slicing.cpp](../../examples/virtual-dispatch-and-slicing.cpp).

## Lifetime, deletion, and virtual destructors

Deleting a derived object through a base pointer is defined only when the base
class has a virtual destructor (or the selected deallocation function is
suitable). Without one, `[expr.delete]` makes the behavior undefined, even if
a particular compiler happens to call the derived destructor.

```cpp
#include <iostream>

struct Base {
    virtual ~Base() = default;
};

struct Derived : Base {
    ~Derived() override {
        std::cout << "Derived destroyed\n";
    }
};

int main() {
    Base* object = new Derived;
    delete object;
}
```

This is the invalid version; do not run it as a reproducible experiment,
because its result is not defined.

```cpp
struct BadBase {
    ~BadBase() = default;
};

struct BadDerived : BadBase {
    int* data = new int[8];
    ~BadDerived() { delete[] data; }
};

void bad_delete() {
    BadBase* object = new BadDerived;
    delete object;  // undefined behavior: BadBase has no virtual destructor
}
```

### Virtual calls during construction and destruction

During construction and destruction, a virtual call dispatches to the class
whose constructor or destructor is currently running, not to a more-derived
class. This follows `[class.cdtor]` and explains why a base constructor cannot
use a virtual function to observe derived state.

```cpp
#include <iostream>

struct Base {
    Base() { who(); }
    virtual ~Base() { who(); }
    virtual void who() const { std::cout << "Base\n"; }
};

struct Derived : Base {
    Derived() { who(); }
    void who() const override { std::cout << "Derived\n"; }
};

int main() {
    Derived object;
}
```

The output is `Base`, then `Derived`, then `Base`. The base constructor runs
before the derived members exist; the base destructor runs after the derived
destructor has completed. Do not call a virtual function from a constructor or
destructor as a way to customize initialization or cleanup for a derived
class.

## Performance and ABI boundaries

Virtual dispatch has a cost only when the compiler cannot remove it. A
compiler may devirtualize a call when the dynamic type is known, when the
function is `final`, or through whole-program optimization; it may inline the
result. Do not repeat the claim that a virtual call can never be inlined.
Measure the actual hot loop before changing a design for performance.

Alternatives have different contracts. CRTP resolves a call at compile time
and has no runtime dispatch, but it is not a runtime-polymorphic interface.
`std::variant` stores one of a closed set of values and uses value semantics,
but adding a new alternative changes the type and may require updating every
visitor. A virtual interface is still appropriate when the set of
implementations is open or when the caller only has a base pointer.

At an ABI boundary, do not serialize raw object bytes, do not assume that a
vptr exists, and do not expose C++ class layout through a C header. Use a
stable schema with fixed-width fields, an explicit error model, and an
ownership contract. `std::is_standard_layout` and
`std::is_trivially_copyable` can guard specific low-level operations, but they
do not turn an arbitrary C++ object into a stable wire format.

## Review checklist and references

- [ ] Does the code rely on a vptr, vtable layout, or a particular member
      offset?
- [ ] Is a polymorphic base destroyed through a pointer or `unique_ptr` with
      a virtual destructor?
- [ ] Are derived objects stored by value in a base-class container?
- [ ] Does a constructor or destructor call a virtual function expecting
      derived behavior?
- [ ] Is raw object memory being copied or serialized across an ABI boundary?
- [ ] Is a virtual-call performance claim based on measurement rather than
      assumption?

References:

- [C++ object model](https://en.cppreference.com/w/cpp/language/object)
- [Virtual functions](https://en.cppreference.com/w/cpp/language/virtual)
- [Copy constructors and object slicing](https://en.cppreference.com/w/cpp/language/copy_constructor)
- [Destructors](https://en.cppreference.com/w/cpp/language/destructor)
- [delete-expression](https://en.cppreference.com/w/cpp/language/delete)
- Standard clauses: `[basic.types]`, `[basic.compound]`, `[class.virtual]`,
  `[class.dtor]`, `[class.cdtor]`, `[class.copy.ctor]`, `[expr.delete]`

## Summary

The object model is a contract about size, alignment, lifetime, dynamic type,
and valid operations. Vtables are a common implementation technique, not a
language guarantee. Keep polymorphic ownership indirect, give polymorphic
bases virtual destructors, avoid slicing, and never treat an object's bytes as
a portable format.
