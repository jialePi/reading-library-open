# P3 移植参考解

[回题面](../知识体系补全/P3-native.md)

## M17

栈为 `[9] → [9,4] → [9,4,1] → [9,3] → [6]`。峰值为 3，改成 2 格时第三个数字就会失败。输入切片来自参数字符串，局部向量有自己的存储，修改后者不会改变输入。

```rust
use std::env;

#[derive(Debug)]
enum Fault { Word, Capacity, Budget, Underflow, Depth }

fn compute(text: &str) -> Result<i32, Fault> {
    let mut stack = Vec::with_capacity(8);
    for (i, word) in text.split(|c: char| c.is_ascii_whitespace() || c == '\x0b')
                         .filter(|s| !s.is_empty()).enumerate() {
        if i >= 64 { return Err(Fault::Budget); }
        match word {
            "+" | "-" => {
                let b = stack.pop().ok_or(Fault::Underflow)?;
                let a = stack.pop().ok_or(Fault::Underflow)?;
                stack.push(if word == "+" { a + b } else { a - b });
            }
            _ if word.len() == 1 && word.as_bytes()[0].is_ascii_digit() => {
                if stack.len() == 8 { return Err(Fault::Capacity); }
                stack.push(i32::from(word.as_bytes()[0] - b'0'));
            }
            _ => return Err(Fault::Word),
        }
    }
    if stack.len() != 1 { return Err(Fault::Depth); }
    Ok(stack[0])
}

fn main() {
    let args: Vec<String> = env::args().collect();
    if args.len() == 2 {
        if let Ok(v) = compute(&args[1]) {
            println!("{v}");
            return;
        }
    }
    std::process::exit(2);
}
```

## M18

`9 4 - 1 -` 依次留下 9、4、5、1、4 作为栈顶，最终为 4。删除元素使其生存期结束，即使缓冲区尚在，指向该对象的引用也不能继续使用。若复制向量，两个向量的整数元素独立。DUP 需要当前深度在 1 至 7，且复制后整数运算须继续检查范围。

```cpp
#include <iostream>
#include <sstream>
#include <string>
#include <vector>

int main(int argc, char** argv) {
    if (argc != 2) return 2;
    std::istringstream in(argv[1]);
    std::vector<int> stack;
    std::string word;
    int count = 0;
    while (in >> word) {
        if (++count > 64) return 2;
        if (word == "+" || word == "-") {
            if (stack.size() < 2) return 2;
            int right = stack.back();
            stack.pop_back();
            stack.back() += word == "+" ? right : -right;
        } else {
            if (word.size()!=1 || word[0]<'0' || word[0]>'9' || stack.size()==8) return 2;
            stack.push_back(word[0]-'0');
        }
    }
    if (stack.size()!=1) return 2;
    std::cout << stack.back() << '\n';
}
```
