#!/usr/bin/env python
"""List each code block of README.md and docs/**/*.md as ok, failed or not checked.

Run it in the root of the repository, with the Python of the environment in
which the repository is installed. A ``python`` block runs, and a ``text``
block directly after it is its expected output. A ``bash`` line that starts with
a console command of the package gets its ``--long`` flags compared with
``--help``; nothing else in bash is checked. Examples run in a scratch folder
that is also HOME. ``requests`` calls are answered from
docs/fixtures/responses.json. ``unshare -rn`` removes the network where the
system allows it, and the first output line says whether it did.
"""
import argparse
import json
import os
import re
import shlex
import shutil
import subprocess
import sys
import sysconfig
import tempfile
from importlib import metadata
from pathlib import Path

# Loaded by each Python process of an example, through PYTHONPATH.
REPLAY = '''
import json, os, sys
try:
    import requests
except ImportError:
    requests = None
if requests and os.environ.get("CHECK_EXAMPLES_FIXTURES"):
    with open(os.environ["CHECK_EXAMPLES_FIXTURES"], encoding="utf-8") as file:
        recorded = json.load(file)

    def replay(session, method, url, params=None, data=None, json=None, **kwargs):
        body = json.get("variables", json) if isinstance(json, dict) else json
        for entry in recorded:
            if entry["url"] == url and entry.get("query") == (params or body or data):
                response = requests.Response()
                response.status_code, response.url, response.encoding = entry["status"], url, "utf-8"
                response._content = __import__("json").dumps(entry["body"]).encode()
                return response
        sys.stdout.flush()
        print("no recorded response for", url, params or body or data, file=sys.stderr, flush=True)
        os._exit(70)  # an example cannot catch this

    requests.Session.request = replay
'''
FENCE = re.compile(r"([ \t>]*)(`{3,}|~{3,})(.*)")
OK, FAILED, NOT_CHECKED = "ok", "failed", "not checked"


def blocks(text):
    """Yield one dict for each code block: line, prefix, lang, body, closed, follows."""
    block, comment, previous, blank = None, False, None, True
    for number, line in enumerate(text.splitlines(), 1):
        if block:
            inner = re.sub(r"^ {0,3}(> ?)+", "", line) if ">" in block["prefix"] else line
            end = FENCE.fullmatch(inner)
            if end and not end[1].strip() and end[2].startswith(block["fence"]) and not end[3].strip():
                yield block
                previous, block, blank = block, None, False
            else:
                block["body"] += inner + "\n"
            continue
        if comment or line.lstrip().startswith("<!--"):
            comment = "-->" not in line
            continue
        start = FENCE.fullmatch(line)
        if start and not (start[2][0] == "`" and "`" in start[3]):
            words = start[3].split()
            block = {"line": number, "prefix": start[1], "fence": start[2], "body": "", "closed": True,
                     "lang": words[0].lower() if words else "", "follows": previous}
        elif blank and re.match(r"( {4}|\t)(?![-*+] |\d+\. )\S", line):
            yield {"line": number, "prefix": line[:4], "fence": "", "body": "", "closed": True,
                   "lang": "", "follows": None}
        if line.strip():
            previous = None
        blank = not line.strip()
    if block:
        block["closed"] = False
        yield block


class Runner:
    """Runs examples in scratch folders, without the network where possible."""
    def __init__(self, scratch, commands, require_offline):
        self.scratch, self.commands = scratch, commands
        probe = shutil.which("unshare") and subprocess.run(["unshare", "-rn", "true"], capture_output=True)
        self.wrap = ["unshare", "-rn", "--"] if probe and probe.returncode == 0 else []
        if require_offline and not self.wrap:
            sys.exit("unshare -rn is not available, and --require-offline is set")
        Path(scratch, "sitecustomize.py").write_text(REPLAY, encoding="utf-8")
        self.env = {k: v for k, v in os.environ.items() if not k.lower().endswith("_proxy")}
        for name in ("HOME", "TMPDIR", "XDG_CACHE_HOME", "XDG_CONFIG_HOME", "XDG_DATA_HOME",
                     "XDG_STATE_HOME", "XDG_RUNTIME_DIR"):
            self.env[name] = str(Path(scratch, name.lower()))
            os.mkdir(self.env[name], 0o700)
        self.env.update(COLUMNS="200", PYTHONDONTWRITEBYTECODE="1", PYTHONPATH=scratch,
                        PATH=sysconfig.get_path("scripts") + os.pathsep + self.env.get("PATH", ""))
        fixtures = Path("docs/fixtures/responses.json").resolve()
        if fixtures.is_file():
            self.env["CHECK_EXAMPLES_FIXTURES"] = str(fixtures)

    def run(self, argv):
        """Return (exit code, stdout, stderr) of a command in a new scratch folder."""
        try:
            done = subprocess.run(self.wrap + argv, cwd=tempfile.mkdtemp(dir=self.scratch), env=self.env,
                                  capture_output=True, text=True, errors="replace", timeout=120,
                                  stdin=subprocess.DEVNULL)
        except subprocess.TimeoutExpired:
            return 124, "", "no result after 120 seconds"
        return done.returncode, done.stdout, done.stderr

    def python(self, code, expected):
        status, out, err = self.run([sys.executable, "-c", code])
        if status:
            return FAILED, f"exit code {status}\n{(err or out).strip()[-1500:]}"
        if expected is not None:
            got, want = ([x.rstrip() for x in t.strip().splitlines()] for t in (out, expected))
            if got != want:
                return FAILED, "\n".join(["the output differs", "--- expected", *want, "--- got", *got])
        return OK, ""

    def line(self, line):
        """Return (status, reason) for one line of a bash block."""
        if re.search(r"[|;&<>`]|\$\(", line):
            return NOT_CHECKED, "shell operator"
        try:
            words = shlex.split(line)
        except ValueError:
            return NOT_CHECKED, "unbalanced quote"
        words = words[:next((i for i, w in enumerate(words) if w.startswith("#")), len(words))]
        if not words or words[0] not in self.commands:
            return NOT_CHECKED, "not a console command of the package"
        command = str(Path(sysconfig.get_path("scripts"), words[0]))
        sub = next((w for w in words[1:] if not w.startswith("-")), None)
        help_text = ""
        for argv in [[command]] + ([[command, sub]] if sub else []):
            status, out, err = self.run([*argv, "--help"])
            if status == 0 and re.search(r"usage|--help", out + err, re.I):
                help_text += out + err
            elif status and help_text and sub == words[1]:
                return FAILED, f"`{words[0]} {sub} --help` exits {status}"
        if not help_text:
            return NOT_CHECKED, f"{words[0]} gives no --help"
        flags = words[1:words.index("--")] if "--" in words else words[1:]
        for flag in (w.split("=")[0] for w in flags if w.startswith("--")):
            if not re.search(rf"(?<![\w-]){re.escape(flag)}(?![\w-])", help_text):
                if sum(not w.startswith("-") for w in flags) > 1:
                    return NOT_CHECKED, f"{flag} is not in the --help read, and the subcommand is not clear"
                return FAILED, f"{flag} is not in the --help of {words[0]}"
        if any(re.match(r"-[^-]", w) for w in flags):
            return NOT_CHECKED, "short flag"
        return OK, ""

    def bash(self, code):
        lines = [x.strip() for x in code.replace("\\\n", " ").splitlines()]
        results = [(x, *self.line(x[2:] if x.startswith("$ ") else x)) for x in lines if x and x[0] != "#"]
        for status in (FAILED, NOT_CHECKED):
            found = [f"`{x}`: {why}" for x, got, why in results if got == status]
            if found:
                return status, "; ".join(found)
        return (OK, "") if results else (NOT_CHECKED, "no command")


def check_page(page, runner):
    """Return sorted (line, (status, reason)) for the blocks of one page."""
    found = list(blocks(page.read_text("utf-8")))
    results = {}
    for i, block in enumerate(found):
        lang, after = block["lang"], found[i + 1] if i + 1 < len(found) else None
        if not block["closed"]:
            result = FAILED, "the block is not closed"
        elif ">" in block["prefix"]:
            result = NOT_CHECKED, "blockquoted"
        elif block["prefix"]:
            result = NOT_CHECKED, "indented"
        elif block["line"] in results:
            continue
        elif lang == "python":
            output = after if after and after["follows"] is block and after["lang"] == "text" \
                and after["closed"] and not after["prefix"] else None
            result = runner.python(block["body"], output and output["body"])
            if output:
                results[output["line"]] = result[0], f"output of line {block['line']}"
        elif lang == "bash":
            result = runner.bash(block["body"])
        elif lang == "text":
            result = NOT_CHECKED, "not directly after a python block"
        else:
            result = NOT_CHECKED, f"language {lang}" if lang else "no language"
        results[block["line"]] = result
    return sorted(results.items())


def package_commands():
    """Console commands of the package that pyproject.toml in this folder names."""
    try:
        name = re.search(r'^\[project\][^\[]*?^name\s*=\s*["\']([^"\']+)', Path("pyproject.toml").read_text(), re.M)[1]
        return {e.name for e in metadata.distribution(name).entry_points if e.group == "console_scripts"}
    except (OSError, TypeError, metadata.PackageNotFoundError):
        sys.exit("run this in the root of an installed package: no pyproject.toml name, or not installed")


def main():
    parser = argparse.ArgumentParser(description="Check the code blocks of README.md and docs/.")
    parser.add_argument("--require-offline", action="store_true", help="fail when the network cannot be blocked")
    args = parser.parse_args()
    readme = [p for p in Path().iterdir() if p.name.lower() == "readme.md"]
    pages = [p for p in (*readme, *sorted(Path("docs").rglob("*.md"))) if p.is_file()]
    if not pages:
        sys.exit("no README.md and no docs/")
    counts = {OK: 0, FAILED: 0, NOT_CHECKED: 0}
    with tempfile.TemporaryDirectory() as scratch:
        runner = Runner(scratch, package_commands(), args.require_offline)
        print("network blocked with unshare -rn" if runner.wrap else "the network was NOT blocked")
        for page in pages:
            for line, (status, reason) in check_page(page, runner):
                counts[status] += 1
                print(f"{page}:{line} {status}" + (f": {reason}" if reason else ""))
    print(f"{counts[OK]} ok, {counts[FAILED]} failed, {counts[NOT_CHECKED]} not checked")
    return 1 if counts[FAILED] else 0


if __name__ == "__main__":
    sys.exit(main())
