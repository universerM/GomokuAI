"""CLI 测试：坐标解析、solve / selfplay 子命令端到端。"""

from pathlib import Path

import pytest

from gomoku.cli import main, parse_coord

EXAMPLES = Path(__file__).resolve().parent.parent / "examples"


@pytest.mark.parametrize("text,expected", [
    ("H8", (7, 7)), ("a1", (0, 0)), ("O15", (14, 14)),
    ("7 7", (7, 7)), ("0 0", (0, 0)),
])
def test_parse_coord_valid(text, expected):
    assert parse_coord(text) == expected


@pytest.mark.parametrize("text", ["Z9", "H16", "15 0", "abc", "", "8"])
def test_parse_coord_invalid(text):
    assert parse_coord(text) is None


def test_solve_win_in_one(capsys):
    code = main(["solve", str(EXAMPLES / "win_in_1.txt"), "--depth", "2", "--time", "1"])
    out = capsys.readouterr().out
    assert code == 0
    assert "最佳着法: C8" in out or "最佳着法: H8" in out
    assert "win" in out


def test_solve_block(capsys):
    code = main(["solve", str(EXAMPLES / "block_win.txt"), "--depth", "2", "--time", "1"])
    out = capsys.readouterr().out
    assert code == 0
    assert "最佳着法: E8" in out
    assert "block" in out


def test_solve_forced_win(capsys):
    code = main(["solve", str(EXAMPLES / "fork_win.txt"), "--depth", "4", "--time", "2"])
    out = capsys.readouterr().out
    assert code == 0
    assert "最佳着法: E8" in out or "最佳着法: I8" in out
    assert "search" in out


def test_selfplay_record(tmp_path, capsys):
    record = tmp_path / "game.txt"
    code = main(["selfplay", "--max-moves", "8", "--quiet",
                 "--depth", "1", "--time", "0.2", "--record", str(record)])
    out = capsys.readouterr().out
    assert code == 0
    assert "结果:" in out
    text = record.read_text(encoding="utf-8")
    assert "1. X" in text and "# 结果:" in text