#include "invoice.hpp"

#include <exception>
#include <fstream>
#include <iostream>
#include <memory_resource>
#include <utility>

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

// 按值接手文件，成功时要能报告关闭失败。失败时由文件流析构清理。
static int process(std::ifstream input) {
    invoice::Report report;
    invoice::Error error{};
    if (!invoice::summarize(input, *std::pmr::get_default_resource(), report, error)) {
        std::cerr << message(error) << '\n';
        return 1;
    }
    input.clear(); // summarize 返回成功，已确认是正常读尽。
    input.close();
    if (input.fail()) {
        std::cerr << "input close failed\n";
        return 1;
    }
    if (!invoice::publish(std::cout, report)) {
        std::cerr << "output failed\n";
        return 1;
    }
    return 0;
}

int main(int argc, char* argv[]) {
    if (argc != 2) {
        std::cerr << "usage: invoice FILE\n";
        return 2;
    }
    try {
        std::ifstream file{argv[1], std::ios::binary};
        if (!file.is_open()) {
            std::cerr << "could not open input\n";
            return 1;
        }
        return process(std::move(file));
    } catch (const std::exception& ex) {
        std::cerr << "processing failed: " << ex.what() << '\n';
        return 1;
    }
}
