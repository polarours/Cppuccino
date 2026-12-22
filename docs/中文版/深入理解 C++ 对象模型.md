# 深入理解 C++ 对象模型

C++ 对象模型规定的是：一个对象在表示、存储期、生命周期、动态类型以及可执行操作方面必须满足哪些规则。它是一套语言层面的约定，而不是一张可以跨平台照搬的字节布局图。标准并不要求某个特定的 vtable 布局、某个固定的 vptr 偏移，也不要求成员按某种顺序排列。这些细节属于 ABI。

## 标准到底保证了什么

对象占据一段存储区域，具有大小、对齐、存储期和生命周期。标准规定生命周期从何时开始、在何时结束、生命周期内哪些操作合法，以及哪些操作会导致未定义行为。标准还定义了类型何时满足 standard-layout 或 trivially copyable，这决定了可移植底层代码能够假设的边界。

对于多态类型，标准定义了虚函数分派，以及构造和析构期间的规则。标准并不要求编译器必须使用 vtable，尽管大多数 C++ ABI 都这样做。因此可以记住一个原则：

> 学习可以观察到的行为和生命周期规则。把 vtable、对象布局图当作实现说明，而不是可移植代码的依据。

相关条款包括 `[basic.types]`、`[basic.compound]`、`[class.virtual]`、`[class.dtor]`、`[class.cdtor]`、`[class.copy.ctor]` 和 `[expr.delete]`。

## 大小、对齐与布局

`sizeof(T)` 是类型 `T` 的对象占用的字节数；`alignof(T)` 是该类型对象所需的对齐。实现可以在成员之间以及对象末尾插入填充，因此源码中的成员列表不是一种线格式（wire format）。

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

在本文使用的 x86-64 GCC 工具链上，这段程序输出 `8 4`。不要把该输出写进协议：不同的 ABI、编译器或 `int` 宽度都可能得到不同结果。`static_assert` 只应断言标准确实保证的性质；`offsetof` 只应用于 standard-layout 类型。如果字节需要跨进程或跨语言传递，应定义固定宽度的 schema，而不是直接拷贝对象表示。

## 动态分派与 vtable 模型

虚函数根据对象的动态类型选择实现，而不只取决于表达式的静态类型。下面的例子同时提供了虚析构函数和虚查询函数，因此通过基类指针删除对象是合法的。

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

调用 `shape->name()` 时使用的是动态类型 `Circle`，因此输出 `Circle`。一种常见的 ABI 实现是在每个多态对象中放置 vtable 指针，再从 vtable 中加载函数指针。这是阅读汇编时有用的心智模型，但标准并未强制要求。多重继承还可能在派生类指针转换为基类指针时调整地址；不要假设每个基类子对象都与完整对象拥有相同地址。

## 对象切片

把派生类对象拷贝为基类对象时，只会保留基类子对象。派生类新增的数据成员和派生类型都会丢失，这被称为对象切片（object slicing）。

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

`Animal sliced = dog;` 调用的是构造结果为 `Animal` 的拷贝构造函数，`Dog` 子对象根本不会被保存。因此对 `sliced` 调用 `sound()` 只能得到基类行为。`std::vector<Animal>` 存在同样的问题，因为它的元素本身就是 `Animal` 对象。需要多态时，应存储 `std::unique_ptr<Animal>` 或 `Animal&`。

如果 `Animal::sound()` 是纯虚函数，`Animal` 就是抽象类，`Animal sliced = dog;` 会直接编译失败。这是有用的编译期保护，但并不能让按值多态变得可行；设计仍然需要间接所有权或引用。另外，不能创建“引用向量”；只有在被引用对象确定比向量活得更久时，才可以使用 `std::reference_wrapper`。

这些例子的可运行版本见
[virtual-dispatch-and-slicing.cpp](../../examples/virtual-dispatch-and-slicing.cpp)。

## 生命周期、删除与虚析构函数

只有当基类具有虚析构函数（或者选中的释放函数满足相应条件）时，通过基类指针删除派生类对象才是有定义的。没有虚析构函数时，`[expr.delete]` 规定行为未定义；即使某个编译器碰巧调用了派生类析构函数，也不能依赖它。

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

下面是错误版本；不要把它当作可复现实验来运行，因为它的结果没有定义。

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

### 构造和析构期间的虚函数调用

在构造和析构期间，虚函数调用分派到“当前正在执行构造或析构的那个类”，而不是更派生的类。这是 `[class.cdtor]` 的规则，也解释了为什么基类构造函数不能通过虚函数观察派生类状态。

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

输出依次是 `Base`、`Derived`、`Base`。基类构造函数在派生类成员存在之前运行；基类析构函数在派生类析构函数完成之后运行。因此，不要通过在构造函数或析构函数中调用虚函数来定制派生类的初始化或清理行为。

## 性能与 ABI 边界

只有当编译器无法消除虚函数调用时，虚分派才会产生开销。当动态类型已知、函数是 `final`，或者使用全程序优化时，编译器可能进行去虚化（devirtualization），甚至内联调用。不要笼统地说“虚函数永远无法内联”。在为了性能改变设计之前，先测量真实的热点循环。

不同替代方案的约定也不同。CRTP 在编译期解析调用，没有运行时分派，但它不是运行时的多态接口。`std::variant` 保存一个封闭集合中的值，使用值语义，但增加新分支会改变类型，并可能要求更新所有访问者。当实现集合是开放的，或者调用方只持有基类指针时，虚接口仍然合适。

在 ABI 边界上，不要直接序列化对象原始字节，不要假设 vptr 存在，也不要通过 C 头文件暴露 C++ 类布局。应使用固定宽度字段的稳定 schema、明确的错误模型和所有权约定。`std::is_standard_layout` 和 `std::is_trivially_copyable` 可以保护某些特定的底层操作，但它们不能把任意 C++ 对象变成稳定的线格式。

## 检查清单与参考资料

- [ ] 代码是否依赖 vptr、vtable 布局或某个特定成员偏移？
- [ ] 多态基类是否通过指针或 `unique_ptr` 销毁，并且具有虚析构函数？
- [ ] 是否把派生类对象按值存进了基类容器？
- [ ] 构造函数或析构函数是否调用虚函数并期望派生类行为？
- [ ] 是否在 ABI 边界上直接拷贝或序列化对象原始内存？
- [ ] 关于虚调用性能的结论是否来自实测，而不是假设？

参考资料：

- [C++ object model](https://en.cppreference.com/w/cpp/language/object)
- [Virtual functions](https://en.cppreference.com/w/cpp/language/virtual)
- [Copy constructors and object slicing](https://en.cppreference.com/w/cpp/language/copy_constructor)
- [Destructors](https://en.cppreference.com/w/cpp/language/destructor)
- [delete-expression](https://en.cppreference.com/w/cpp/language/delete)
- 标准条款：`[basic.types]`、`[basic.compound]`、`[class.virtual]`、
  `[class.dtor]`、`[class.cdtor]`、`[class.copy.ctor]`、`[expr.delete]`

## 总结

对象模型是一套关于大小、对齐、生命周期、动态类型和合法操作的约定。Vtable 是一种常见的实现技术，而不是语言保证。多态所有权应保持间接，多态基类应提供虚析构函数，避免对象切片，也不要将对象的字节表示当作可移植格式。
