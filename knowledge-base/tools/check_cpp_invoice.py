"""Compile the three-file invoice and check process and exception boundaries."""

import json
from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory

ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / "examples" / "cpp_invoice"
FLAGS = ["c++", "-std=c++20", "-Wall", "-Wextra", "-Werror", "-pedantic"]

HARNESS = r'''
#include "invoice.hpp"
#include "invoice.hpp" // Header guard in the same translation unit.
#include <cassert>
#include <ios>
#include <memory_resource>
#include <new>
#include <sstream>
#include <stdexcept>
#include <streambuf>
#include <string>

class Memory : public std::pmr::memory_resource {
public:
    int active = 0, calls = 0, fail_on = 0;
private:
    void* do_allocate(std::size_t bytes, std::size_t align) override {
        ++calls;
        if (fail_on == calls) throw std::bad_alloc{};
        void* p = std::pmr::get_default_resource()->allocate(bytes, align);
        ++active;
        return p;
    }
    void do_deallocate(void* p, std::size_t bytes, std::size_t align) override {
        --active;
        std::pmr::get_default_resource()->deallocate(p, bytes, align);
    }
    bool do_is_equal(const std::pmr::memory_resource& other) const noexcept override {
        return this == &other;
    }
};

class FaultBuffer : public std::streambuf {
    std::string bytes_;
    std::size_t pos_ = 0, fail_at_;
    char current_{};
public:
    FaultBuffer(std::string bytes, std::size_t fail_at)
        : bytes_(std::move(bytes)), fail_at_(fail_at) {}
protected:
    int_type underflow() override {
        if (gptr() && gptr() < egptr()) return traits_type::to_int_type(*gptr());
        if (pos_ == fail_at_) throw std::runtime_error("injected read failure");
        if (pos_ == bytes_.size()) return traits_type::eof();
        current_ = bytes_[pos_++];
        setg(&current_, &current_, &current_ + 1);
        return traits_type::to_int_type(current_);
    }
};

static bool unchanged(const invoice::Report& report) {
    return report.lines == 77 && report.total_cents == 88 &&
           report.max_line_cents == 99 && report.discounted_lines == 66;
}

int main() {
    Memory memory;
    invoice::Report report{77, 88, 99, 66};
    invoice::Error error = invoice::Error::none;
    {
        std::istringstream input{"9:125\n10:125\n11:125"};
        assert(invoice::summarize(input, memory, report, error));
        assert(report.lines == 3 && report.total_cents == 3487 &&
               report.max_line_cents == 1237 && report.discounted_lines == 2);
        assert(error == invoice::Error::none && memory.active == 0);
    }
    report = {77, 88, 99, 66};
    memory.calls = 0;
    memory.fail_on = 2; // second vector growth, after one parsed line
    {
        std::istringstream input{"9:125\n10:125\n"};
        bool caught = false;
        try { invoice::summarize(input, memory, report, error); }
        catch (const std::bad_alloc&) { caught = true; }
        assert(caught && memory.calls == 2 && memory.active == 0 && unchanged(report));
    }
    memory.fail_on = 0;
    memory.calls = 0;
    {
        std::istringstream input{"9:125\nBAD\n"};
        assert(!invoice::summarize(input, memory, report, error));
        assert(error == invoice::Error::bad_record && memory.active == 0 && unchanged(report));
    }
    {
        FaultBuffer bytes{"9:125\n10:125\n", 8};
        std::istream input{&bytes};
        assert(!invoice::summarize(input, memory, report, error));
        assert(error == invoice::Error::read_error && input.bad() &&
               memory.active == 0 && unchanged(report));
    }
    {
        FaultBuffer bytes{"9:125\n10:125\n", 8};
        std::istream input{&bytes};
        input.exceptions(std::ios::badbit);
        bool caught = false;
        try { invoice::summarize(input, memory, report, error); }
        catch (const std::exception&) { caught = true; }
        assert(caught && input.bad() && memory.active == 0 && unchanged(report));
    }
    return 0;
}
'''


def run(command):
    return subprocess.run(command, capture_output=True, text=True, timeout=10)


with TemporaryDirectory() as directory:
    temp = Path(directory)
    program = temp / "invoice"
    built = run(FLAGS + [str(SOURCE / "main.cpp"), str(SOURCE / "invoice.cpp"),
                         "-o", str(program)])
    assert built.returncode == 0, built.stderr

    def case(name, data, code, output, error=""):
        path = temp / name
        path.write_bytes(data)
        result = run([str(program), str(path)])
        assert result.returncode == code, (name, result.returncode, result.stderr)
        assert result.stdout == output, (name, result.stdout)
        if error:
            assert error in result.stderr, (name, result.stderr)

    case("normal", b"9:125\n10:125\n11:125", 0,
         "lines=3 total_cents=3487 max_line_cents=1237 discounted_lines=2\n")
    case("bounds", b"1:1\n100:100000\n", 0,
         "lines=2 total_cents=9000001 max_line_cents=9000000 discounted_lines=1\n")
    case("long_valid", b"0" * 25 + b"1:00001\n", 0,
         "lines=1 total_cents=1 max_line_cents=1 discounted_lines=0\n")

    bad = [
        ("empty", b"", "empty invoice"),
        ("blank", b"1:2\n\n", "invalid invoice"),
        ("trailing_text", b"1:2\n2:3x\n", "invalid invoice"),
        ("missing_colon", b"1:2\n5\n", "invalid invoice"),
        ("extra_colon", b"1:2:3\n", "invalid invoice"),
        ("zero", b"0:2\n", "invalid invoice"),
        ("price_high", b"1:100001\n", "invalid invoice"),
        ("quantity_high", b"101:1\n", "invalid invoice"),
        ("sign", b"+1:2\n", "invalid invoice"),
        ("space", b"1: 2\n", "invalid invoice"),
        ("crlf", b"1:2\r\n", "invalid invoice"),
        ("nul", b"1:2\x00\n", "invalid invoice"),
        ("length", b"0" * 33 + b"\n", "too long"),
        ("count", b"1:1\n" * 101, "too many"),
    ]
    for name, data, message in bad:
        case(name, data, 1, "", message)

    missing = run([str(program), str(temp / "not-here")])
    assert missing.returncode == 1 and missing.stdout == "" and "could not open" in missing.stderr
    usage = run([str(program)])
    assert usage.returncode == 2 and usage.stdout == "" and "usage:" in usage.stderr

    harness = temp / "harness.cpp"
    harness.write_text(HARNESS)
    harness_program = temp / "harness"
    built = run(FLAGS + ["-I", str(SOURCE), str(harness),
                         str(SOURCE / "invoice.cpp"), "-o", str(harness_program)])
    assert built.returncode == 0, built.stderr
    checked = run([str(harness_program)])
    assert checked.returncode == 0, checked.stderr
    print(json.dumps({"valid_process_cases": 3, "invalid_file_cases": len(bad),
                      "missing_file": "rejected", "usage": "rejected",
                      "allocator_failure_after_one_record": "released_and_output_unchanged",
                      "read_failure_plain_and_throwing": "released_and_output_unchanged",
                      "sample_total_cents": 3487}, sort_keys=True))
