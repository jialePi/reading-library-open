// Teaching program: parse every argument before producing a summary.
#include <algorithm>
#include <charconv>
#include <iostream>
#include <optional>
#include <string_view>
#include <vector>

std::optional<int> parse_quantity(std::string_view raw) {
    int value = 0;
    const char* first = raw.data();
    const char* last = first + raw.size();
    const auto result = std::from_chars(first, last, value);
    if (result.ec != std::errc{} || result.ptr != last || value < 1 || value > 100) {
        return std::nullopt;
    }
    return value;
}

int price_cents(int quantity) {
    const int base = quantity * 125;
    return quantity >= 10 ? base * 9 / 10 : base;
}

int main(int argc, char* argv[]) {
    if (argc < 2 || argc > 101) {
        std::cerr << "expected 1 to 100 quantities\n";
        return 2;
    }

    std::vector<int> quantities;
    quantities.reserve(static_cast<std::size_t>(argc - 1));
    for (int index = 1; index < argc; ++index) {
        const auto quantity = parse_quantity(argv[index]);
        if (!quantity) {
            std::cerr << "invalid quantity at argument " << index << '\n';
            return 2;
        }
        quantities.push_back(*quantity);
    }

    int total = 0;
    int maximum = 0;
    for (const int quantity : quantities) {
        const int amount = price_cents(quantity);
        total += amount;
        maximum = std::max(maximum, amount);
    }
    std::cout << "count=" << quantities.size() << " total_cents=" << total
              << " max_cents=" << maximum << '\n';
}
