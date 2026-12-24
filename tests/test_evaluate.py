"""评估函数测试：棋型分值排序、对称性、增量更新与全量重算一致。"""

import random

from gomoku.board import BLACK, WHITE, Board
from gomoku.evaluate import (Evaluator, evaluate_static, move_heuristic,
                             score_line, FIVE_SCORE)


def _board_with(stones):
    b = Board()
    for (r, c), p in stones.items():
        b.place(r, c, p)
    return b


def test_empty_board_is_zero():
    assert evaluate_static(Board(), BLACK) == 0


def test_pattern_score_ordering():
    """五连 > 活四 > 冲四 > 活三 > 眠三 > 活二（单棋型线性局面）。"""
    def line_score(shape):
        s = ("2" + shape + "2").encode()
        return score_line(s)

    five = line_score("11111")
    live4 = line_score("011110")
    rush4 = line_score("211110")
    live3 = line_score("001110")
    sleep3 = line_score("211100")
    live2 = line_score("001100")
    assert five == FIVE_SCORE
    assert five > live4 > rush4 > live3 > sleep3 > live2 > 0


def test_live_four_beats_rush_four_on_board():
    live4 = _board_with({(7, c): BLACK for c in (4, 5, 6, 7)})   # 两端皆空
    rush4 = _board_with({(7, c): BLACK for c in (0, 1, 2, 3)})   # 贴边
    assert evaluate_static(live4, BLACK) > evaluate_static(rush4, BLACK) > 0


def test_evaluation_color_symmetry():
    stones = {(7, 7): BLACK, (7, 8): BLACK, (8, 8): WHITE, (6, 6): WHITE, (9, 9): BLACK}
    b = _board_with(stones)
    assert evaluate_static(b, BLACK) == -evaluate_static(b, WHITE)


def test_incremental_matches_static_random_play():
    """随机对局中每步之后，增量评估必须与全量重算完全一致。"""
    rng = random.Random(42)
    b = Board()
    ev = Evaluator(b)
    player = BLACK
    for step in range(80):
        cands = b.candidates()
        i = rng.choice(cands)
        r, c = b.rc(i)
        b.place(r, c, player)
        ev.update(i)
        assert ev.score(BLACK) == evaluate_static(b, BLACK), f"第 {step} 步后不一致"
        assert ev.score(WHITE) == evaluate_static(b, WHITE)
        if b.is_win(r, c):
            break
        player = WHITE if player == BLACK else BLACK
    # 撤销路径同样保持一致
    while b.history:
        i, _ = b.undo()
        ev.update(i)
        assert ev.score(BLACK) == evaluate_static(b, BLACK)


def test_move_heuristic_prefers_winning_point():
    b = _board_with({(7, c): BLACK for c in (3, 4, 5, 6)})
    win_point = b.idx(7, 7)
    neutral = b.idx(0, 0)
    assert move_heuristic(b, win_point, BLACK) > move_heuristic(b, neutral, BLACK)
    # 对方的成五点同样应获得高防守分
    assert move_heuristic(b, win_point, WHITE) > move_heuristic(b, neutral, WHITE)