import argparse
import sys
from pathlib import Path


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--verbose", action="store_true")
    parser.add_argument("--name", default="world")
    parser.add_argument("-n", type=int)
    go = parser.add_subparsers(dest="command").add_parser("go")
    go.add_argument("--fast", action="store_true")
    go.add_argument("--quick", action="store_true")
    deep = go.add_subparsers(dest="nested").add_parser("deep")
    deep.add_argument("--deeper", action="store_true")
    print("hello", parser.parse_args().name)


def nohelp():
    """A program that ignores --help and writes a file."""
    Path("written-by-nohelp").write_text(" ".join(sys.argv[1:]))
    Path.home().joinpath("written-in-home").write_text("x")
