"""性能对比实验：朴素 Minimax / Alpha-Beta / Alpha-Beta+置换表。

同一局面、同一着法集合与排序（宽度 8），比较节点数与耗时；
三者根节点估值必须一致（正确性交叉验证）。

用法：python scripts/benchmark.py
"""

import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from gomoku.board import BLACK, WHITE, Board, opponent
from gomoku.cli import parse_coord
from gomoku.evaluate import Evaluator, move_heuristic
from gomoku.search import WIN, Searcher

WIDTH = 8


def minimax(board, ev, player, depth, counter):
    counter[0] += 1
    if depth == 0:
        return ev.score(player)
    moves = board.candidates()
    moves.sort(key=lambda i: move_heuristic(board, i, player), reverse=True)
    moves = moves[:WIDTH]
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
            val = -minimax(board, ev, opponent(player), depth - 1, counter)
        board.undo()
        ev.update(i)
        best = max(best, val)
    return best


def opening_board():
    b = Board()
    for (r, c), p in {(7, 7): BLACK, (7, 8): WHITE, (8, 8): BLACK, (6, 6): WHITE}.items():
        b.place(r, c, p)
    return b


def midgame_board():
    b = Board()
    record = (Path(__file__).resolve().parent.parent / "examples" / "selfplay_record.txt")
    n = 0
    for line in record.read_text(encoding="utf-8").splitlines():
        parts = line.split()
        if len(parts) == 3 and parts[1] in ("X", "O") and n < 12:
            b.place(*parse_coord(parts[2]), BLACK if parts[1] == "X" else WHITE)
            n += 1
    return b


def run():
    print(f"着法宽度 {WIDTH}；节点数含所有内部节点；时间单位秒")
    print(f"{'局面':<8}{'深度':<5}{'算法':<22}{'节点数':>10}{'耗时':>9}{'估值':>12}")
    for name, board in (("开局", opening_board()), ("中局", midgame_board())):
        for depth in (2, 3, 4):
            results = []
            counter = [0]
            ev = Evaluator(board)
            t0 = time.monotonic()
            v_mm = minimax(board, ev, BLACK, depth, counter)
            results.append(("Minimax(无剪枝)", counter[0], time.monotonic() - t0, v_mm))

            s = Searcher(board, use_tt=False, root_width=WIDTH, inner_width=WIDTH)
            t0 = time.monotonic()
            v_ab, _ = s.search_root(BLACK, depth)
            results.append(("Alpha-Beta", s.nodes, time.monotonic() - t0, v_ab))

            s = Searcher(board, use_tt=True, root_width=WIDTH, inner_width=WIDTH)
            t0 = time.monotonic()
            v_tt, _ = s.search_root(BLACK, depth)
            results.append((f"Alpha-Beta+TT(命中{s.tt_hits})", s.nodes,
                            time.monotonic() - t0, v_tt))

            assert v_mm == v_ab == v_tt, f"{name} 深度{depth} 估值不一致"
            for algo, nodes, dt, val in results:
                print(f"{name:<8}{depth:<5}{algo:<22}{nodes:>10}{dt:>9.3f}{val:>12}")
    print("\n三种算法估值完全一致（正确性交叉验证通过）。")


if __name__ == "__main__":
    run()