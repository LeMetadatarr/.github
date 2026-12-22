import json
import subprocess
import sys
from pathlib import Path

CHECKER = Path(__file__).parents[1] / "scripts" / "check_examples.py"


def check(tmp_path, page, fixtures=None):
    (tmp_path / "page.md").write_text(page, encoding="utf-8")
    if fixtures is not None:
        (tmp_path / "docs" / "fixtures").mkdir(parents=True)
        (tmp_path / "docs" / "fixtures" / "responses.json").write_text(json.dumps(fixtures))
    return subprocess.run([sys.executable, str(CHECKER), "page.md"], cwd=tmp_path,
                          capture_output=True, text=True, timeout=300)


def block(language, code, output=None):
    text = f"```{language}\n{code}\n```\n"
    return text if output is None else f"{text}\n```text\n{output}\n```\n"


def test_good_page_passes(tmp_path):
    result = check(tmp_path, block("python", "print(2 + 2)", "4")
                   + block("bash", "python -m json.tool --sort-keys in.json out.json"))
    assert result.returncode == 0, result.stdout
    assert "2 checked, 0 blocks failed, 0 not checked" in result.stdout


def test_broken_python_fails(tmp_path):
    result = check(tmp_path, block("python", "import no_such_module"))
    assert result.returncode == 1
    assert "ModuleNotFoundError" in result.stdout


def test_broken_output_fails(tmp_path):
    result = check(tmp_path, block("python", "print(2 + 2)", "5"))
    assert result.returncode == 1
    assert "the output differs" in result.stdout


def test_broken_bash_flag_fails(tmp_path):
    result = check(tmp_path, block("bash", "python -m json.tool --sort-kez"))
    assert result.returncode == 1
    assert "does not name the flag --sort-kez" in result.stdout


def test_broken_flag_in_indented_block_fails(tmp_path):
    result = check(tmp_path, "1. Step.\n\n   ```bash\n   python -m json.tool --sort-kez\n   ```\n")
    assert result.returncode == 1


def test_unknown_program_fails(tmp_path):
    result = check(tmp_path, block("bash", "no-such-program-here --list"))
    assert result.returncode == 1
    assert "no program named no-such-program-here" in result.stdout


def test_bash_syntax_error_fails(tmp_path):
    assert check(tmp_path, block("bash", "echo 'unbalanced")).returncode == 1


def test_broken_bash_output_fails(tmp_path):
    assert check(tmp_path, block("bash", "echo one", "two")).returncode == 1
    assert check(tmp_path, block("bash", "echo one", "one")).returncode == 0


def test_install_command_is_listed(tmp_path):
    result = check(tmp_path, block("python", "pass")
                   + block("bash", "git clone https://example.invalid/x\nuv pip install ."))
    assert result.returncode == 0, result.stdout
    assert "not checked page.md:4 `git clone https://example.invalid/x`" in result.stdout
    assert "not checked page.md:4 `uv pip install .`" in result.stdout


def test_page_with_nothing_to_check_fails(tmp_path):
    assert check(tmp_path, block("bash", "uv venv")).returncode == 1


def test_network_is_refused(tmp_path):
    code = ("import socket\ntry:\n    socket.create_connection(('example.com', 80))\n"
            "except BaseException:\n    pass")
    result = check(tmp_path, block("python", code))
    assert result.returncode == 1
    assert "refused" in result.stdout


def test_network_is_refused_in_a_child_process(tmp_path):
    code = ("import subprocess, sys\nsubprocess.run([sys.executable, '-c', "
            "'import socket; socket.socket().connect((\"127.0.0.1\", 9))'], check=True)")
    result = check(tmp_path, block("python", code))
    assert result.returncode == 1
    assert "network connection refused" in result.stdout


def test_requests_are_replayed(tmp_path):
    import pytest
    pytest.importorskip("requests")
    page = block("python", "import requests\nprint(requests.get('https://example.invalid/a').json())",
                 "{'n': 1}")
    fixtures = [{"url": "https://example.invalid/a", "query": None, "status": 200, "body": {"n": 1}}]
    result = check(tmp_path, page, fixtures)
    assert result.returncode == 0, result.stdout
    missing = check(tmp_path, block("python", "import requests\nrequests.get('https://example.invalid/b')"))
    assert missing.returncode == 1
    assert "no recorded response" in missing.stdout
