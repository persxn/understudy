"""On the path only while a book's program runs with typed="...": shows what the reader types, as a terminal would."""
import builtins
import sys


def _input(prompt="", /):
    print(prompt, end="")
    line = sys.stdin.readline()
    if not line:
        raise EOFError("the program asks for more input than typed=\"...\" gives")
    print(line.rstrip("\n"))
    return line.rstrip("\n")


builtins.input = _input
