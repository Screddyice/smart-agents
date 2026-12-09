import os
import shutil
import subprocess
from pathlib import Path

SCRIPT = Path(__file__).resolve().parents[1] / "examples" / "codex-cloud-install.sh"


def make_checkout(tmp_path):
    """A checkout of a local repo, so the installer's `git pull --ff-only` has an upstream."""
    origin = tmp_path / "origin"
    origin.mkdir()
    git = ["git", "-c", "user.email=t@example.invalid", "-c", "user.name=t"]
    subprocess.run([*git, "init", "-q", "-b", "main", str(origin)], check=True)
    (origin / "README").write_text("x\n")
    subprocess.run([*git, "-C", str(origin), "add", "."], check=True)
    subprocess.run([*git, "-C", str(origin), "commit", "-q", "-m", "init"], check=True)
    checkout = tmp_path / "smart-agents"
    subprocess.run(["git", "clone", "-q", str(origin), str(checkout)], check=True)
    return checkout


def fake_bin(tmp_path, home):
    """A bin dir whose python3 installs uv the way `pip install` does as a normal user:
    into ~/.local/bin, which is not on PATH."""
    bin_dir = tmp_path / "bin"
    bin_dir.mkdir()
    py = bin_dir / "python3"
    py.write_text(
        "#!/bin/sh\n"
        f'mkdir -p "{home}/.local/bin"\n'
        f'printf \'#!/bin/sh\\necho "uv $*" >> "{home}/uv.log"\\n\' > "{home}/.local/bin/uv"\n'
        f'chmod +x "{home}/.local/bin/uv"\n'
    )
    py.chmod(0o755)
    for tool in ("git", "bash", "sh", "mkdir", "chmod", "ln", "grep", "touch", "cat", "dirname", "env"):
        found = shutil.which(tool)
        if found:
            (bin_dir / tool).symlink_to(found)
    return bin_dir


def test_uv_installed_by_pip_into_user_bin_is_found(tmp_path):
    home = tmp_path / "home"
    home.mkdir()
    checkout = make_checkout(tmp_path)
    bin_dir = fake_bin(tmp_path, home)
    env = {"PATH": str(bin_dir), "HOME": str(home), "SMART_AGENTS_DIR": str(checkout)}
    proc = subprocess.run(["bash", str(SCRIPT)], env=env, capture_output=True, text=True, check=False)
    assert proc.returncode == 0, proc.stderr
    assert "uv sync" in (home / "uv.log").read_text()
    assert "[mcp_servers.corpus]" in (home / ".codex" / "config.toml").read_text()
    assert (home / ".codex" / "skills" / "operational-lessons").is_symlink()
