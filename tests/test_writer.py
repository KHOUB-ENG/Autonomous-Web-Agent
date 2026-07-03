"""Tests for the code-writer tool's sandbox safety guard."""

import asyncio

import tools.writer as writer
from tools.writer import resolve_in_workspace, write_code


def test_allows_simple_filename():
    assert resolve_in_workspace("calc.py") is not None


def test_allows_nested_path_inside_workspace():
    assert resolve_in_workspace("sub/deeper/calc.py") is not None


def test_rejects_parent_traversal():
    assert resolve_in_workspace("../secret.py") is None
    assert resolve_in_workspace("../../etc/passwd") is None


def test_rejects_absolute_paths():
    assert resolve_in_workspace("/etc/passwd") is None
    assert resolve_in_workspace("C:\\Windows\\system32\\evil.py") is None


def test_write_code_writes_inside_workspace(tmp_path, monkeypatch):
    monkeypatch.setattr(writer, "WORKSPACE_DIR", tmp_path)
    result = asyncio.run(write_code("print('hi')", "hello.py"))
    assert "SUCCESS" in result
    assert (tmp_path / "hello.py").read_text() == "print('hi')"


def test_write_code_refuses_escape(tmp_path, monkeypatch):
    monkeypatch.setattr(writer, "WORKSPACE_DIR", tmp_path)
    result = asyncio.run(write_code("print('x')", "../escape.py"))
    assert "Error" in result
    assert not (tmp_path.parent / "escape.py").exists()
