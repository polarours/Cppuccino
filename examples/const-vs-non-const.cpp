// examples/const-vs-non-const.cpp
// Demonstrates the interface meaning of const, not a performance shortcut.
// Compile with: g++ -std=c++17 -o const_vs_non_const const-vs-non-const.cpp
//
// const does not make a member function faster. It restricts what the
// function may change through its const-qualified access path.

#include <iostream>
#include <string>

class Counter {
public:
    void increment() {
        ++count_;
    }

    int count() const {
        return count_;
    }

    void print(const std::string& label) const {
        std::cout << label << count_ << '\n';
    }

private:
    int count_ = 0;
};

void increment(Counter& counter) {
    counter.increment();
}

int read(const Counter& counter) {
    return counter.count();
}

int main() {
    Counter counter;
    increment(counter);

    const Counter& view = counter;
    view.print("count=");
    std::cout << "read=" << read(view) << '\n';
}
