"""棋盘模块测试：落子/撤销、胜负判定、候选生成、文件读写。"""

import pytest

from gomoku.board import BLACK, WHITE, EMPTY, Board


def test_place_undo_restores_state():
    b = Board()
    h0 = b.hash
    b.place(7, 7, BLACK)
    b.place(7, 8, WHITE)
    assert b.get(7, 7) == BLACK and b.get(7, 8) == WHITE
    b.undo()
    b.undo()
    assert b.get(7, 7) == EMPTY and b.get(7, 8) == EMPTY
    assert b.hash == h0 and not b.history


def test_illegal_moves():
    b = Board()
    b.place(7, 7, BLACK)
    with pytest.raises(ValueError):
        b.place(7, 7, WHITE)      # 已占用
    with pytest.raises(ValueError):
        b.place(-1, 0, BLACK)     # 越界
    with pytest.raises(ValueError):
        b.place(15, 15, BLACK)
    with pytest.raises(ValueError):
        b.place(0, 0, 3)          # 非法玩家


@pytest.mark.parametrize("dr,dc", [(0, 1), (1, 0), (1, 1), (1, -1)])
def test_win_all_directions(dr, dc):
    b = Board()
    r0, c0 = 7, 7
    for k in range(4):
        b.place(r0 + dr * k, c0 + dc * k, BLACK)
        assert not b.is_win(r0 + dr * k, c0 + dc * k)
    r, c = r0 + dr * 4, c0 + dc * 4
    b.place(r, c, BLACK)
    assert b.is_win(r, c)
    line = b.winning_line(r, c)
    assert line is not None and len(line) == 5


def test_overline_wins_freestyle():
    b = Board()
    for c in range(6):
        b.place(3, c, BLACK)
    assert b.is_win(3, 5)  # 自由规则：长连亦胜


def test_win_at_board_edge():
    b = Board()
    for r in range(5):
        b.place(r, 0, WHITE)
    assert b.is_win(4, 0)


def test_four_is_not_win_and_gap_breaks():
    b = Board()
    for c in (3, 4, 6, 7):  # 中间有空点
        b.place(5, c, BLACK)
    assert not b.is_win(5, 7)
    b.place(5, 5, BLACK)
    assert b.is_win(5, 5)


def test_candidates_empty_board_is_center():
    b = Board()
    assert b.candidates() == [b.idx(7, 7)]


def test_candidates_near_stones_only():
    b = Board()
    b.place(7, 7, BLACK)
    cands = b.candidates(radius=2)
    assert b.idx(7, 7) not in cands          # 已占用点不是候选
    assert b.idx(5, 5) in cands              # 距离 2
    assert b.idx(4, 7) not in cands          # 距离 3
    assert all(b.cells[i] == EMPTY for i in cands)


def test_side_to_move():
    b = Board()
    assert b.side_to_move() == BLACK
    b.place(7, 7, BLACK)
    assert b.side_to_move() == WHITE


def test_side_to_move_from_grid_counts_stones():
    """文件加载的历史顺序与实战不同，轮次必须按子数而非历史长度判断。"""
    grid = ["." * 15 for _ in range(15)]
    grid[7] = "X.............."
    grid[8] = "O.............."
    assert Board.from_grid(grid).side_to_move() == BLACK  # 1 黑 1 白
    grid[9] = "X.............."
    assert Board.from_grid(grid).side_to_move() == WHITE  # 2 黑 1 白


def test_grid_roundtrip():
    b = Board()
    b.place(7, 7, BLACK)
    b.place(0, 0, WHITE)
    b.place(8, 8, BLACK)
    b2 = Board.from_grid(b.to_grid())
    assert b2.to_grid() == b.to_grid()
    assert b2.hash == b.hash


def test_from_grid_rejects_bad_input():
    good = ["." * 15 for _ in range(15)]
    with pytest.raises(ValueError):
        Board.from_grid(good[:14])                    # 行数不足
    bad_count = good.copy()
    bad_count[0] = "X" + "." * 14
    bad_count[1] = "X" + "." * 14                     # 黑比白多 2
    with pytest.raises(ValueError):
        Board.from_grid(bad_count)
    bad_char = good.copy()
    bad_char[0] = "Z" + "." * 14
    with pytest.raises(ValueError):
        Board.from_grid(bad_char)