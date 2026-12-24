"""局面评估：基于棋型模式匹配，落子时增量更新受影响的线。

把每条线编码成字节串（'1'=己方, '0'=空, '2'=对方或边界），
用模式表统计活四、冲四、活三等棋型并加权求和。
评估值 = 己方总分 - 对方总分（相对于指定玩家）。
"""

from __future__ import annotations

from .board import BLACK, WHITE, DIRECTIONS, LINES, LINES_THROUGH, Board, opponent

FIVE_SCORE = 10_000_000

# (模式, 权重)。模式含义见 docs/design.md 的棋型表。
PATTERNS: list[tuple[bytes, int]] = [
    (b"11111", FIVE_SCORE),                                            # 五连
    (b"011110", 1_000_000),                                            # 活四
    (b"211110", 120_000), (b"011112", 120_000),                        # 冲四（边/对方阻挡）
    (b"10111", 120_000), (b"11011", 120_000), (b"11101", 120_000),     # 跳冲四
    (b"001110", 10_000), (b"011100", 10_000),                          # 活三
    (b"010110", 10_000), (b"011010", 10_000),                          # 跳活三
    (b"211100", 1_000), (b"001112", 1_000),                            # 眠三
    (b"211010", 1_000), (b"010112", 1_000),
    (b"210110", 1_000), (b"011012", 1_000),
    (b"10011", 1_000), (b"11001", 1_000), (b"10101", 1_000),
    (b"2011102", 1_000),                                               # 两侧被封的三
    (b"001100", 500), (b"01010", 500), (b"010010", 500),               # 活二
    (b"211000", 100), (b"000112", 100),                                # 眠二
    (b"210100", 100), (b"001012", 100),
    (b"210010", 100), (b"010012", 100), (b"10001", 100),
]

# bytes.translate 表：黑方视角 1->'1', 2->'2'；白方视角交换
_T_BLACK = bytes.maketrans(b"\x00\x01\x02", b"012")
_T_WHITE = bytes.maketrans(b"\x00\x01\x02", b"021")


def score_line(s: bytes) -> int:
    return sum(w * s.count(p) for p, w in PATTERNS)


class Evaluator:
    """维护每条线的双方得分与全局总分；place/undo 后调用 update(idx)。"""

    __slots__ = ("board", "line_scores", "total")

    def __init__(self, board: Board):
        self.board = board
        self.line_scores = [[0, 0] for _ in LINES]
        self.total = [0, 0]  # [黑总分, 白总分]
        for lid in range(len(LINES)):
            self._recompute(lid)

    def _recompute(self, lid: int) -> None:
        raw = bytes(self.board.cells[i] for i in LINES[lid])
        sb = score_line(b"2" + raw.translate(_T_BLACK) + b"2")
        sw = score_line(b"2" + raw.translate(_T_WHITE) + b"2")
        old_b, old_w = self.line_scores[lid]
        self.total[0] += sb - old_b
        self.total[1] += sw - old_w
        self.line_scores[lid] = [sb, sw]

    def update(self, idx: int) -> None:
        for lid in LINES_THROUGH[idx]:
            self._recompute(lid)

    def score(self, player: int) -> int:
        return self.total[player - 1] - self.total[2 - player]


def evaluate_static(board: Board, player: int) -> int:
    """从零全量评估（作为增量实现的对照基准，主要用于测试）。"""
    return Evaluator(board).score(player)


def _shape_score(board: Board, idx: int, player: int) -> int:
    """假设 player 落在 idx，四个方向连子数与开放端数的查表得分（用于着法排序）。"""
    r, c = board.rc(idx)
    total = 0
    for dr, dc in DIRECTIONS:
        count, open_ends = 1, 0
        for sign in (1, -1):
            rr, cc = r + dr * sign, c + dc * sign
            while board.in_bounds(rr, cc) and board.get(rr, cc) == player:
                count += 1
                rr += dr * sign
                cc += dc * sign
            if board.in_bounds(rr, cc) and board.get(rr, cc) == 0:
                open_ends += 1
        if count >= 5:
            total += FIVE_SCORE
        elif count == 4:
            total += (1_000_000, 120_000, 0)[2 - open_ends]
        elif count == 3:
            total += (10_000, 1_000, 0)[2 - open_ends]
        elif count == 2:
            total += (500, 100, 0)[2 - open_ends]
        elif open_ends == 2:
            total += 10
    return total


def move_heuristic(board: Board, idx: int, player: int) -> int:
    """进攻价值 + 防守价值：该点对己方和对方的形状得分之和。"""
    return _shape_score(board, idx, player) + _shape_score(board, idx, opponent(player))