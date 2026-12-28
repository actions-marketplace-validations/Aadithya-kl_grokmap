"""Tests for config option `skip = ["comments", "imports"]`."""

from pathlib import Path

import pytest

from grokmap.config import ConfigError, load_config
from grokmap.scan import CACHE_VERSION, is_meaningful, keyed_lines


def test_skip_off_by_default():
    assert is_meaningful("# a comment", "app.py")
    assert is_meaningful("import os", "app.py")
    assert is_meaningful("// a comment", "app.ts")
    assert CACHE_VERSION >= 6


def test_python_comments_and_imports():
    lines = [
        "# header comment",
        "import os",
        "from pathlib import Path",
        "x = 1  # inline comment stays meaningful",
        "return x",
    ]
    assert [n for n, _, _ in keyed_lines(lines, "app.py")] == [1, 2, 3, 4, 5]
    assert [n for n, _, _ in keyed_lines(lines, "app.py", ("comments",))] == [2, 3, 4, 5]
    assert [n for n, _, _ in keyed_lines(lines, "app.py", ("imports",))] == [1, 4, 5]
    assert [n for n, _, _ in keyed_lines(lines, "app.py", ("comments", "imports"))] == [4, 5]


def test_typescript_comments_and_imports():
    lines = [
        "// single line comment",
        "/* block comment */",
        "import { foo } from './foo'",
        "const fs = require('fs')",
        "export const answer = 42",
    ]
    assert [n for n, _, _ in keyed_lines(lines, "index.ts", ("comments", "imports"))] == [5]


def test_go_comments_and_imports():
    lines = [
        "// package comment",
        "/* inline block */",
        'import "fmt"',
        "func main() {",
        '    fmt.Println("hi")',
        "}",
    ]
    assert [n for n, _, _ in keyed_lines(lines, "main.go", ("comments", "imports"))] == [4, 5]


def test_other_comment_styles_and_includes():
    assert not is_meaningful("-- sql comment", "query.sql", ("comments",))
    assert not is_meaningful("<!-- html comment -->", "index.html", ("comments",))
    assert not is_meaningful('#include "header.h"', "main.c", ("imports",))
    assert is_meaningful('#include "header.h"', "main.c", ("comments",))
    assert not is_meaningful("use std::io;", "main.rs", ("imports",))


def test_config_loads_and_validates_skip(tmp_path: Path):
    (tmp_path / ".grokmap.toml").write_text('skip = ["comments", "imports"]\n', encoding="utf-8")
    cfg = load_config(tmp_path)
    assert cfg.skip == ["comments", "imports"]

    (tmp_path / ".grokmap.toml").write_text('skip = ["unknown"]\n', encoding="utf-8")
    with pytest.raises(ConfigError):
        load_config(tmp_path)
