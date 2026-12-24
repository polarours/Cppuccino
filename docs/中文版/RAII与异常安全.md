# RAII 与异常安全

RAII（Resource Acquisition Is Initialization）把资源的生命周期绑定到对象生命周期。它是一种语言层所有权技术，不是命名约定，也不只是避免泄漏的技巧。构造函数获取资源或接管所有权；析构函数在每次正常离开作用域以及栈展开期间释放资源。于是异常安全成为类型和不变式的性质，而不是一堆清理分支的集合。

## 语言提供了哪些保证

RAII 依赖确定性的析构规则：

- 自动存储期对象在作用域退出时析构，包括由异常导致的退出。
- 同一作用域内的对象按构造逆序析构。
- 如果构造函数抛出异常，已经完成构造的子对象会自动析构；对象本身不算构造完成。
- 栈展开期间不能让另一个异常逃出析构函数。如果已有异常正在活跃，析构函数又抛出异常，程序调用 `std::terminate`。除非某个成员的析构可能抛出，否则析构函数隐式为 `noexcept(true)`。

这些规则并不保证所有程序终止方式都会清理。`std::exit`、`std::abort`、`_Exit` 不会像正常返回或异常那样展开自动对象。RAII 覆盖的是基于作用域的生命周期，而不是进程被杀时的语义。

## RAII 拥有者的形态

拥有资源的类型应当在构造函数中获取、在析构函数中释放，并明确拷贝/移动所有权。一个典型的只可移动 `std::FILE` 资源封装如下：

```cpp
#include <cstdio>
#include <stdexcept>

class FileHandle {
public:
    explicit FileHandle(const char* path)
        : fp_(std::fopen(path, "w")) {
        if (!fp_) {
            throw std::runtime_error("fopen failed");
        }
    }

    ~FileHandle() noexcept {
        if (fp_) {
            std::fclose(fp_);
        }
    }

    FileHandle(const FileHandle&) = delete;
    FileHandle& operator=(const FileHandle&) = delete;

    FileHandle(FileHandle&& other) noexcept : fp_(other.fp_) {
        other.fp_ = nullptr;
    }

    FileHandle& operator=(FileHandle&& other) noexcept {
        if (this == &other) {
            return *this;
        }
        if (fp_) {
            std::fclose(fp_);
        }
        fp_ = other.fp_;
        other.fp_ = nullptr;
        return *this;
    }

    std::FILE* get() const noexcept { return fp_; }

private:
    std::FILE* fp_{};
};
```

这个类只可移动，因为两个拥有者不能对同一个流都调用 `fclose`。移动后的对象仍然有效且可析构，其 `fp_` 为空。析构函数采用尽力而为策略，忽略 `std::fclose` 的返回值。如果调用方需要知道刷新或关闭是否失败，类型应当提供显式的 `close()` 操作，在析构前汇报错误。

当标准拥有者（例如 `std::unique_ptr`）能直接表达所有权规则时，优先使用它。自定义 RAII 的理由是资源协议有额外语义，而不是仅仅为了少写一个 deleter。

## 异常安全级别

异常安全描述操作抛出异常时提供什么保证：

| 保证 | 异常之后 | 典型后果 |
|---|---|---|
| 基本保证 | 不泄漏；每个对象仍然有效并满足不变式 | 状态可能已改变，但程序可继续运行 |
| 强保证 | 操作没有可观察效果：要么完全成功，要么回滚 | 事务式更新 |
| 不抛保证 | 操作不会抛出异常 | 析构、交换、底层原语 |

RAII 从结构上提供了基本保证：一旦获取成功，所有作用域退出路径都会执行析构。它**不会**自动提供强保证。部分执行的修改仍然需要提交协议。

标准提交模式先单独构造新状态，再用不抛异常的交换替换旧状态：

```cpp
#include <utility>
#include <vector>

class Buffer {
public:
    void replace_all(const std::vector<int>& src) {
        std::vector<int> tmp = src; // may throw; data_ is untouched
        data_.swap(tmp);             // no-throw with std::allocator
    }

private:
    std::vector<int> data_;
};
```

如果拷贝到 `tmp` 时抛出异常，`data_` 保持不变。如果交换不抛异常，替换相对于 `replace_all` 就具有提交语义。这个保证依赖操作确实不抛；某个自定义分配器的 `swap` 可能抛出，从而破坏论证。`std::vector::swap` 对默认分配器是 noexcept 的，但不要对所有分配器感知类型作同样假设。

## 所有权、借用与标准 RAII 类型

使用能表达设计的最窄所有权模型：

- **唯一所有权：** `std::unique_ptr`、`std::FILE` 封装、`std::lock_guard`/`std::scoped_lock`。
- **共享所有权：** 生命周期确实共享时使用 `std::shared_ptr`；用 `std::weak_ptr` 打破循环，避免对象被意外延长。
- **借用：** 引用和非拥有指针不释放任何东西。被借用的值不能超过拥有者生命周期。

对于 C 资源，应在获取后立即用自定义 deleter 包装裸句柄。包装过程不能留下异常可以泄漏裸句柄的窗口：

```cpp
#include <memory>
#include <stdexcept>

extern "C" {
    struct CHandle { int fd; };
    // Stubs keep this snippet self-contained; a real project links its C library.
    CHandle* c_open() { return new CHandle{0}; }
    void c_close(CHandle* handle) { delete handle; }
}

using CHandlePtr = std::unique_ptr<CHandle, void (*)(CHandle*)>;

CHandlePtr make_handle() {
    CHandle* raw = c_open();
    if (!raw) {
        throw std::runtime_error("c_open failed");
    }
    return CHandlePtr(raw, &c_close);
}
```

多个资源应当依次获取到独立的 RAII 对象中。如果第 N 个获取操作抛出异常，已经构造的 1 到 N-1 个对象会自动析构并释放资源。这比每个失败点手写 `goto` 或 `if` 清理阶梯更安全。

## 析构函数、`noexcept` 与错误汇报

析构函数是释放资源的最后机会。从析构函数抛出异常很危险，因为可能已经有另一个异常正在展开栈；两个同时活跃的异常会调用 `std::terminate`。让析构函数保持有效 `noexcept`，把可能失败的汇报移到显式 API 中：

```cpp
class Socket {
public:
    // Explicit close can report a failure to the caller.
    void close() noexcept;
    // Destructor performs a best-effort cleanup only.
    ~Socket() noexcept;
};
```

这并不意味着忽略资源释放失败，而是决定谁能处理失败。析构函数可以记录日志或诊断信息，但需要响应 `close` 失败的调用方必须在对象仍然存活时调用 `close()`。

同样的推理适用于锁和其他作用域守卫。守卫保证正常返回、提前返回和异常路径都会解锁。RAII 不设计同步协议；它保证释放操作不会被跳过：

```cpp
#include <mutex>

std::mutex mutex;
int shared_value = 0;

void update() {
    std::lock_guard<std::mutex> guard(mutex);
    ++shared_value;
}
```

## 反模式、测试与评审

常见的保证丢失方式：

- 在一个函数里用裸 `new` 分配，在另一个函数里 `delete`；
- 手工 `lock()`/`unlock()` 包裹可能抛出异常的代码；
- 析构函数抛出异常，或者静默吞掉释放失败；
- 两阶段初始化（`T obj; obj.init();`），产生看似可用但不变式未建立的对象；
- 隐藏的共享所有权让对象存活时间超出预期。

构造函数应当在成功返回前建立类不变式，否则抛出异常。构造过程复杂时，使用返回完整对象（或显式错误包装）的静态工厂，而不是额外的 `init()` 步骤。

测试契约，而不只是正常路径：

- 强制构造函数和资源获取失败；
- 在获取之后、正常释放之前注入异常；
- 验证析构函数执行且资源在栈展开时释放；
- 用 sanitizer 检查泄漏和生命周期错误；
- 检查强保证操作失败后的不变式；
- 验证移动后的拥有者可析构且为空。

在编写自定义包装器之前，优先使用 `std::unique_ptr`、`std::shared_ptr`、`std::lock_guard`、`std::scoped_lock`、`std::vector`、`std::string` 和 `std::jthread`（C++20）。`std::jthread` 在析构时请求协作停止并 join，是把 RAII 扩展到需要协议的生存期的好例子。

## 参考资料与示例

- [RAII — cppreference](https://en.cppreference.com/w/cpp/language/raii)
- [Destructors](https://en.cppreference.com/w/cpp/language/destructor)
- [Exceptions](https://en.cppreference.com/w/cpp/language/exceptions)
- [std::unique_ptr](https://en.cppreference.com/w/cpp/memory/unique_ptr)
- [std::lock_guard](https://en.cppreference.com/w/cpp/thread/lock_guard)
- [std::jthread](https://en.cppreference.com/w/cpp/thread/jthread)
- 标准条款：`[basic.stc.auto]`、`[class.dtor]`、`[except.ctor]`、
  `[except.terminate]`、`[res.on.exception.handling]`、`[thread.jthread]`
- 可运行示例：
  [raii-and-exception-safety.cpp](../../examples/raii-and-exception-safety.cpp)
- 相关文章：[所有权与生命周期](所有权与生命周期.md)、
  [noexcept与移动操作](noexcept与移动操作.md)、
  [未定义行为](未定义行为.md)

## 总结

RAII 把清理行为变成类型级保证：构造函数获取、析构函数释放、所有权转移显式化。它即使在控制流因异常离开时也能保证基本保证，但强保证仍需要提交/回滚设计。让析构函数不抛异常，通过显式 API 汇报可恢复失败，并测试失败路径，而不是把“没崩溃”当作异常安全。
