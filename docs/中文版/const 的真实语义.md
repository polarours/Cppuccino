# const 的真实语义

`const` 是类型层面的限制，而不是“对象在任何意义上都不可变”的承诺。它由编译器在它所限定的访问路径上强制执行：通过 `const` 指针、引用或成员函数访问时，非 `mutable` 子对象不能被修改。这个保证比注释更强，但比关于整个程序的断言更弱。

## `const` 到底约束了什么

`const` 对象不能通过对象名修改，除非修改的是它的 `mutable` 子对象。`const` 成员函数把 `this` 视为指向 const 限定对象的指针，因此不能给普通数据成员赋值，也不能对它们调用非 const 成员函数。`mutable` 成员是显式例外：即使包含它的对象通过 `const` 路径访问，它们也可以被修改。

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

`getCount()` 是 `const` 成员函数，却写入了 `mutable` 缓存。编译器接受这一点，因为 `cache_valid_` 和 `cached_value_` 被显式标记。`count_` 不是 `mutable`，因此 `getCount()` 不能改变计数器的值。

`const` 不是“对象占用的字节永远不变”的声明。它限制的是访问路径。上面的类并没有让缓存线程安全：两个线程通过同一对象调用 `getCount()`，仍可能在 mutable 字段上发生竞态。`const` 从不意味着“可以并发调用”。同步必须单独设计。

## 逻辑状态、物理状态与 `mutable`

设计者常把一个对象描述为具有：

- **逻辑状态**：外部可观察的值或行为；
- **物理状态**：容量、缓存、诊断信息等实现细节。

这种区分很有用，但它是设计模型，不是语言规则。编译器知道哪些成员是 `mutable`，却不知道哪些成员对用户具有语义重要性。`const` 成员函数可以对指针成员调用非 const 函数、写全局变量、执行 I/O，或修改 `mutable` 字段；编译器无法推断这些操作是否保持了你意图中的逻辑状态。

只在状态确实是实现细节时使用 `mutable`，例如惰性计算的缓存或埋点计数。记录为什么该成员是 mutable，以及并发访问如何处理。`mutable` 不是把有意义的状态变化藏在 `const` 方法后面的许可证。

## 类型层面的 const

`const` 的位置很重要：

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

- `const int*` 表示不能通过该指针修改所指对象；指针本身可以重新赋值。
- `int* const` 表示指针不能重新赋值；可以通过它修改所指对象。
- `const int* const` 同时具有两种限制。
- `const T&` 可以绑定临时对象并避免拷贝，同时阻止通过该引用修改对象。顶层的 `const` 值参数属于函数定义的一部分，但不区分重载。

`const` 重载在容器中很常见：非 const `operator[]` 可以返回可变引用，const 重载则返回 const 引用。`*this` 的 const 性决定选择哪个重载，也决定调用方能对返回值做什么。

`const` 也不是 `constexpr`。`const` 对象可以在运行期初始化，并且仍然可以包含 mutable 状态；`constexpr` 对象可用于常量表达式，并隐式为 const。编译期值用 `constexpr`，立即函数用 `consteval`，运行期只读接口用 `const`。

## 去掉 `const`

`const_cast` 可以去掉指针或引用上的 const 限定。它有时用于和接收非 const 指针、但文档保证不修改对象的 C API 互操作。这与修改一个最初定义为 `const` 的对象是不同情形。

通过 `const_cast` 修改一个最初声明为 `const` 的对象是未定义行为。编译器可能把这种对象放在只读内存中，或者假设它的值不会改变。通过 `const_cast` 调用非 const 成员函数，只有在该函数实际上不修改非 mutable 子对象、并且对象生命周期和存储允许该访问时才安全。要检查对象的实际定义，而不仅仅是局部类型。

优先选择 const 正确的 API、`mutable` 实现细节或显式的所有权转移，而不是把 const 性 cast 掉。

## 性能、可读性与 API 设计

引用参数上的 `const` 表达函数不会通过该引用修改实参，并允许调用方传入临时对象而避免额外拷贝。`const` 成员函数让接口中只读的部分可见，并允许 const 对象在需要只读视图的地方使用。这些主要是正确性和 API 收益。

不要假设 `const` 成员函数一定比非 const 成员函数快。`const` 不是纯度标注：const 方法可以执行 I/O、修改 mutable 成员，或调用有副作用的函数。编译器可能在能看到完整定义并证明没有修改时优化某个 const 对象，但比较两个只有 const 限定不同的相同方法的基准测试，并不是对语言的有意义测试。事实上，`const` 与非 const 方法的基准很容易测到噪声或内联决策，而不是 const 性本身。

当 const 限定接口准确描述函数对接收对象做了什么时，它才是有价值的。不准确的 const 方法比诚实的非 const 方法更糟，因为它会误导调用方和评审者。

## 示例、评审清单与参考资料

- 可运行示例：
  [const-vs-non-const.cpp](../../examples/const-vs-non-const.cpp)
- 相关文章：[从值类别到引用绑定](从值类别到引用绑定.md)、
  [RAII 与异常安全](RAII与异常安全.md)、
  [noexcept 与移动操作](noexcept与移动操作.md)

评审清单：

- [ ] 每个 `const` 成员函数是否避免修改非 mutable 状态？
- [ ] 每个 `mutable` 成员是否记录为物理状态，并在可能共享时说明同步规则？
- [ ] 指针/引用上的 const 层级是否放置得有意图？
- [ ] `const_cast` 是否只用于有文档的 C API 边界，而从不修改最初 const 的对象？
- [ ] API 是否表达了只读意图，而没有声称线程安全或性能保证？

参考资料：

- [const qualifier](https://en.cppreference.com/w/cpp/language/cv)
- [const member functions](https://en.cppreference.com/w/cpp/language/member_functions)
- [mutable](https://en.cppreference.com/w/cpp/language/data_members#mutable)
- [const_cast](https://en.cppreference.com/w/cpp/language/const_cast)
- [constexpr](https://en.cppreference.com/w/cpp/language/constexpr)
- 标准条款：`[dcl.type.cv]`、`[class.this]`、`[expr.const.cast]`、
  `[dcl.constexpr]`

## 总结

`const` 是编译器强制执行的访问路径限制，而不是对象永远不能变化的断言。`mutable` 是物理状态的显式逃生口，`const_cast` 不是修改最初 const 对象的方法；`const` 本身也不说明线程安全或速度。用它准确表达只读接口，并通过文档和评审明确逻辑状态的设计契约。
