#ifndef LEARNING_INVOICE_HPP
#define LEARNING_INVOICE_HPP

#include <cstddef>
#include <cstdint>
#include <iosfwd>
#include <memory_resource>

namespace invoice {

enum class Error { none, empty, bad_record, too_long, too_many, read_error };

struct Report {
    std::size_t lines;
    std::uint64_t total_cents;
    std::uint64_t max_line_cents;
    std::size_t discounted_lines;
};

// Borrow input and memory; caller keeps both alive and owns/ closes input.
// File grammar: 1..100 lines of QUANTITY:UNIT_PRICE_CENTS, ASCII digits only,
// quantity 1..100, unit price 1..100000, <=32 bytes of content per line.
// Final newline is optional. On false or exception, out is unchanged.
// On false, error gives the reason; allocation/stream exceptions propagate.
bool summarize(std::istream& input, std::pmr::memory_resource& memory,
               Report& out, Error& error);

} // namespace invoice

#endif
