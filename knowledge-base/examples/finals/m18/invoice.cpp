#include "invoice.hpp"

#include <algorithm>
#include <charconv>
#include <ostream>
#include <istream>
#include <memory_resource>
#include <string_view>
#include <system_error>
#include <vector>

namespace invoice {
namespace {

struct Line { int quantity; int price_cents; };

bool decimal(std::string_view text, int max_value, int& value) {
    if (text.empty()) return false;
    for (char c : text) {
        if (c < '0' || c > '9') return false;
    }
    int parsed = 0;
    const auto result = std::from_chars(text.data(), text.data() + text.size(), parsed);
    if (result.ec != std::errc{} || result.ptr != text.data() + text.size() ||
        parsed < 1 || parsed > max_value) return false;
    value = parsed;
    return true;
}

bool parse_line(std::string_view text, Line& line) {
    const auto colon = text.find(':');
    if (colon == std::string_view::npos) return false;
    int quantity = 0;
    int price = 0;
    if (!decimal(text.substr(0, colon), 100, quantity) ||
        !decimal(text.substr(colon + 1), 100000, price)) return false;
    line = {quantity, price};
    return true;
}

} // namespace

bool summarize(std::istream& input, std::pmr::memory_resource& memory,
               Report& out, Error& error) {
    std::pmr::vector<Line> lines{&memory};
    char record[32];
    std::size_t used = 0;
    bool too_long = false;
    const auto fail = [&](Error why) {
        error = why;
        return false;
    };
    const auto accept = [&]() {
        if (too_long) return fail(Error::too_long);
        Line line{};
        if (!parse_line({record, used}, line)) return fail(Error::bad_record);
        if (lines.size() == 100) return fail(Error::too_many);
        lines.push_back(line); // May throw; vector releases its storage on unwind.
        used = 0;
        too_long = false;
        return true;
    };

    for (;;) {
        const int byte = input.get();
        if (byte == std::char_traits<char>::eof()) {
            if (input.bad() || !input.eof()) return fail(Error::read_error);
            if ((used != 0 || too_long) && !accept()) return false;
            break;
        }
        if (byte == '\n') {
            if (!accept()) return false;
        } else if (used < sizeof record) {
            record[used++] = static_cast<char>(byte);
        } else {
            too_long = true;
        }
    }
    if (lines.empty()) return fail(Error::empty);

    Report candidate;
    candidate.items.reserve(lines.size());
    for (const Line& line : lines) {
        const auto base = static_cast<std::uint64_t>(line.quantity) *
                          static_cast<std::uint64_t>(line.price_cents);
        const bool discounted = line.quantity >= 10;
        const auto amount = discounted ? base * 9 / 10 : base;
        candidate.items.push_back({candidate.items.size() + 1, amount, discounted});
    }
    // 两份明细都使用普通 std::allocator。唯一的提交点不分配内存。
    out.items.swap(candidate.items);
    error = Error::none;
    return true;
}

std::uint64_t Report::total() const {
    std::uint64_t sum = 0;
    for (const Item& item : items) sum += item.cents;
    return sum;
}

void Report::keep_eligible() {
    auto it = items.begin();
    while (it != items.end()) {
        if (it->cents < 500) {
            it = items.erase(it);
        } else {
            ++it;
        }
    }
}

bool publish(std::ostream& output, const Report& original) {
    auto eligible = original;
    eligible.keep_eligible();
    std::uint64_t maximum = 0;
    std::size_t discounted = 0;
    for (const Item& item : original.items) {
        maximum = std::max(maximum, item.cents);
        if (item.discounted) ++discounted;
    }
    output << "lines=" << original.items.size()
           << " total_cents=" << original.total()
           << " max_line_cents=" << maximum
           << " discounted_lines=" << discounted
           << " eligible_lines=" << eligible.items.size()
           << " eligible_cents=" << eligible.total() << '\n';
    output.flush();
    return static_cast<bool>(output);
}

} // namespace invoice
