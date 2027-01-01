"""Execute the small instruction set emitted by a P3 submission."""
from tiny_language import LanguageError


def execute(code, trace=None):
    """Use only with trusted exercise programs. Jump targets are absolute PCs."""
    stack, frames, output = [], [{}], []
    pc = 0
    while pc < len(code):
        op, arg = code[pc]
        if trace is not None:
            trace.append((pc, op, arg, stack.copy()))
        pc += 1
        if op == "PUSH":
            stack.append(arg)
        elif op == "LOAD":
            stack.append(next(scope[arg] for scope in reversed(frames) if arg in scope))
        elif op == "LET":
            frames[-1][arg] = stack.pop()
        elif op == "ENTER":
            frames.append({})
        elif op == "LEAVE":
            frames.pop()
        elif op == "PRINT":
            output.append(stack.pop())
        elif op == "NEG":
            stack[-1] = -stack[-1]
        elif op in ("JUMP", "JFALSE"):
            if type(arg) is not int or not pc <= arg <= len(code):
                raise ValueError("expected a forward target")
            if op == "JUMP" or not stack.pop():
                pc = arg
        elif op in ("+", "-", "*", "/", "=="):
            right, left = stack.pop(), stack.pop()
            if op == "/" and right == 0:
                raise LanguageError("runtime", arg, "division by zero")
            stack.append({"+": lambda: left+right, "-": lambda: left-right,
                          "*": lambda: left*right, "/": lambda: left//right,
                          "==": lambda: left == right}[op]())
        else:
            raise ValueError(f"unknown instruction {op}")
    if stack or len(frames) != 1:
        raise ValueError("unbalanced stacks")
    return output
