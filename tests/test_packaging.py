"""Package metadata, documentation links and import isolation."""

from __future__ import annotations

import os
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def test_readme_links_are_absolute() -> None:
    """Links in the PyPI README must work outside the repository."""
    text = (ROOT / "README.md").read_text(encoding="utf-8")
    links = re.findall(r"\]\(([^)]+)\)", text)
    assert links
    missing = [link for link in links if not link.startswith(("https://", "http://", "#"))]
    assert missing == []


def test_py_typed_marker_is_present() -> None:
    """The package advertises its inline types to type checkers."""
    assert (ROOT / "src" / "turkov_modbus_library" / "py.typed").is_file()


def test_import_does_not_import_homeassistant() -> None:
    """The protocol package can be imported without Home Assistant."""
    env = os.environ.copy()
    env["PYTHONPATH"] = str(ROOT / "src")
    code = (
        "import sys; import turkov_modbus_library; "
        "assert 'homeassistant' not in sys.modules; "
        "assert turkov_modbus_library.__version__ == '0.1.0'"
    )
    completed = subprocess.run(
        [sys.executable, "-c", code],
        cwd=ROOT,
        env=env,
        capture_output=True,
        text=True,
        check=False,
    )
    assert completed.returncode == 0, completed.stderr
