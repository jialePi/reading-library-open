#ifndef ELIGIBLE_INVOICE_HPP
#define ELIGIBLE_INVOICE_HPP

#include <cstddef>
#include <cstdint>
#include <iosfwd>
#include <memory_resource>
#include <vector>

namespace invoice {

enum class Error { none, empty, bad_record, too_long, too_many, read_error };

struct Item {
    std::size_t source_line;
    std::uint64_t cents;
    bool discounted;
    bool operator==(const Item&) const = default;
};

struct Report {
    std::vector<Item> items;
    bool operator==(const Report&) const = default;
    std::uint64_t total() const;
    void keep_eligible();
};

// 只在本次调用中借用 input 与 memory。返回 false 或抛异常时 out 不变。
bool summarize(std::istream& input, std::pmr::memory_resource& memory,
               Report& out, Error& error);

// 借用原单，复制后筛选。返回 false 表示输出流失败，已写字节不可撤回。
bool publish(std::ostream& output, const Report& original);

} // namespace invoice
#endif
