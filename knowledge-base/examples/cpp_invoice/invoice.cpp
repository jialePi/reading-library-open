#include "invoice.hpp"

#include <charconv>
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

    Report candidate{lines.size(), 0, 0, 0};
    for (const Line& line : lines) {
        const auto base = static_cast<std::uint64_t>(line.quantity) *
                          static_cast<std::uint64_t>(line.price_cents);
        const bool discounted = line.quantity >= 10;
        const auto amount = discounted ? base * 9 / 10 : base;
        candidate.total_cents += amount;
        if (amount > candidate.max_line_cents) candidate.max_line_cents = amount;
        if (discounted) ++candidate.discounted_lines;
    }
    // 100 lines * (100 units * 100000 cents) <= 1,000,000,000 cents.
    out = candidate; // The only publication point; this assignment cannot throw.
    error = Error::none;
    return true;
}

} // namespace invoice
