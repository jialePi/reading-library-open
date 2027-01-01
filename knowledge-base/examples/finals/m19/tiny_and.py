"""Tiny + short-circuit &&. Search for M19 to locate changes to Tiny and the P3 compiler."""

import re
import sys
from dataclasses import dataclass


class LanguageError(Exception):
    def __init__(self, phase, position, message):
        super().__init__(f"{phase} at character {position}: {message}")
        self.phase, self.position, self.message = phase, position, message


@dataclass(frozen=True)
class Token:
    kind: str
    text: str
    position: int


def scan(source):
    tokens = []
    # M19: 吞掉连续两个 &，单个 & 仍报词法错误。
    pattern = r"&&|==|[0-9]+|[A-Za-z_][A-Za-z_0-9]*|[ \t\r\n]+|."
    for match in re.finditer(pattern, source, re.DOTALL):
        word = match.group()
        if word in (" ", "\t", "\r", "\n") or (len(word) > 1 and word.isspace()):
            continue
        if word[0].isdigit() and word[0].isascii():
            kind = "NUMBER"
        elif re.fullmatch(r"[A-Za-z_][A-Za-z_0-9]*", word):
            kind = {"let": "LET", "print": "PRINT", "true": "TRUE",
                    "false": "FALSE", "if": "IF", "then": "THEN",
                    "else": "ELSE"}.get(word, "NAME")
        elif word in ("==", "&&") or word in "+-*/(){}=;":
            kind = word
        else:
            raise LanguageError("lex", match.start(), f"unknown character {word!r}")
        tokens.append(Token(kind, word, match.start()))
    tokens.append(Token("EOF", "", len(source)))
    return tokens


class Parser:
    def __init__(self, tokens):
        self.tokens, self.index = tokens, 0

    def peek(self):
        return self.tokens[self.index]

    def take(self, kind):
        token = self.peek()
        if token.kind != kind:
            raise LanguageError("parse", token.position, f"expected {kind}, found {token.kind}")
        self.index += 1
        return token

    def program(self):
        statements = []
        while self.peek().kind != "EOF":
            statements.append(self.statement())
        return statements

    def statement(self):
        kind = self.peek().kind
        if kind == "LET":
            self.take("LET")
            name = self.take("NAME")
            self.take("=")
            value = self.expression()
            self.take(";")
            return ("let", name.text, name.position, value)
        if kind == "PRINT":
            self.take("PRINT")
            value = self.expression()
            self.take(";")
            return ("print", value)
        if kind == "{":
            self.take("{")
            body = []
            while self.peek().kind not in ("}", "EOF"):
                body.append(self.statement())
            self.take("}")
            return ("block", body)
        raise LanguageError("parse", self.peek().position, "expected statement")

    def expression(self, minimum=0):
        token = self.peek()
        if token.kind == "NUMBER":
            self.take("NUMBER")
            left = ("num", int(token.text), token.position)
        elif token.kind in ("TRUE", "FALSE"):
            self.take(token.kind)
            left = ("bool", token.kind == "TRUE", token.position)
        elif token.kind == "NAME":
            self.take("NAME")
            left = ("var", token.text, token.position)
        elif token.kind == "-":
            self.take("-")
            left = ("neg", self.expression(30), token.position)
        elif token.kind == "IF":
            self.take("IF")
            condition = self.expression()
            self.take("THEN")
            when_true = self.expression()
            self.take("ELSE")
            when_false = self.expression()
            left = ("if", condition, when_true, when_false, token.position)
        elif token.kind == "(":
            self.take("(")
            left = self.expression()
            self.take(")")
        else:
            raise LanguageError("parse", token.position, "expected expression")

        # M19: && 的优先级低于 ==，连续的 && 从左往右结合。
        powers = {"&&": (3, 4), "==": (5, 6), "+": (10, 11), "-": (10, 11),
                  "*": (20, 21), "/": (20, 21)}
        while self.peek().kind in powers:
            operator = self.peek().kind
            left_power, right_power = powers[operator]
            if left_power < minimum:
                break
            operator_token = self.take(operator)
            left = (operator, left, self.expression(right_power), operator_token.position)
        return left


def parse(source):
    return Parser(scan(source)).program()


def type_of(expression, scopes):
    """Syntax-directed checker for the same AST consumed by evaluate()."""
    kind = expression[0]
    if kind == "num":
        return "Num"
    if kind == "bool":
        return "Bool"
    if kind == "var":
        for scope in reversed(scopes):
            if expression[1] in scope:
                return scope[expression[1]]
        raise LanguageError("type", expression[2], f"unknown name {expression[1]}")
    if kind == "neg":
        actual = type_of(expression[1], scopes)
        if actual != "Num":
            raise LanguageError("type", expression[2], "unary - requires Num")
        return "Num"
    if kind == "if":
        condition = type_of(expression[1], scopes)
        left = type_of(expression[2], scopes)
        right = type_of(expression[3], scopes)
        if condition != "Bool":
            raise LanguageError("type", expression[4], "if condition requires Bool")
        if left != right:
            raise LanguageError("type", expression[4], "if branches need the same type")
        return left
    # M19: 左边常量为假也要检查右子树。
    if kind == "&&":
        left = type_of(expression[1], scopes)
        right = type_of(expression[2], scopes)
        if left != "Bool" or right != "Bool":
            raise LanguageError("type", expression[3], "&& requires two Bool operands")
        return "Bool"
    if kind in ("+", "-", "*", "/", "=="):
        left = type_of(expression[1], scopes)
        right = type_of(expression[2], scopes)
        if left != "Num" or right != "Num":
            raise LanguageError("type", expression[3], f"{kind} requires two Num operands")
        return "Bool" if kind == "==" else "Num"
    raise AssertionError(kind)


def check_types(statements, scopes=None):
    """Check every statement, including branches not chosen at run time."""
    if scopes is None:
        scopes = [{}]
    for statement in statements:
        kind = statement[0]
        if kind == "let":
            name, position, expression = statement[1:]
            if name in scopes[-1]:
                raise LanguageError("type", position, f"duplicate name {name}")
            inferred = type_of(expression, scopes)  # RHS sees the outer binding.
            scopes[-1][name] = inferred
        elif kind == "print":
            type_of(statement[1], scopes)
        elif kind == "block":
            scopes.append({})
            try:
                check_types(statement[1], scopes)
            finally:
                scopes.pop()
        else:
            raise AssertionError(kind)
    return scopes


def evaluate(expression, scopes):
    kind = expression[0]
    if kind == "num":
        return expression[1]
    if kind == "bool":
        return expression[1]
    if kind == "var":
        for scope in reversed(scopes):
            if expression[1] in scope:
                return scope[expression[1]]
        raise LanguageError("semantic", expression[2], f"unknown name {expression[1]}")
    if kind == "neg":
        return -evaluate(expression[1], scopes)
    if kind == "if":
        branch = expression[2] if evaluate(expression[1], scopes) else expression[3]
        return evaluate(branch, scopes)
    # M19: 短路判断必须发生在通用二元运算求右值之前。
    if kind == "&&":
        if not evaluate(expression[1], scopes):
            return False
        return evaluate(expression[2], scopes)
    left = evaluate(expression[1], scopes)
    right = evaluate(expression[2], scopes)
    if kind == "==":
        return left == right
    if kind == "/":
        if not right:
            raise LanguageError("runtime", expression[3], "division by zero")
        return left // right
    return {"+": lambda: left + right, "-": lambda: left - right,
            "*": lambda: left * right}[kind]()


def execute(statements, scopes, output):
    for statement in statements:
        kind = statement[0]
        if kind == "let":
            name, position, expression = statement[1:]
            if name in scopes[-1]:
                raise LanguageError("semantic", position, f"duplicate name {name}")
            value = evaluate(expression, scopes)  # RHS sees outer scope before new binding.
            scopes[-1][name] = value
        elif kind == "print":
            output.append(evaluate(statement[1], scopes))
        elif kind == "block":
            scopes.append({})
            try:
                execute(statement[1], scopes, output)
            finally:
                scopes.pop()
        else:
            raise AssertionError(kind)


def run(source):
    statements = parse(source)  # Lexical and syntax errors precede all execution.
    check_types(statements)  # Reject all static errors before any statement executes.
    output = []
    execute(statements, [{}], output)
    return output  # A semantic error prevents the CLI from printing partial output.


def compile_tree(statements):
    code = []

    def emit(op, arg=None):
        code.append((op, arg))
        return len(code)-1

    def patch(i):
        code[i] = (code[i][0], len(code))

    def expr(e):
        kind = e[0]
        if kind in ("num", "bool", "var"):
            emit("LOAD" if kind == "var" else "PUSH", e[1])
        elif kind == "neg":
            expr(e[1])
            emit("NEG")
        # M19: JFALSE 会弹出条件。跳到假分支后需要重新压入 false。
        elif kind == "&&":
            expr(e[1])
            on_false = emit("JFALSE")
            expr(e[2])
            done = emit("JUMP")
            patch(on_false)
            emit("PUSH", False)
            patch(done)
        elif kind == "if":
            expr(e[1])
            on_false = emit("JFALSE")
            expr(e[2])
            done = emit("JUMP")
            patch(on_false)
            expr(e[3])
            patch(done)
        else:
            expr(e[1])
            expr(e[2])
            emit(kind, e[3])

    def body(stmts):
        for s in stmts:
            if s[0] == "block":
                emit("ENTER")
                body(s[1])
                emit("LEAVE")
            elif s[0] == "let":
                expr(s[3])
                emit("LET", s[1])
            else:
                expr(s[1])
                emit("PRINT")

    body(statements)
    return code


if __name__ == "__main__":
    if len(sys.argv) != 2:
        print("usage: tiny_language.py 'program'", file=sys.stderr)
        raise SystemExit(2)
    try:
        values = run(sys.argv[1])
    except LanguageError as error:
        print(error, file=sys.stderr)
        raise SystemExit(2)
    for value in values:
        print(str(value).lower() if type(value) is bool else value)
