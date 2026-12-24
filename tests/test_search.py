"""搜索测试：Alpha-Beta 与朴素 Minimax 对照、置换表一致性、杀棋距离、限时。"""

from gomoku.board import BLACK, WHITE, Board, opponent
from gomoku.evaluate import Evaluator, move_heuristic
from gomoku.search import (WIN, MATE_THRESH, Searcher, find_best_move)


def ref_minimax(board, ev, player, depth, width):
    """无剪枝、无置换表的参考实现；着法集合与排序和 Searcher 完全一致。"""
    if depth == 0:
        return ev.score(player)
    moves = board.candidates()
    moves.sort(key=lambda i: move_heuristic(board, i, player), reverse=True)
    moves = moves[:width]
    if not moves:
        return 0
    best = -(10**12)
    for i in moves:
        r, c = board.rc(i)
        board.place(r, c, player)
        ev.update(i)
        if board.is_win(r, c):
            val = WIN
        else:
            val = -ref_minimax(board, ev, opponent(player), depth - 1, width)
        board.undo()
        ev.update(i)
        best = max(best, val)
    return best


def _position(stones):
    b = Board()
    for (r, c), p in stones.items():
        b.place(r, c, p)
    return b


OPENING = {(7, 7): BLACK, (7, 8): WHITE, (8, 8): BLACK, (6, 6): WHITE}


def test_alphabeta_equals_minimax_capped():
    """同一着法集合下，剪枝不改变根节点估值（深度 2/3/4）。"""
    for depth in (2, 3, 4):
        b = _position(OPENING)
        ev = Evaluator(b)
        expected = ref_minimax(b, ev, BLACK, depth, width=8)
        s = Searcher(b, use_tt=False, root_width=8, inner_width=8)
        val, _ = s.search_root(BLACK, depth)
        assert val == expected, f"深度 {depth}: 剪枝 {val} != 朴素 {expected}"


def test_alphabeta_equals_minimax_full_width():
    """不限制候选宽度时同样一致（深度 2，完整候选树）。"""
    b = _position({(7, 7): BLACK, (7, 8): WHITE})
    ev = Evaluator(b)
    expected = ref_minimax(b, ev, BLACK, 2, width=225)
    s = Searcher(b, use_tt=False, root_width=225, inner_width=225)
    val, _ = s.search_root(BLACK, 2)
    assert val == expected


def test_tt_does_not_change_value():
    b = _position(OPENING)
    s1 = Searcher(b, use_tt=True, root_width=8, inner_width=8)
    v1, m1 = s1.search_root(BLACK, 3)
    s2 = Searcher(b, use_tt=False, root_width=8, inner_width=8)
    v2, m2 = s2.search_root(BLACK, 3)
    assert v1 == v2
    # 同一 Searcher 重复搜索：根节点命中上次存入的精确条目（迭代加深的复用方式）
    hits_before = s1.tt_hits
    v3, m3 = s1.search_root(BLACK, 3)
    assert v3 == v1 and m3 == m1
    assert s1.tt_hits > hits_before


def test_search_leaves_board_unchanged():
    b = _position(OPENING)
    h0, n0 = b.hash, len(b.history)
    cells0 = b.cells.copy()
    find_best_move(b, BLACK, max_depth=3, time_limit=2.0)
    assert b.hash == h0 and len(b.history) == n0 and b.cells == cells0


def test_win_in_one_value_and_move():
    b = _position({(7, c): BLACK for c in (3, 4, 5, 6)})
    b.place(0, 0, WHITE)
    res = find_best_move(b, BLACK, max_depth=2, time_limit=2.0)
    assert res.value == WIN
    assert res.move in [(7, 2), (7, 7)]


def test_prefers_faster_win():
    """既有一步杀又有三步杀时，应选择一步杀（WIN 而非 WIN-2）。"""
    stones = {(7, c): BLACK for c in (3, 4, 5, 6)}
    stones.update({(10, c): BLACK for c in (5, 6, 7)})
    stones.update({(0, 0): WHITE, (0, 14): WHITE, (14, 0): WHITE})
    b = _position(stones)
    res = find_best_move(b, BLACK, max_depth=4, time_limit=3.0)
    assert res.value == WIN
    assert res.move in [(7, 2), (7, 7)]


def test_forced_win_in_three_plies():
    """活三延伸成活四 => 三步内强制成五，搜索应给出杀棋分 WIN-2。"""
    stones = {(7, c): BLACK for c in (5, 6, 7)}
    stones.update({(10, c): BLACK for c in (5, 6)})
    stones.update({(0, 0): WHITE, (0, 1): WHITE, (14, 0): WHITE, (14, 14): WHITE})
    b = _position(stones)
    res = find_best_move(b, BLACK, max_depth=4, time_limit=3.0)
    assert res.value == WIN - 2
    assert res.move in [(7, 4), (7, 8)]


def test_time_limit_returns_completed_depth():
    b = _position(OPENING)
    res = find_best_move(b, BLACK, max_depth=10, time_limit=0.15)
    assert res.depth >= 1
    assert res.elapsed < 1.0
    r, c = res.move
    assert b.get(r, c) == 0  # 推荐着法必须是空点


def test_pv_starts_with_best_move():
    b = _position(OPENING)
    res = find_best_move(b, BLACK, max_depth=3, time_limit=2.0)
    assert res.pv and res.pv[0] == res.move