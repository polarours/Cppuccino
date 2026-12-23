# `noexcept` 与移动操作

`noexcept` 不是附着在函数名后面的性能提示。它是函数接口契约的一部分：如果异常试图离开 `noexcept` 函数，程序会调用 `std::terminate`。这个契约也会被类型 trait 和泛型算法观察到，因此会改变容器或包装器能够选择哪些操作。

## `noexcept` 承诺了什么

`noexcept` 函数具有不抛异常的异常规范。如果异常越过它的边界，程序会调用 `std::terminate`；调用方没有机会捕获该异常。这由 `[except.spec]` 规定。

运算符 `noexcept(expr)` 提出一个编译期问题：求值 `expr` 是否已知不会抛出异常？它和给函数声明 `noexcept` 不同：

```cpp
static_assert(noexcept(1 + 1));
```

异常规范可以是条件式的。模板可以镜像其成员的能力：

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

默认的移动构造函数会自动获得由子对象推导出的异常规范。显式条件式更适合用户自定义的移动操作，或者需要把契约明确写出并检查的场景。不要仅仅因为容器“看起来更快”就把它替换成无条件 `noexcept`。

## 移动操作为什么关心这个契约

`std::vector` 扩容时，容器必须把已有元素移动或拷贝到新存储。如果元素的移动可能抛出异常，朴素的移动序列可能让容器处于“部分元素已移动、难以回滚”的状态。因此，标准容器在需要维持强异常安全保证的扩容操作中采用 **move-if-noexcept** 策略：移动不抛异常（或拷贝不可用）时优先移动，否则在拷贝能够保持强保证时选择拷贝。

`std::move_if_noexcept(x)` 直接暴露了这个策略：

```cpp
#include <utility>

template <class T>
void relocate(T& x) {
    T y(std::move_if_noexcept(x));
}
```

对左值 `x`，`std::move_if_noexcept(x)` 返回：

- 当 `std::is_nothrow_move_constructible_v<T>` 为真，或者 `T` 不可拷贝构造时，返回 `T&&`；
- 否则返回 `const T&`，从而可以选择拷贝。

这就是移动操作上的 `noexcept` 会改变泛型行为的原因。一个移动可能抛异常、但拷贝可用的类型，在 `vector` 扩容时可能被拷贝；移动不抛异常的类型则可以使用移动路径。具体实现策略仍然是实现细节，但 trait 与工具函数的语义属于语言和库接口。

## 什么时候移动操作应当是 `noexcept`

只有当整个实现都不会抛出异常时，才应该把移动构造或移动赋值标为 `noexcept`：

- 不分配内存的指针/句柄窃取；
- 成员本身都是 nothrow-movable；
- 失败在处理移动契约之前已经被处理。

典型例子包括 `std::unique_ptr`、简单的智能句柄，以及由 nothrow-movable 成员组成的聚合。移动过程中需要分配内存、调用可能失败的用户回调，或者委托给移动可能抛异常的成员时，它就不自动具有不抛属性。

如果类有用户声明的移动构造函数，不要把 `noexcept` 当作条件反射式的注解。检查成员，或者让默认特殊成员自动推导异常规范。像 `Node(Node&&) noexcept = default;` 这样的声明，只有在所有被移动子对象都已知不抛时才安全；无条件标注可能把普通异常升级成 `std::terminate`。

移动构造与移动赋值的失败面不同。移动构造从源对象构建新对象；移动赋值首先要处理目标对象的旧状态，可能涉及销毁或释放资源。一个类型完全可能“移动构造不抛”，但“移动赋值可能抛”。应分别检查 `std::is_nothrow_move_constructible_v<T>` 和 `std::is_nothrow_move_assignable_v<T>`。

## `std::move_if_noexcept` 的实践

`move_if_noexcept` 使用的 trait 问的是“能否从右值不抛地构造”，而不只是某个移动构造函数怎么写：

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

`std::is_nothrow_move_constructible_v<T>` 询问 `T` 能否从 `T&&` 不抛地构造。如果类型没有独立的移动构造函数，可用的拷贝构造函数也可能满足该构造表达式，因此应把 trait 理解为表达式属性，而不是“一定选中了某个移动构造函数”的证据。

## 异常安全与移动后状态

`noexcept` 移动操作有助于泛型代码实现强异常安全保证，但它不会自动建立所有权模型。移动后的对象必须仍然可析构，并按类型契约可赋值；其值处于有效但未指定状态，除非类型文档给出更强保证。

移动操作应恰好转移一次所有权，并让源对象处于可安全析构的状态。如果某个成员的移动可能在部分所有权转移后抛出，`noexcept` 标注不能修复设计；操作需要改变所有权策略，或者诚实地保持为可能抛出。

零法则（Rule of Zero）通常是最好的起点：如果所有权由 `std::unique_ptr`、`std::vector` 等标准成员持有，默认特殊成员会正确传播移动/拷贝行为和异常规范。只有当类拥有标准成员无法表达的真实资源协议时，才手写特殊成员。

## 测试与评审

不要只通过阅读源码来“测试” `noexcept`。既要检查编译期契约，也要检查运行期状态：

- 为泛型组件要求的 trait 添加编译期断言；
- 测试移动后的对象可以析构和重新赋值；
- 在分配和异常压力下测试容器扩容；
- 使用 sanitizer 检查泄漏和生命周期错误；
- 对故意抛异常的移动测试回退策略或文档化失败行为。

`noexcept` 声明是 API 承诺。如果某成员从 nothrow-movable 类型变成可能抛异常的类型，trait 和容器策略都可能变化。应把它当作接口评审事件，而不是局部重构细节。

## 参考资料

- [noexcept specifier](https://en.cppreference.com/w/cpp/language/noexcept_spec)
- [noexcept operator](https://en.cppreference.com/w/cpp/language/noexcept)
- [std::move_if_noexcept](https://en.cppreference.com/w/cpp/utility/move_if_noexcept)
- [std::is_nothrow_move_constructible](https://en.cppreference.com/w/cpp/types/is_move_constructible)
- [std::vector](https://en.cppreference.com/w/cpp/container/vector)
- 标准条款：`[except.spec]`、`[class.copy.ctor]`、
  `[class.copy.assign]`、`[utility.move_if_noexcept]`、`[vector.modifiers]`、
  `[res.on.exception.handling]`
- 可运行示例：[noexcept-move.cpp](../../examples/noexcept-move.cpp)

## 总结

`noexcept` 是契约，不是装饰。只有在检查完整移动路径后才标记 `noexcept`；优先使用能由编译器推导异常规范的默认特殊成员；分别审查移动构造与移动赋值；并记住移动后的对象处于有效但未指定状态。`std::move_if_noexcept` 和标准容器策略说明了这个契约为什么不只是微观优化。
