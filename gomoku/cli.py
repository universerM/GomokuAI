"""命令行入口：人机对弈 (play)、AI 自对弈 (selfplay)、局面分析 (solve)。"""

from __future__ import annotations

import argparse
import sys
import time

from .board import BLACK, WHITE, Board
from .engine import DIFFICULTIES, DRAW, Game, choose_move

COLS = "ABCDEFGHIJKLMNO"


def coord(r: int, c: int) -> str:
    return f"{COLS[c]}{r + 1}"


def parse_coord(text: str) -> tuple[int, int] | None:
    """接受 'H8'（列字母+行号）或 '7 7'（行 列，0 起）。"""
    text = text.strip().upper()
    if len(text) >= 2 and text[0] in COLS and text[1:].isdigit():
        c, r = COLS.index(text[0]), int(text[1:]) - 1
        if 0 <= r < 15:
            return r, c
        return None
    parts = text.split()
    if len(parts) == 2 and all(p.isdigit() for p in parts):
        r, c = int(parts[0]), int(parts[1])
        if 0 <= r < 15 and 0 <= c < 15:
            return r, c
    return None


def _settings(args) -> tuple[int, float]:
    depth, limit = DIFFICULTIES[args.difficulty]
    if args.depth is not None:
        depth = args.depth
    if args.time is not None:
        limit = args.time
    return depth, limit


def _describe(decision) -> str:
    if decision.source == "win":
        return "一步成五，直接取胜"
    if decision.source == "block":
        return "封堵对方一步成五"
    res = decision.result
    return (f"搜索深度 {res.depth}，节点 {res.nodes}，"
            f"速度 {res.nps:.0f} 节点/秒，评估 {res.value}")


def cmd_play(args) -> int:
    human = BLACK if args.human == "black" else WHITE
    depth, limit = _settings(args)
    game = Game()
    print("五子棋人机对弈。输入如 H8 或 '7 7'（行 列）；命令：undo / hint / quit")
    print(f"你执 {'黑(X)' if human == BLACK else '白(O)'}，AI 难度 {args.difficulty}\n")
    while game.result is None:
        print(game.board)
        if game.current == human:
            try:
                text = input("\n你的着法> ").strip()
            except (EOFError, KeyboardInterrupt):
                print("\n对局中止。")
                return 0
            if text in ("quit", "q"):
                print("对局中止。")
                return 0
            if text == "undo":
                n = 0
                while game.board.history and game.current != human and n < 2:
                    game.undo()
                    n += 1
                print(f"已悔棋 {n} 步。" if n else "没有可悔的棋。")
                continue
            if text == "hint":
                d = choose_move(game.board, human, depth, limit)
                print(f"建议着法: {coord(*d.move)}（{_describe(d)}）")
                continue
            rc = parse_coord(text)
            if rc is None:
                print("无法识别坐标，请用 H8 或 '7 7' 格式。")
                continue
            try:
                game.play(*rc)
            except ValueError as e:
                print(f"非法着法: {e}")
                continue
            print(f"你落子 {coord(*rc)}")
        else:
            t0 = time.monotonic()
            d = choose_move(game.board, game.current, depth, limit)
            if d.move is None:
                break
            game.play(*d.move)
            print(f"\nAI 落子 {coord(*d.move)}（{_describe(d)}，"
                  f"耗时 {time.monotonic() - t0:.2f}s）")
    print(game.board)
    if game.result == DRAW:
        print("平局：棋盘下满。")
    elif game.result == human:
        print("你赢了！")
    elif game.result is not None:
        print("AI 获胜。")
    return 0


def cmd_selfplay(args) -> int:
    depth, limit = _settings(args)
    game = Game()
    record = []
    while game.result is None and len(game.board.history) < args.max_moves:
        d = choose_move(game.board, game.current, depth, limit)
        if d.move is None:
            break
        sym = "X" if game.current == BLACK else "O"
        record.append(f"{len(game.board.history) + 1}. {sym} {coord(*d.move)}")
        game.play(*d.move)
        if not args.quiet:
            print(record[-1])
    print(game.board)
    if game.result == DRAW or game.result is None:
        outcome = "平局/未分胜负"
    else:
        outcome = "黑(X)胜" if game.result == BLACK else "白(O)胜"
    print(f"结果: {outcome}，共 {len(game.board.history)} 手")
    if args.record:
        with open(args.record, "w", encoding="utf-8") as f:
            f.write("\n".join(record) + f"\n# 结果: {outcome}\n")
            f.write("\n".join(game.board.to_grid()) + "\n")
        print(f"棋谱已保存至 {args.record}")
    return 0


def cmd_solve(args) -> int:
    with open(args.board_file, encoding="utf-8") as f:
        board = Board.from_grid(f.readlines())
    player = BLACK if args.side == "black" else WHITE if args.side == "white" \
        else board.side_to_move()
    print(board)
    print(f"分析 {'黑(X)' if player == BLACK else '白(O)'} 的最佳着法"
          f"（深度上限 {args.depth}，限时 {args.time}s）...\n")
    d = choose_move(board, player, args.depth, args.time)
    if d.move is None:
        print("无合法着法。")
        return 1
    print(f"最佳着法: {coord(*d.move)}  (行,列)={d.move}")
    print(f"决策来源: {d.source}（{_describe(d)}）")
    if d.result and d.result.pv:
        print("主要变例: " + " ".join(coord(*m) for m in d.result.pv))
    return 0


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="gomoku", description="GomokuAI 五子棋 AI")
    sub = parser.add_subparsers(dest="command", required=True)

    def add_common(p, default_diff="normal"):
        p.add_argument("--difficulty", choices=list(DIFFICULTIES), default=default_diff)
        p.add_argument("--depth", type=int, default=None, help="覆盖搜索深度上限")
        p.add_argument("--time", type=float, default=None, help="覆盖每步限时（秒）")

    p = sub.add_parser("play", help="人机对弈")
    p.add_argument("--human", choices=["black", "white"], default="black")
    add_common(p)
    p.set_defaults(func=cmd_play)

    p = sub.add_parser("selfplay", help="AI 自对弈")
    p.add_argument("--max-moves", type=int, default=225)
    p.add_argument("--record", default=None, help="保存棋谱的文件路径")
    p.add_argument("--quiet", action="store_true")
    add_common(p)
    p.set_defaults(func=cmd_selfplay)

    p = sub.add_parser("solve", help="分析局面文件，输出最佳着法")
    p.add_argument("board_file")
    p.add_argument("--side", choices=["black", "white", "auto"], default="auto")
    add_common(p, default_diff="hard")
    p.set_defaults(func=cmd_solve)

    args = parser.parse_args(argv)
    return args.func(args)


if __name__ == "__main__":
    sys.exit(main())