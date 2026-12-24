"""引擎测试：一步取胜、强制封堵、双威胁处理、对局状态机、自对弈冒烟。"""

from gomoku.board import BLACK, WHITE, Board
from gomoku.engine import DRAW, Game, choose_move
from gomoku.search import MATE_THRESH


def _position(stones):
    b = Board()
    for (r, c), p in stones.items():
        b.place(r, c, p)
    return b


def test_engine_takes_immediate_win():
    stones = {(7, c): BLACK for c in (3, 4, 5, 6)}
    stones.update({(0, 0): WHITE, (0, 14): WHITE, (14, 0): WHITE})
    d = choose_move(_position(stones), BLACK, max_depth=4, time_limit=1.0)
    assert d.source == "win"
    assert d.move in [(7, 2), (7, 7)]


def test_engine_blocks_single_threat():
    stones = {(7, c): WHITE for c in (0, 1, 2, 3)}   # 贴边冲四，唯一成五点 (7,4)
    stones.update({(10, 5): BLACK, (10, 6): BLACK, (0, 14): BLACK, (14, 0): BLACK})
    d = choose_move(_position(stones), BLACK, max_depth=4, time_limit=1.0)
    assert d.source == "block"
    assert d.move == (7, 4)


def test_engine_prefers_own_win_over_block():
    """双方都有一步杀时，应先走自己的成五点。"""
    stones = {(7, c): BLACK for c in (3, 4, 5, 6)}
    stones.update({(10, c): WHITE for c in (0, 1, 2, 3)})
    d = choose_move(_position(stones), BLACK, max_depth=4, time_limit=1.0)
    assert d.source == "win"


def test_engine_handles_double_threat_legally():
    """对方活四（两个成五点）已无法防守，引擎仍须返回合法着法。"""
    stones = {(7, c): WHITE for c in (4, 5, 6, 7)}
    stones.update({(0, 0): BLACK, (0, 1): BLACK, (14, 14): BLACK, (14, 0): BLACK})
    b = _position(stones)
    d = choose_move(b, BLACK, max_depth=2, time_limit=0.5)
    assert d.move is not None
    r, c = d.move
    assert b.get(r, c) == 0


def test_engine_finds_forced_win_by_search():
    stones = {(7, c): BLACK for c in (5, 6, 7)}
    stones.update({(10, c): BLACK for c in (5, 6)})
    stones.update({(0, 0): WHITE, (0, 1): WHITE, (14, 0): WHITE, (14, 14): WHITE})
    d = choose_move(_position(stones), BLACK, max_depth=4, time_limit=2.0)
    assert d.source == "search"
    assert d.result.value >= MATE_THRESH
    assert d.move in [(7, 4), (7, 8)]


def test_game_state_machine():
    g = Game()
    assert g.current == BLACK
    g.play(7, 7)
    assert g.current == WHITE
    g.undo()
    assert g.current == BLACK and not g.board.history
    # 黑棋横向五连获胜
    for c in range(5):
        g.play(0, c)          # 黑
        if c < 4:
            g.play(14, c)     # 白
    assert g.result == BLACK
    assert g.win_line is not None and len(g.win_line) == 5
    try:
        g.play(5, 5)
        assert False, "结束后不应允许落子"
    except ValueError:
        pass
    g.undo()
    assert g.result is None and g.current == BLACK


def test_selfplay_smoke():
    """低深度自对弈 40 手：无异常、状态一致、终局判定正确。"""
    g = Game()
    for _ in range(40):
        if g.result is not None:
            break
        d = choose_move(g.board, g.current, max_depth=2, time_limit=0.3)
        assert d.move is not None
        g.play(*d.move)
    blacks = sum(1 for _, p in g.board.history if p == BLACK)
    whites = len(g.board.history) - blacks
    assert blacks - whites in (0, 1)
    if g.result in (BLACK, WHITE):
        last_i, last_p = g.board.history[-1]
        r, c = g.board.rc(last_i)
        assert g.board.is_win(r, c) and last_p == g.result