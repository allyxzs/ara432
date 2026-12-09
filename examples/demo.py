"""Generate a reproducible, synthetic Git diff and print the Regressa report."""
import subprocess
import tempfile
from pathlib import Path

from ara432.analyzer import markdown, scan


def git(root, *args):
    subprocess.run(["git", "-C", str(root), *args], check=True, capture_output=True)


with tempfile.TemporaryDirectory(prefix="ara432-demo-") as folder:
    root = Path(folder)
    git(root, "init", "-q")
    git(root, "config", "user.name", "Demo")
    git(root, "config", "user.email", "demo@example.test")
    (root / "src").mkdir()
    (root / "tests").mkdir()
    (root / "src" / "billing.py").write_text("def charge(amount):\n    return amount\n")
    (root / "tests" / "test_billing.py").write_text("def test_charge():\n    assert True\n")
    git(root, "add", ".")
    git(root, "commit", "-qm", "demo baseline")
    (root / "src" / "billing.py").write_text("def charge(amount):\n    if amount < 0:\n        raise ValueError('invalid payment')\n    return amount\n")
    (root / "README.md").write_text("# Example\n")
    print(markdown(scan(str(root))))
