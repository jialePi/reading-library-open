#include "invoice.hpp"

#include <exception>
#include <fstream>
#include <iostream>
#include <memory_resource>

static const char* message(invoice::Error error) {
    switch (error) {
    case invoice::Error::empty: return "empty invoice";
    case invoice::Error::bad_record: return "invalid invoice line";
    case invoice::Error::too_long: return "invoice line too long";
    case invoice::Error::too_many: return "too many invoice lines";
    case invoice::Error::read_error: return "input read failed";
    case invoice::Error::none: return "no error";
    }
    return "unknown error";
}

int main(int argc, char* argv[]) {
    if (argc != 2) {
        std::cerr << "usage: invoice FILE\n";
        return 2;
    }
    try {
        std::ifstream input{argv[1], std::ios::binary};
        if (!input.is_open()) {
            std::cerr << "could not open input\n";
            return 1;
        }
        invoice::Report report{};
        invoice::Error error = invoice::Error::none;
        if (!invoice::summarize(input, *std::pmr::get_default_resource(), report, error)) {
            std::cerr << message(error) << '\n';
            return 1;
        }
        // Successful reading reached EOF, leaving eofbit/failbit set.
        // Clear only that expected state so a close failure is distinguishable.
        input.clear();
        input.close();
        if (input.fail()) {
            std::cerr << "input close failed\n";
            return 1;
        }
        std::cout << "lines=" << report.lines
                  << " total_cents=" << report.total_cents
                  << " max_line_cents=" << report.max_line_cents
                  << " discounted_lines=" << report.discounted_lines << '\n';
        return 0;
    } catch (const std::exception& ex) {
        std::cerr << "processing failed: " << ex.what() << '\n';
        return 1;
    }
}
