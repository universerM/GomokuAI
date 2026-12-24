"""搜索：Negamax + Alpha-Beta 剪枝 + Zobrist 置换表 + 迭代加深（限时）。

评估值以“当前行棋方”为视角，因此递归取负即可（Negamax）。
胜负分值带步数惩罚（WIN - ply），保证优先选择更快的杀棋 / 更慢的败局。
"""

from __future__ import annotations

import time
from dataclasses import dataclass, field

from .board import SIDE_KEY, Board, opponent
from .evaluate import Evaluator, move_heuristic

WIN = 100_000_000          # 大于任何静态评估值
MATE_THRESH = WIN - 1000   # 超过该值视为杀棋分（需做 ply 归一化后才能存入置换表）
INF = 10**12

EXACT, LOWER, UPPER = 0, 1, 2


class SearchTimeout(Exception):
    pass


@dataclass
class SearchResult:
    move: tuple[int, int] | None
    value: int
    depth: int
    nodes: int
    elapsed: float
    tt_hits: int
    pv: list[tuple[int, int]] = field(default_factory=list)

    @property
    def nps(self) -> float:
        return self.nodes / self.elapsed if self.elapsed > 0 else 0.0


class Searcher:
    def __init__(self, board: Board, use_tt: bool = True,
                 root_width: int = 16, inner_width: int = 10):
        self.board = board
        self.evaluator = Evaluator(board)
        self.use_tt = use_tt
        self.root_width = root_width
        self.inner_width = inner_width
        self.tt: dict[int, tuple[int, int, int, int | None]] = {}
        self.nodes = 0
        self.tt_hits = 0
        self.deadline = float("inf")

    def _check_time(self) -> None:
        if self.nodes & 1023 == 0 and time.monotonic() > self.deadline:
            raise SearchTimeout

    def _ordered_moves(self, player: int, width: int, tt_move: int | None) -> list[int]:
        cands = self.board.candidates()
        # 防御哈希碰撞：置换表着法必须仍是空点才可用
        if tt_move is not None and self.board.cells[tt_move] != 0:
            tt_move = None
        if tt_move is not None and tt_move in cands:
            cands.remove(tt_move)
        cands.sort(key=lambda i: move_heuristic(self.board, i, player), reverse=True)
        cands = cands[:width]
        if tt_move is not None:
            cands.insert(0, tt_move)
        return cands

    def negamax(self, player: int, depth: int, alpha: int, beta: int, ply: int) -> int:
        self.nodes += 1
        self._check_time()

        key = self.board.hash ^ SIDE_KEY[player]
        tt_move = None
        if self.use_tt:
            entry = self.tt.get(key)
            if entry is not None:
                e_depth, e_val, e_flag, tt_move = entry
                if e_val > MATE_THRESH:
                    e_val -= ply
                elif e_val < -MATE_THRESH:
                    e_val += ply
                if e_depth >= depth:
                    self.tt_hits += 1
                    if e_flag == EXACT:
                        return e_val
                    if e_flag == LOWER:
                        alpha = max(alpha, e_val)
                    else:
                        beta = min(beta, e_val)
                    if alpha >= beta:
                        return e_val

        if depth == 0:
            return self.evaluator.score(player)

        moves = self._ordered_moves(player, self.inner_width, tt_move)
        if not moves:
            return 0  # 棋盘下满，平局

        alpha_orig = alpha
        best = -INF
        best_i = None
        for i in moves:
            r, c = self.board.rc(i)
            self.board.place(r, c, player)
            self.evaluator.update(i)
            try:
                if self.board.is_win(r, c):
                    val = WIN - ply
                else:
                    val = -self.negamax(opponent(player), depth - 1, -beta, -alpha, ply + 1)
            finally:
                # 超时异常穿过递归时也必须恢复棋盘与评估状态
                self.board.undo()
                self.evaluator.update(i)
            if val > best:
                best, best_i = val, i
            if val > alpha:
                alpha = val
            if alpha >= beta:
                break  # Beta 截断

        if self.use_tt:
            stored = best
            if best > MATE_THRESH:
                stored = best + ply
            elif best < -MATE_THRESH:
                stored = best - ply
            flag = EXACT
            if best <= alpha_orig:
                flag = UPPER
            elif best >= beta:
                flag = LOWER
            old = self.tt.get(key)
            if old is None or old[0] <= depth:
                self.tt[key] = (depth, stored, flag, best_i)
        return best

    def search_root(self, player: int, depth: int) -> tuple[int, int]:
        """根节点全窗口搜索，返回 (值, 最佳着法 idx)。"""
        key = self.board.hash ^ SIDE_KEY[player]
        entry = self.tt.get(key) if self.use_tt else None
        tt_move = entry[3] if entry else None
        moves = self._ordered_moves(player, self.root_width, tt_move)
        if not moves:
            return 0, -1
        alpha, best, best_i = -INF, -INF, moves[0]
        for i in moves:
            r, c = self.board.rc(i)
            self.board.place(r, c, player)
            self.evaluator.update(i)
            try:
                if self.board.is_win(r, c):
                    val = WIN
                else:
                    val = -self.negamax(opponent(player), depth - 1, -INF, -alpha, 1)
            finally:
                self.board.undo()
                self.evaluator.update(i)
            if val > best:
                best, best_i = val, i
            alpha = max(alpha, val)
        if self.use_tt:
            self.tt[key] = (depth, best, EXACT, best_i)
        return best, best_i

    def extract_pv(self, player: int, max_len: int) -> list[tuple[int, int]]:
        """沿置换表的精确节点还原主要变例。"""
        pv = []
        p = player
        for _ in range(max_len):
            entry = self.tt.get(self.board.hash ^ SIDE_KEY[p])
            if entry is None or entry[2] != EXACT or entry[3] is None:
                break
            i = entry[3]
            r, c = self.board.rc(i)
            if self.board.cells[i] != 0:
                break
            pv.append((r, c))
            self.board.place(r, c, p)
            p = opponent(p)
        for _ in pv:
            self.board.undo()
        return pv


def find_best_move(board: Board, player: int, max_depth: int = 6,
                   time_limit: float = 2.0, use_tt: bool = True,
                   root_width: int = 16, inner_width: int = 10) -> SearchResult:
    """迭代加深入口：逐层加深，超时则返回上一层已完成的结果。"""
    searcher = Searcher(board, use_tt, root_width, inner_width)
    start = time.monotonic()
    searcher.deadline = start + time_limit
    best_i, best_val, completed = -1, 0, 0
    for depth in range(1, max_depth + 1):
        try:
            val, i = searcher.search_root(player, depth)
        except SearchTimeout:
            break
        if i >= 0:
            best_i, best_val, completed = i, val, depth
        if abs(val) >= MATE_THRESH:
            break  # 已找到强制杀棋（或必败），无需更深
    elapsed = time.monotonic() - start
    move = board.rc(best_i) if best_i >= 0 else None
    pv = searcher.extract_pv(player, completed) if best_i >= 0 else []
    return SearchResult(move, best_val, completed, searcher.nodes, elapsed,
                        searcher.tt_hits, pv)