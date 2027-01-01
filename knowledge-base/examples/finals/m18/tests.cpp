#include "invoice.hpp"

#include <algorithm>
#include <cassert>
#include <fstream>
#include <iostream>
#include <new>
#include <sstream>
#include <stdexcept>
#include <string>
#include <type_traits>

using invoice::Error;
using invoice::Report;
static_assert(std::is_copy_constructible_v<Report>);
static_assert(!std::is_copy_constructible_v<std::ifstream>);
static_assert(std::is_move_constructible_v<std::ifstream>);

static void copies_and_erasure() {
    std::istringstream input{"1:499\n2:200\n11:51\n4:125\n9:55"};
    Report original;
    Error error{};
    assert(invoice::summarize(input, *std::pmr::get_default_resource(), original, error));
    const Report expected{{{1, 499, false}, {2, 400, false}, {3, 504, true},
                           {4, 500, false}, {5, 495, false}}};
    assert(original == expected && original.total() == 2398);

    auto copy = original;
    copy.keep_eligible();
    const Report kept{{{3, 504, true}, {4, 500, false}}};
    assert(copy == kept && copy.total() == 1004);
    auto fourth = std::find_if(copy.items.begin(), copy.items.end(),
        [](const auto& item) { return item.source_line == 4; });
    assert(fourth != copy.items.end());
    copy.items.erase(fourth);
    assert(copy.items.size() == 1 && copy.total() == 504);
    assert(copy.items.front().source_line == 3);
    copy.items.front().cents = 1;
    assert(original == expected && original.total() == 2398);
}

struct Tracker final : std::pmr::memory_resource {
    std::size_t calls = 0;
    std::size_t live = 0;
    void* do_allocate(std::size_t bytes, std::size_t align) override {
        void* ptr = std::pmr::new_delete_resource()->allocate(bytes, align);
        ++calls;
        ++live;
        return ptr;
    }
    void do_deallocate(void* ptr, std::size_t bytes, std::size_t align) override {
        std::pmr::new_delete_resource()->deallocate(ptr, bytes, align);
        assert(live > 0);
        --live;
    }
    bool do_is_equal(const std::pmr::memory_resource& other) const noexcept override {
        return this == &other;
    }
};

struct ReadFault : std::runtime_error {
    ReadFault() : std::runtime_error("injected read fault") {}
};

class FailsAfterLine final : public std::streambuf {
    char prefix[5] = "1:5\n";
public:
    FailsAfterLine() { setg(prefix, prefix, prefix + 4); }
    int_type underflow() override { throw ReadFault{}; }
};

static void failures_preserve_old_output() {
    const Report previous{{{1, 888, false}}};
    Report out = previous;
    Error error{};
    Tracker memory;
    std::istringstream bad{"1:5\n2:3x\n"};
    assert(!invoice::summarize(bad, memory, out, error));
    assert(error == Error::bad_record && out == previous && memory.live == 0);

    std::istringstream valid{"1:5\n"};
    try {
        invoice::summarize(valid, *std::pmr::null_memory_resource(), out, error);
        assert(false);
    } catch (const std::bad_alloc&) {
        assert(out == previous);
    }

    FailsAfterLine broken;
    std::istream stream(&broken);
    stream.exceptions(std::ios::badbit);
    auto prior_calls = memory.calls;
    try {
        invoice::summarize(stream, memory, out, error);
        assert(false);
    } catch (const ReadFault&) {
        assert(memory.calls > prior_calls && memory.live == 0);
        assert(out == previous);
    }
}

struct FlushFault final : std::stringbuf {
    int sync() override { return -1; }
};

static void flush_is_part_of_success() {
    const Report previous{{{1, 888, false}}};
    FlushFault buffer;
    std::ostream output(&buffer);
    assert(!invoice::publish(output, previous));
    assert(!buffer.str().empty());
    assert(previous.total() == 888);
}

int main() {
    copies_and_erasure();
    failures_preserve_old_output();
    flush_is_part_of_success();
    std::cout << "PASS: copy, erase, parse, allocation, read, flush\n";
}
