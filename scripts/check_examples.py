#!/usr/bin/env python
"""Check the examples of Markdown pages.

Usage: python check_examples.py [--fixtures FILE] PAGE.md [PAGE.md ...]

Run it from the root of the repository, with the Python of the environment in
which the repository is installed.

- A ``python`` block runs and must exit 0. A ``text`` block right after it is
  its expected output.
- A ``bash`` block with a ``text`` block right after it runs, and its output
  must match, when each command is a program of the environment or a plain file
  command.
- In each other ``bash`` block, a program of the environment must answer
  ``--help``, and the help must name each flag that the block uses. A program
  that does not exist fails.
- Each block or command that gets no check is listed as ``not checked``.

``requests`` calls are answered from the fixtures file, a JSON list of
``{"url", "query", "status", "body"}``. A Python process that the checker
starts cannot open a network connection. A program of another kind that an
example starts is not confined.
"""
import argparse
import os
import re
import shlex
import shutil
import subprocess
import sys
import sysconfig
import tempfile
from pathlib import Path

# Loaded by every Python process of an example, through PYTHONPATH.
GUARD = '''
import json as _json, os as _os, socket as _socket, sys as _sys

def _stop(message):
    _sys.stdout.flush()
    _sys.stderr.write("examples checker: " + message + "\\n")
    _sys.stderr.flush()
    _os._exit(70)

def _guard(name):
    real = getattr(_socket.socket, name)
    def call(sock, *args):
        if sock.family in (_socket.AF_INET, _socket.AF_INET6):
            _stop("network connection refused: %r" % (args[-1],))
        return real(sock, *args)
    setattr(_socket.socket, name, call)

for _name in ("connect", "connect_ex", "sendto"):
    _guard(_name)
_socket.getaddrinfo = lambda host, *a, **k: _stop("name lookup refused: %r" % (host,))
_socket.gethostbyname = _socket.getaddrinfo

try:
    import requests as _requests
except ImportError:
    pass
else:
    _path = _os.environ.get("CHECK_EXAMPLES_FIXTURES")
    _recorded = []
    if _path:
        with open(_path, encoding="utf-8") as _file:
            _recorded = _json.load(_file)

    def _replay(session, method, url, params=None, data=None, json=None, **kwargs):
        query = params or (json.get("variables", json) if isinstance(json, dict) else json) or data
        for entry in _recorded:
            if entry["url"] == url and entry.get("query") == query:
                response = _requests.Response()
                response.status_code = entry["status"]
                response._content = _json.dumps(entry["body"]).encode()
                response.encoding = "utf-8"
                response.url = url
                return response
        _stop("no recorded response for %s %s" % (url, query))

    _requests.Session.request = _replay
'''

FENCE = re.compile(r"^(?P<indent>[ \t]*)(?P<fence>`{3,}|~{3,})[ \t]*(?P<lang>[^\s`]*)[^\n]*\n"
                   r"(?P<body>.*?)^(?P=indent)(?P=fence)[ \t]*$", re.M | re.S)
PYTHON = {"python", "py", "python3"}
SHELL = {"bash", "sh", "shell", "console"}
OUTPUT = {"text", "output"}
PLAIN = {"cat", "cd", "echo", "export", "head", "ls", "mkdir", "printf", "sort", "tail", "true", "wc"}
UNCHECKED = PLAIN | {".", "apt", "apt-get", "cp", "curl", "deactivate", "docker", "git", "mv", "pip",
                     "rm", "source", "sudo", "uv", "wget"}
KEYWORDS = {"case", "do", "done", "elif", "else", "esac", "fi", "for", "if", "then", "until", "while",
            "{", "}"}
TIMEOUT = 120


def blocks(text):
    """Yield (line, language, code, expected output or None) for each fenced block."""
    text = re.sub(r"<!--.*?-->", lambda m: "\n" * m.group().count("\n"), text, flags=re.S)
    found = list(FENCE.finditer(text))

    def body(match):
        indent = match["indent"]
        return "".join(line[len(indent):] if line.startswith(indent) else line
                       for line in match["body"].splitlines(keepends=True))

    for i, match in enumerate(found):
        expected = None
        after = found[i + 1] if i + 1 < len(found) else None
        if after and after["lang"] in OUTPUT and not text[match.end():after.start()].strip():
            expected = body(after)
        yield text.count("\n", 0, match.start()) + 1, match["lang"].lower(), body(match), expected


def commands(code):
    """Split shell code into commands, each a list of words. Raise ValueError."""
    result, pending, heredoc = [], "", None
    for line in code.replace("\\\n", " ").splitlines():
        if heredoc:
            heredoc = None if line.strip() == heredoc else heredoc
            continue
        pending += line
        lexer = shlex.shlex(pending, posix=True, punctuation_chars=True)
        lexer.whitespace_split = True
        try:
            words = list(lexer)
        except ValueError:
            pending += "\n"
            continue
        pending = ""
        command, skip = [], False
        for i, word in enumerate(words):
            if skip:
                skip = False
            elif word and set(word) <= set("<>&") and ("<" in word or ">" in word):
                if word == "<<" and i + 1 < len(words):
                    heredoc = words[i + 1].lstrip("-")
                if command and command[-1].isdigit():
                    command.pop()
                skip = True
            elif word and set(word) <= set("&|;()"):
                result.append(command)
                command = []
            else:
                command.append(word)
        result.append(command)
    if pending:
        raise ValueError("unbalanced quote")
    cleaned = []
    for command in result:
        while command and re.match(r"[A-Za-z_]\w*=", command[0]):
            command = command[1:]
        if command:
            cleaned.append(command)
    return cleaned


def program(command):
    """Return (argv prefix, arguments) for a program of this environment, or None."""
    scripts = Path(sysconfig.get_path("scripts"))
    name = command[0]
    if name in ("python", "python3"):
        if len(command) > 2 and command[1] == "-m" and command[2] not in ("pip", "venv"):
            return [sys.executable, "-m", command[2]], command[3:]
        return None
    if name not in UNCHECKED and "/" not in name and (scripts / name).is_file():
        return [str(scripts / name)], command[1:]
    return None


def run(argv, cwd, env):
    try:
        return subprocess.run(argv, cwd=cwd, env=env, capture_output=True, text=True,
                              timeout=TIMEOUT, stdin=subprocess.DEVNULL)
    except subprocess.TimeoutExpired:
        return subprocess.CompletedProcess(argv, 124, "", f"no result after {TIMEOUT} seconds")


def check_flags(command, env):
    """Return the problems of one command, compared with the --help of its program."""
    argv, arguments = program(command)
    if "--" in arguments:
        arguments = arguments[:arguments.index("--")]
    subcommands = []
    for word in arguments:
        if word.startswith("-"):
            break
        subcommands.append(word)
    result = run([*argv, *subcommands, "--help"], None, env)
    shown = shlex.join([command[0], *command[1:len(argv)], *subcommands, "--help"])
    if result.returncode:
        return [f"`{shown}` exits {result.returncode}: {(result.stderr or result.stdout).strip()[-300:]}"
                " (a command that has no help needs its output in a text block)"]
    text = result.stdout + result.stderr
    problems = []
    for i, word in enumerate(arguments):
        if not re.match(r"--?[A-Za-z]", word):
            continue
        flag, _, value = word.partition("=")
        repeated = re.fullmatch(r"-(\w)\1+", flag)
        name = "-" + repeated[1] if repeated else flag
        if not re.search(rf"(?<![\w-]){re.escape(name)}(?![\w-])", text):
            problems.append(f"`{shown}` does not name the flag {flag}")
            continue
        choices = re.search(rf"(?<![\w-]){re.escape(name)}[ =]\{{([^}}]*)\}}", text)
        value = value or (arguments[i + 1] if i + 1 < len(arguments) else "")
        if choices and value not in choices[1].split(","):
            problems.append(f"`{shown}` does not allow {flag} {value}")
    return problems


def check_shell(code, expected, env):
    """Return (problems, not checked, number of checks) for one shell block."""
    if any(line.startswith("$ ") for line in code.splitlines()):
        code = "".join(line[2:] + "\n" for line in code.splitlines() if line.startswith("$ "))
    syntax = run(["bash", "-n", "-c", code], None, env)
    if syntax.returncode:
        return [f"bash syntax error: {syntax.stderr.strip()}"], [], 1
    try:
        parsed = commands(code)
    except ValueError as error:
        return [f"cannot read the block: {error}"], [], 1
    runnable = all(c[0] in PLAIN or program(c) for c in parsed)
    if expected is not None and runnable:
        with tempfile.TemporaryDirectory() as tmp:
            result = run(["bash", "-e", "-o", "pipefail", "-c", code], tmp, env)
        return compare(result, expected), [], 1
    problems, unchecked, checks = [], [], 0
    for command in parsed:
        shown = shlex.join(command)
        if program(command):
            checks += 1
            problems += check_flags(command, env)
        elif command[0] in UNCHECKED | KEYWORDS | {"python", "python3"} or shutil.which(command[0]):
            unchecked.append(f"`{shown}`")
        else:
            checks += 1
            problems.append(f"`{shown}`: no program named {command[0]}")
    if expected is not None:
        unchecked.append("the output block of this command block")
    return problems, unchecked, checks


def compare(result, expected):
    if result.returncode:
        return [f"exit code {result.returncode}\n{(result.stderr or result.stdout).strip()[-2000:]}"]
    if expected is None:
        return []
    got, want = ([line.rstrip() for line in text.strip().splitlines()] for text in (result.stdout, expected))
    if got != want:
        return ["the output differs\n--- expected\n" + "\n".join(want) + "\n--- got\n" + "\n".join(got)]
    return []


def main(argv=None):
    parser = argparse.ArgumentParser(description="Check the examples of Markdown pages.")
    parser.add_argument("--fixtures", default="docs/fixtures/responses.json",
                        help="recorded responses (default: %(default)s, when it exists)")
    parser.add_argument("pages", nargs="+")
    args = parser.parse_args(argv)

    checked = failed = skipped = 0
    with tempfile.TemporaryDirectory() as guard:
        Path(guard, "sitecustomize.py").write_text(GUARD, encoding="utf-8")
        home = Path(guard, "home")
        home.mkdir()
        env = {k: v for k, v in os.environ.items() if not k.lower().endswith("_proxy")}
        env.update(HOME=str(home), COLUMNS="200", PYTHONDONTWRITEBYTECODE="1",
                   PYTHONPATH=os.pathsep.join(filter(None, [guard, env.get("PYTHONPATH")])),
                   PATH=sysconfig.get_path("scripts") + os.pathsep + env.get("PATH", ""))
        fixtures = Path(args.fixtures).resolve()
        if fixtures.is_file():
            env["CHECK_EXAMPLES_FIXTURES"] = str(fixtures)
        for page in args.pages:
            for line, language, code, expected in blocks(Path(page).read_text("utf-8")):
                where = f"{page}:{line}"
                problems, unchecked, checks = [], [], 0
                if language in PYTHON:
                    with tempfile.TemporaryDirectory() as tmp:
                        Path(tmp, "example.py").write_text(code, encoding="utf-8")
                        problems, checks = compare(run([sys.executable, "example.py"], tmp, env), expected), 1
                elif language in SHELL:
                    problems, unchecked, checks = check_shell(code, expected, env)
                elif language == "pycon":
                    unchecked = ["pycon block"]
                for item in unchecked:
                    print(f"not checked {where} {item}")
                for problem in problems:
                    print(f"FAIL {where} {problem}")
                checked += checks
                skipped += len(unchecked)
                failed += bool(problems)
    print(f"{checked} checked, {failed} blocks failed, {skipped} not checked")
    return 1 if failed or not checked else 0


if __name__ == "__main__":
    sys.exit(main())
