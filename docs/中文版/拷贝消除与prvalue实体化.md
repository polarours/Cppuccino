# 拷贝消除与 prvalue 实体化

拷贝消除不只是“编译器把一次拷贝删掉了”。从 C++17 开始，若干返回和初始化形式直接以结果对象（result object）定义：根本不会执行拷贝或移动。因此，继续用“临时对象链条”来推理现代 C++，往往会产生错误结论。

本章区分三个经常被混在一起的概念：

- 拷贝消除：标准在特定语境下允许省略拷贝或移动；
- prvalue 实体化：当确实需要对象时，才从 prvalue 创建对象；
- NRVO：对具名局部对象的一种可选优化。

## 拷贝消除究竟意味着什么

拷贝或移动构造函数可能有可观察的副作用，因此标准不允许实现随意删除任意拷贝/移动操作。标准只在 `[class.copy.elision]` 列举的语境中允许消除；prvalue 初始化和临时对象实体化则由 `[dcl.init]` 与 `[conv.rval]` 分别规定。

几个术语经常被混用：

- **RVO** 通常指返回无名临时对象。对于 C++17 及以后的 prvalue 返回，可能根本不存在需要优化的拷贝或移动。
- **NRVO** 指把具名局部对象直接构造到返回对象中的可选优化，它不是语言保证。

真正有用的区分不是“编译器做了什么优化”，而是“当前初始化的是哪个对象，语言规则是否要求一次拷贝或移动”。

## C++17 的 prvalue 模型

prvalue 是值表达式，不是一个带地址的对象。它可以计算一个值，也可以用于初始化对象。只有当 prvalue 需要被实体化时，才会创建临时对象，例如绑定到引用，或者需要对象身份（object identity）的场景。这就是临时对象实体化转换 `[conv.rval]`。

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

在 C++17 及以后，即使拷贝构造和移动构造都被删除，这段代码仍然可以编译。输出是两次 `T` 构造，随后两次 `~T` 析构。如果语言要求拷贝或移动，程序就会是非良构的（ill-formed）。把 prvalue 绑定到 `const T&` 或 `T&&` 会实体化一个临时对象，其生命周期遵循 `[class.temporary]` 的引用规则；绑定并不意味着 prvalue 本身变成了对象。

## 保证场景与可选场景

最清楚的保证场景，是返回与函数返回类型相同的类类型 prvalue。结果对象直接从操作数初始化，不存在额外的临时对象需要拷贝或移动。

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

这段代码在 C++17 中合法。用 C++14 编译同一个程序则会被拒绝，因为在考虑可选优化之前，拷贝/移动构造函数就是必需的。编译器在 C++17 场景下可能仍然只打印一次 `Widget` 构造；关键在于，语言已经不再依赖这项优化来让程序合法。

返回具名局部对象则不同：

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

NRVO 可能把 `n` 直接构造到返回对象中。如果实现没有消除，返回表达式必须能够移动或拷贝。如果拷贝构造和移动构造都被删除，`return n;` 就是非良构的；不要依赖优化器恰好选择 NRVO。这也是为什么“在我的编译器上能跑”不能作为具名返回的可移植规则。

## 返回局部对象与 std::move 陷阱

实践准则很简单：按名字返回局部对象，让语言在需要时执行隐式移动。在返回语句中显式写 `std::move` 不是性能开关；它会把表达式变成 xvalue，并使 NRVO 不可用，因为操作数不再是具名局部对象。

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

在常见的优化构建中，由于 NRVO 生效，`make_named()` 可能只构造一个 `T`；使用 `-fno-elide-constructors` 时，它也可能构造临时对象再移动。`force_move()` 需要可访问的移动构造函数，它不能替代 NRVO。只在确实需要转移具名对象所有权时使用 `std::move`，不要把它当成习惯动作。

## 副作用、调试与基准测试

构造计数器或日志适合观察某一次构建的实际行为，但不能作为语言规则的证明。结果会随优化级别、编译器以及是否启用可选消除而变化。Debug 构建可能比 Release 构建显示更多拷贝或移动；`-fno-elide-constructors` 可以故意暴露可选的 NRVO 候选。

要验证一项语言保证，应删除拷贝构造和移动构造（或以其他方式让它们不可用），再编译目标写法。如果在目标语言模式下能够编译，编译器就没有可调用的拷贝/移动操作；这比查看日志计数更有力。评估性能时，应使用有代表性的负载和生产构建参数，而不是一个只打印构造次数的小例子。当标准本身就要求直接初始化、根本不存在拷贝时，也不要声称“拷贝被优化掉了”。

## API 设计与异常安全

对于值语义 API，按值返回应当是默认选择：调用点清晰，不需要输出参数或手工堆分配。不要为了躲开一次语言本来就不要求的拷贝，而额外加入 `std::move` 或裸指针。如果函数返回具名局部对象，而类型既不可拷贝也不可移动，却依赖 NRVO 才能工作，那么这个 API 就在依赖可选优化；应让类型可移动，或者调整设计。

异常安全不依赖某个隐藏临时对象是否存在。如果构造函数在初始化结果对象时抛出异常，该对象不会被构造；已经构造完成的子对象会按正常规则销毁。值返回函数应通过构造函数建立不变式，通过析构函数释放资源，而不依赖是否发生 NRVO 或移动。`noexcept` 移动构造对容器重新分配仍然很有价值，但它不是 C++17 返回值保证生效的原因。

## 检查清单与参考资料

- [ ] 讨论的是 prvalue 返回、具名局部对象，还是被实体化的临时对象？
- [ ] 代码是否依赖 NRVO 来保证正确性，而不是把它当作性能收益？
- [ ] 返回语句中的 `std::move` 是否有明确的所有权转移理由？
- [ ] 目标语言模式是否至少为 C++17，从而具备 prvalue 返回值初始化保证？
- [ ] 拷贝/移动次数是否只作为观察结果，而不是语义论证？
- [ ] API 正确性和异常安全是否独立于可选优化？
- [ ] 性能结论是否来自真实构建和真实负载？

参考资料：

- [Copy elision](https://en.cppreference.com/w/cpp/language/copy_elision)
- [Value categories](https://en.cppreference.com/w/cpp/language/value_category)
- [Reference initialization](https://en.cppreference.com/w/cpp/language/reference_initialization)
- [return statement](https://en.cppreference.com/w/cpp/language/return)
- 标准条款：`[class.copy.elision]`、`[dcl.init]`、`[conv.rval]`、`[class.temporary]`、`[basic.lval]`

## 示例

这个主题的可运行版本：

- [copy-elision.cpp](../../examples/copy-elision.cpp)

## 总结

C++17 把 prvalue 初始化变成了语言模型的一部分，而不只是优化细节。按值直接返回，把 NRVO 当作可选收益，避免在返回语句中习惯性使用 `std::move`；验证语言保证时，使用删除拷贝/移动操作的类型，而不是构造次数传说。
