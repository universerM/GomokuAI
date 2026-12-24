"""棋盘：状态表示、落子/撤销、胜负判定、Zobrist 哈希与候选着法生成。

棋盘用一维列表存储（idx = r * size + c），落子历史支持 O(1) 撤销，
搜索时反复 place/undo 而不复制棋盘。
"""

from __future__ import annotations

import random

SIZE = 15
EMPTY, BLACK, WHITE = 0, 1, 2
DIRECTIONS = ((0, 1), (1, 0), (1, 1), (1, -1))  # 横、竖、两条对角线


def opponent(player: int) -> int:
    return WHITE if player == BLACK else BLACK


def _build_lines(size: int):
    """预计算所有长度 >= 5 的线（行/列/对角线），返回 (线的格子序列, 每格所属线)。"""
    lines = []
    for r in range(size):
        lines.append([r * size + c for c in range(size)])
    for c in range(size):
        lines.append([r * size + c for r in range(size)])
    for dr, dc in ((1, 1), (1, -1)):
        for r0 in range(size):
            for c0 in range(size):
                pr, pc = r0 - dr, c0 - dc
                if 0 <= pr < size and 0 <= pc < size:
                    continue  # 不是该方向线的起点
                line = []
                r, c = r0, c0
                while 0 <= r < size and 0 <= c < size:
                    line.append(r * size + c)
                    r, c = r + dr, c + dc
                if len(line) >= 5:
                    lines.append(line)
    through = [[] for _ in range(size * size)]
    for lid, line in enumerate(lines):
        for i in line:
            through[i].append(lid)
    return lines, through


LINES, LINES_THROUGH = _build_lines(SIZE)

# 固定种子保证 Zobrist 键可复现（便于测试与调试）
_rng = random.Random(20261224)
ZOBRIST = [[0, _rng.getrandbits(64), _rng.getrandbits(64)] for _ in range(SIZE * SIZE)]
SIDE_KEY = [0, _rng.getrandbits(64), _rng.getrandbits(64)]


class Board:
    __slots__ = ("size", "cells", "history", "hash")

    def __init__(self, size: int = SIZE):
        if size != SIZE:
            raise ValueError("目前仅支持 15x15 棋盘（评估线表按 15 路预计算）")
        self.size = size
        self.cells = [EMPTY] * (size * size)
        self.history: list[tuple[int, int]] = []  # (idx, player)
        self.hash = 0

    def idx(self, r: int, c: int) -> int:
        return r * self.size + c

    def rc(self, idx: int) -> tuple[int, int]:
        return divmod(idx, self.size)

    def in_bounds(self, r: int, c: int) -> bool:
        return 0 <= r < self.size and 0 <= c < self.size

    def get(self, r: int, c: int) -> int:
        return self.cells[r * self.size + c]

    def place(self, r: int, c: int, player: int) -> int:
        if not self.in_bounds(r, c):
            raise ValueError(f"落子越界: ({r}, {c})")
        i = self.idx(r, c)
        if self.cells[i] != EMPTY:
            raise ValueError(f"({r}, {c}) 已有棋子")
        if player not in (BLACK, WHITE):
            raise ValueError(f"非法玩家: {player}")
        self.cells[i] = player
        self.history.append((i, player))
        self.hash ^= ZOBRIST[i][player]
        return i

    def undo(self) -> tuple[int, int]:
        i, player = self.history.pop()
        self.cells[i] = EMPTY
        self.hash ^= ZOBRIST[i][player]
        return i, player

    def is_win(self, r: int, c: int) -> bool:
        """判断刚落在 (r, c) 的棋子是否形成五连（自由规则：>= 5 连即胜）。"""
        player = self.get(r, c)
        if player == EMPTY:
            return False
        for dr, dc in DIRECTIONS:
            count = 1
            for sign in (1, -1):
                rr, cc = r + dr * sign, c + dc * sign
                while self.in_bounds(rr, cc) and self.get(rr, cc) == player:
                    count += 1
                    rr += dr * sign
                    cc += dc * sign
            if count >= 5:
                return True
        return False

    def winning_line(self, r: int, c: int) -> list[int] | None:
        """返回获胜的五连格子（用于界面高亮），未获胜返回 None。"""
        player = self.get(r, c)
        if player == EMPTY:
            return None
        for dr, dc in DIRECTIONS:
            cells = [self.idx(r, c)]
            for sign in (1, -1):
                rr, cc = r + dr * sign, c + dc * sign
                while self.in_bounds(rr, cc) and self.get(rr, cc) == player:
                    cells.append(self.idx(rr, cc))
                    rr += dr * sign
                    cc += dc * sign
            if len(cells) >= 5:
                return cells
        return None

    def candidates(self, radius: int = 2) -> list[int]:
        """候选着法：已有棋子切比雪夫距离 <= radius 的空点。空棋盘返回天元。"""
        if not self.history:
            return [self.idx(self.size // 2, self.size // 2)]
        seen = set()
        for i, _ in self.history:
            r, c = self.rc(i)
            for dr in range(-radius, radius + 1):
                for dc in range(-radius, radius + 1):
                    rr, cc = r + dr, c + dc
                    if self.in_bounds(rr, cc):
                        j = self.idx(rr, cc)
                        if self.cells[j] == EMPTY:
                            seen.add(j)
        return sorted(seen)

    def is_full(self) -> bool:
        return len(self.history) == self.size * self.size

    def side_to_move(self) -> int:
        """按黑白子数推断轮到谁（黑先）。对文件加载的任意合法局面同样成立。"""
        blacks = self.cells.count(BLACK)
        whites = self.cells.count(WHITE)
        return BLACK if blacks == whites else WHITE

    def to_grid(self) -> list[str]:
        sym = {EMPTY: ".", BLACK: "X", WHITE: "O"}
        return [
            "".join(sym[self.cells[r * self.size + c]] for c in range(self.size))
            for r in range(self.size)
        ]

    @classmethod
    def from_grid(cls, lines: list[str]) -> "Board":
        board = cls()
        rows = [ln.strip() for ln in lines if ln.strip() and not ln.startswith("#")]
        if len(rows) != SIZE or any(len(r) != SIZE for r in rows):
            raise ValueError("棋盘文件必须是 15 行、每行 15 个字符（. X O）")
        sym = {".": EMPTY, "X": BLACK, "O": WHITE}
        # 直接按行摆子并重算哈希，保证黑先规则下历史顺序合法（黑子数 == 白子数或 +1）
        blacks = sum(r.count("X") for r in rows)
        whites = sum(r.count("O") for r in rows)
        if blacks - whites not in (0, 1):
            raise ValueError(f"黑白子数不合法: 黑 {blacks}, 白 {whites}")
        for r, row in enumerate(rows):
            for c, ch in enumerate(row):
                if ch not in sym:
                    raise ValueError(f"非法字符 {ch!r} 于 ({r}, {c})")
                if sym[ch] != EMPTY:
                    i = board.idx(r, c)
                    board.cells[i] = sym[ch]
                    board.history.append((i, sym[ch]))
                    board.hash ^= ZOBRIST[i][sym[ch]]
        return board

    def __str__(self) -> str:
        header = "   " + " ".join(f"{c:2d}" for c in range(self.size))
        sym = {EMPTY: ".", BLACK: "X", WHITE: "O"}
        rows = [
            f"{r:2d} " + "  ".join(sym[self.cells[r * self.size + c]] for c in range(self.size))
            for r in range(self.size)
        ]
        return "\n".join([header] + rows)