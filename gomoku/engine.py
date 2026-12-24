"""引擎层：即时战术判断 + 搜索调度 + 对局状态管理。

战术层保证两类“绝不犯错”：
1. 己方一步成五 → 直接取胜；
2. 对方一步成五且仅有一个威胁点 → 必须封堵。
其余局面交给 Alpha-Beta 搜索。
"""

from __future__ import annotations

from dataclasses import dataclass

from .board import BLACK, WHITE, Board, opponent
from .search import SearchResult, find_best_move

DRAW = -1

DIFFICULTIES = {
    "easy": (2, 0.3),
    "normal": (4, 1.0),
    "hard": (6, 3.0),
}


@dataclass
class MoveDecision:
    move: tuple[int, int] | None
    source: str  # "win" / "block" / "search" / "none"
    result: SearchResult | None = None


def choose_move(board: Board, player: int, max_depth: int = 4,
                time_limit: float = 1.0, use_tt: bool = True) -> MoveDecision:
    cands = board.candidates()
    if not cands:
        return MoveDecision(None, "none")

    for i in cands:
        r, c = board.rc(i)
        board.place(r, c, player)
        win = board.is_win(r, c)
        board.undo()
        if win:
            return MoveDecision((r, c), "win")

    threats = []
    opp = opponent(player)
    for i in cands:
        r, c = board.rc(i)
        board.place(r, c, opp)
        if board.is_win(r, c):
            threats.append((r, c))
        board.undo()
    if len(threats) == 1:
        return MoveDecision(threats[0], "block")

    res = find_best_move(board, player, max_depth, time_limit, use_tt)
    return MoveDecision(res.move, "search", res)


class Game:
    """一局的完整状态：轮到谁、是否结束、获胜连线。供 CLI 与 GUI 共用。"""

    def __init__(self):
        self.board = Board()
        self.current = BLACK
        self.result: int | None = None  # None 进行中；BLACK/WHITE 胜；DRAW 平
        self.win_line: list[int] | None = None

    def play(self, r: int, c: int) -> bool:
        if self.result is not None:
            raise ValueError("对局已结束")
        i = self.board.place(r, c, self.current)
        if self.board.is_win(r, c):
            self.result = self.current
            self.win_line = self.board.winning_line(r, c)
        elif self.board.is_full():
            self.result = DRAW
        else:
            self.current = opponent(self.current)
        return True

    def undo(self) -> bool:
        if not self.board.history:
            return False
        self.board.undo()
        self.result = None
        self.win_line = None
        self.current = self.board.side_to_move()
        return True