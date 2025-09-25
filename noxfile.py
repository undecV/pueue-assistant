"""Noxfile"""

import nox  # type: ignore
import shutil
from pathlib import Path


@nox.session(venv_backend="none")
def install(session):
    """Install package in dev mode."""
    session.run("uv", "pip", "install", "--editable", ".", external=True)


@nox.session
def build(session):
    """Lay eggs."""
    session.run("uv", "build", external=True)


@nox.session(venv_backend="none")
def clean(session):
    """Clean cache files."""
    _ = session
    for target in ["build", "dist"]:
        shutil.rmtree(target, ignore_errors=True)

    for pattern in ["*.egg-info", "**/__pycache__", "**/.mypy_cache"]:
        for path in Path(".").rglob(pattern):
            if path.is_dir():
                shutil.rmtree(path, ignore_errors=True)
            else:
                path.unlink(missing_ok=True)
