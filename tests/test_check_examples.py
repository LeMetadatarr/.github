"""Needs the package of tests/sample in the environment."""
import json
import os
import subprocess
import sys
from pathlib import Path

import pytest

CHECKER = Path(__file__).parents[1] / "scripts" / "check_examples.py"


def check(root, page, path="README.md"):
    """Write one page into a package folder, run the checker, return (result, statuses)."""
    (root / "pyproject.toml").write_text('[project]\nname = "docs-sample"\n')
    (root / path).parent.mkdir(parents=True, exist_ok=True)
    (root / path).write_text(page, encoding="utf-8")
    result = subprocess.run([sys.executable, str(CHECKER)], cwd=root, capture_output=True, text=True,
                            timeout=600)
    statuses = [line.split(" ", 1)[1] for line in result.stdout.splitlines() if line.startswith(f"{path}:")]
    return result, statuses


def block(lang, code):
    return f"```{lang}\n{code}\n```\n"


def statuses(root, page):
    return check(root, page)[1]


def test_python_output(tmp_path):
    ok = block("python", "print(4)") + "\n" + block("text", "4")
    assert statuses(tmp_path, ok) == ["ok", "ok: output of line 1"]
    result, found = check(tmp_path, block("python", "print(4)") + block("text", "5"))
    assert result.returncode == 1
    assert found[0].startswith("failed: the output differs")
    assert found[1] == "failed: output of line 1"


def test_non_zero_exit_fails_even_with_the_expected_output(tmp_path):
    page = block("python", "print(4)\nraise SystemExit(1)") + block("text", "4")
    result, found = check(tmp_path, page)
    assert result.returncode == 1
    assert found == ["failed: exit code 1", "failed: output of line 1"]


def test_broken_python(tmp_path):
    result, found = check(tmp_path, block("python", "import no_such_module"))
    assert result.returncode == 1
    assert found == ["failed: exit code 1"]


@pytest.mark.parametrize("page, expected", [
    (block("python", "print(4)") + "\nPrints:\n\n" + block("text", "5"),
     ["ok", "not checked: not directly after a python block"]),
    (block("", "docs-sample --bad"), ["not checked: no language"]),
    (block("zsh", "docs-sample --bad"), ["not checked: language zsh"]),
    ("1. Step.\n\n   " + "```bash\n   docs-sample --bad\n   ```\n", ["not checked: indented"]),
    ("Text.\n\n    docs-sample --bad\n", ["not checked: indented"]),
    ("> ```bash\n> docs-sample --bad\n> ```\n", ["not checked: blockquoted"]),
    ("```python\nprint(4)\n", ["failed: the block is not closed"]),
    ("<!--\n```bash\nhidden\n```\n-->\n", []),
])
def test_blocks_that_are_not_run(tmp_path, page, expected):
    assert statuses(tmp_path, page) == expected


@pytest.mark.parametrize("code, expected", [
    ("docs-sample --name reader", "ok"),
    ("docs-sample --nmae reader", "failed: `docs-sample --nmae reader`: --nmae is not in the --help of docs-sample"),
    ("$ docs-sample --nmae reader",
     "failed: `$ docs-sample --nmae reader`: --nmae is not in the --help of docs-sample"),
    ("docs-sample --verbose go --fast", "ok"),
    ("docs-sample --verbose go --fats",
     "failed: `docs-sample --verbose go --fats`: --fats is not in the --help of docs-sample"),
    ("docs-sample nope\ndocs-sample go", "failed: `docs-sample nope`: `docs-sample nope --help` exits 2"),
    ("docs-sample --name x/#a --nope",
     "failed: `docs-sample --name x/#a --nope`: --nope is not in the --help of docs-sample"),
    ("docs-sample go deep --deeper", "not checked: `docs-sample go deep --deeper`: "
     "--deeper is not in the --help read, and the subcommand is not clear"),
    ("docs-sample --name x go --quick", "not checked: `docs-sample --name x go --quick`: "
     "--quick is not in the --help read, and the subcommand is not clear"),
    ("docs-sample --name a  # --nope", "ok"),
    ("docs-sample -xy", "not checked: `docs-sample -xy`: short flag"),
    ("docs-sample -n5", "not checked: `docs-sample -n5`: short flag"),
    ("docs-sample --bad | cat", "not checked: `docs-sample --bad | cat`: shell operator"),
    ("git status", "not checked: `git status`: not a console command of the package"),
    ("docs-sample --name a\nuv venv", "not checked: `uv venv`: not a console command of the package"),
    ("docs-nohelp --anything", "not checked: `docs-nohelp --anything`: docs-nohelp gives no --help"),
])
def test_bash(tmp_path, code, expected):
    assert statuses(tmp_path, block("bash", code)) == [expected]


def test_nothing_is_written_in_the_checkout_or_home(tmp_path):
    home = tmp_path / "home"
    repo = tmp_path / "repo"
    home.mkdir(), repo.mkdir()
    before = os.environ.get("HOME")
    os.environ["HOME"] = str(home)
    try:
        check(repo, block("bash", "docs-nohelp --x")
              + block("python", "open('made', 'w'); from pathlib import Path; (Path.home()/'h').touch()"))
    finally:
        os.environ["HOME"] = before
    assert sorted(p.name for p in repo.iterdir()) == ["README.md", "pyproject.toml"]
    assert list(home.iterdir()) == []


def test_repo_without_docs(tmp_path):
    result, found = check(tmp_path, block("python", "pass"))
    assert result.returncode == 0 and found == ["ok"]
    assert result.stdout.splitlines()[-1] == "1 ok, 0 failed, 0 not checked"


def test_lowercase_readme(tmp_path):
    result, found = check(tmp_path, block("python", "raise SystemExit(3)"), "readme.md")
    assert result.returncode == 1 and found == ["failed: exit code 3"]


def test_subfolder(tmp_path):
    result, found = check(tmp_path, block("python", "raise SystemExit(3)"), "docs/a/b.md")
    assert result.returncode == 1 and found == ["failed: exit code 3"]


def test_requests_are_replayed(tmp_path):
    pytest.importorskip("requests")
    (tmp_path / "docs" / "fixtures").mkdir(parents=True)
    fixtures = [{"url": "https://example.invalid/a", "query": None, "status": 200, "body": {"n": 1}}]
    (tmp_path / "docs" / "fixtures" / "responses.json").write_text(json.dumps(fixtures))
    page = block("python", "import requests\nprint(requests.get('https://example.invalid/a').json())")
    missing = block("python", "import requests\nrequests.get('https://example.invalid/b')")
    assert statuses(tmp_path, page + block("text", "{'n': 1}") + missing) == [
        "ok", "ok: output of line 1", "failed: exit code 70"]


def test_network(tmp_path):
    code = "import socket\nsocket.create_connection(('1.1.1.1', 53), timeout=3)"
    result, found = check(tmp_path, block("python", code))
    if "NOT blocked" in result.stdout:
        pytest.skip("unshare -rn is not available")
    assert found == ["failed: exit code 1"]
