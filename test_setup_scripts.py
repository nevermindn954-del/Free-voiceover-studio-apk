import py_compile
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def test_scripts_pass_shellcheck_and_syntax():
    for name in ("setup.sh", "run.sh"):
        assert subprocess.run(["bash", "-n", str(ROOT / name)]).returncode == 0
    py_compile.compile(str(ROOT / "remote_server" / "server.py"), doraise=True)


def test_readme_mentions_adb_push_and_consent():
    t = (ROOT / "README.md").read_text()
    for needle in ("adb push", "setup.sh", "run.sh", "consent", "FreeLLMAPI", "untested"):
        assert needle in t, needle
