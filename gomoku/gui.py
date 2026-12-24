"""Tkinter 图形界面：点击落子、人机对弈、悔棋、难度选择。

界面只负责展示与交互，全部规则与 AI 逻辑来自 engine/board/search 模块。
AI 搜索在后台线程运行，通过队列 + after 轮询回到主线程落子，避免界面卡死。
"""

from __future__ import annotations

import queue
import threading
import time
import tkinter as tk
from tkinter import ttk

from .board import BLACK, WHITE, SIZE
from .engine import DIFFICULTIES, DRAW, Game, choose_move

CELL, MARGIN = 36, 32
BOARD_PX = MARGIN * 2 + CELL * (SIZE - 1)
BG_WOOD = "#DEB887"
DIFF_LABELS = {"简单": "easy", "普通": "normal", "困难": "hard"}


class GomokuApp:
    def __init__(self, root: tk.Tk, human: int = BLACK, difficulty: str = "normal"):
        self.root = root
        root.title("GomokuAI 五子棋")
        root.resizable(False, False)
        self.human = human
        self.difficulty = difficulty
        self.game = Game()
        self.thinking = False
        self.ai_queue: queue.Queue = queue.Queue()
        self.last_info = ""

        bar = ttk.Frame(root, padding=6)
        bar.pack(fill="x")
        ttk.Button(bar, text="新对局", command=self.new_game).pack(side="left")
        ttk.Button(bar, text="悔棋", command=self.undo).pack(side="left", padx=4)
        ttk.Label(bar, text="执子:").pack(side="left", padx=(10, 2))
        self.side_var = tk.StringVar(value="黑(先手)" if human == BLACK else "白(后手)")
        side = ttk.Combobox(bar, textvariable=self.side_var, width=8, state="readonly",
                            values=["黑(先手)", "白(后手)"])
        side.pack(side="left")
        side.bind("<<ComboboxSelected>>", lambda e: self.new_game())
        ttk.Label(bar, text="难度:").pack(side="left", padx=(10, 2))
        self.diff_var = tk.StringVar(
            value=[k for k, v in DIFF_LABELS.items() if v == difficulty][0])
        diff = ttk.Combobox(bar, textvariable=self.diff_var, width=5, state="readonly",
                            values=list(DIFF_LABELS))
        diff.pack(side="left")
        diff.bind("<<ComboboxSelected>>",
                  lambda e: setattr(self, "difficulty", DIFF_LABELS[self.diff_var.get()]))

        self.canvas = tk.Canvas(root, width=BOARD_PX, height=BOARD_PX,
                                bg=BG_WOOD, highlightthickness=0)
        self.canvas.pack(padx=8, pady=(0, 4))
        self.canvas.bind("<Button-1>", self.on_click)
        self.status = ttk.Label(root, text="", padding=(8, 4), anchor="w")
        self.status.pack(fill="x")

        self.draw()
        self.update_status()
        if self.game.current != self.human:
            self.schedule_ai()
        root.after(50, self.poll_ai)

    # ---------- 交互 ----------

    def new_game(self):
        if self.thinking:
            return
        self.human = BLACK if self.side_var.get().startswith("黑") else WHITE
        self.game = Game()
        self.last_info = ""
        self.draw()
        self.update_status()
        if self.game.current != self.human:
            self.schedule_ai()

    def undo(self):
        if self.thinking:
            return
        n = 0
        while self.game.board.history and self.game.current != self.human and n < 2:
            self.game.undo()
            n += 1
        self.last_info = ""
        self.draw()
        self.update_status()

    def on_click(self, event):
        if self.thinking or self.game.result is not None:
            return
        if self.game.current != self.human:
            return
        c = round((event.x - MARGIN) / CELL)
        r = round((event.y - MARGIN) / CELL)
        if not (0 <= r < SIZE and 0 <= c < SIZE):
            return
        if abs(event.x - (MARGIN + c * CELL)) > CELL * 0.45:
            return
        if abs(event.y - (MARGIN + r * CELL)) > CELL * 0.45:
            return
        try:
            self.game.play(r, c)
        except ValueError:
            return
        self.draw()
        self.update_status()
        self.schedule_ai()

    # ---------- AI 线程 ----------

    def schedule_ai(self):
        if self.game.result is not None or self.game.current == self.human:
            return
        self.thinking = True
        self.update_status()
        game = self.game
        depth, limit = DIFFICULTIES[self.difficulty]

        def worker():
            t0 = time.monotonic()
            decision = choose_move(game.board, game.current, depth, limit)
            self.ai_queue.put((game, decision, time.monotonic() - t0))

        threading.Thread(target=worker, daemon=True).start()

    def poll_ai(self):
        try:
            game, decision, elapsed = self.ai_queue.get_nowait()
        except queue.Empty:
            pass
        else:
            self.thinking = False
            if game is self.game and decision.move is not None:
                game.play(*decision.move)
                res = decision.result
                if res is not None:
                    self.last_info = (f"AI: 深度{res.depth} 节点{res.nodes} "
                                      f"{res.nps:.0f}n/s 评估{res.value} "
                                      f"耗时{elapsed:.2f}s")
                else:
                    self.last_info = f"AI: 战术{'取胜' if decision.source == 'win' else '封堵'}"
                self.draw()
                self.update_status()
        self.root.after(50, self.poll_ai)

    # ---------- 绘制 ----------

    def xy(self, r: int, c: int) -> tuple[int, int]:
        return MARGIN + c * CELL, MARGIN + r * CELL

    def draw(self):
        cv = self.canvas
        cv.delete("all")
        for k in range(SIZE):
            x0, y0 = self.xy(k, 0)
            x1, y1 = self.xy(k, SIZE - 1)
            cv.create_line(x0, y0, x1, y1, fill="#5B4023")
            cv.create_line(y0, x0, y1, x1, fill="#5B4023")
        for r, c in ((3, 3), (3, 11), (11, 3), (11, 11), (7, 7)):
            x, y = self.xy(r, c)
            cv.create_oval(x - 3, y - 3, x + 3, y + 3, fill="#5B4023")
        for i, player in enumerate(self.game.board.cells):
            if player == 0:
                continue
            r, c = divmod(i, SIZE)
            x, y = self.xy(r, c)
            rad = CELL // 2 - 2
            fill = "#1A1A1A" if player == BLACK else "#FAFAFA"
            cv.create_oval(x - rad, y - rad, x + rad, y + rad,
                           fill=fill, outline="#333333")
        if self.game.board.history:
            i, _ = self.game.board.history[-1]
            r, c = divmod(i, SIZE)
            x, y = self.xy(r, c)
            cv.create_oval(x - 4, y - 4, x + 4, y + 4, outline="#E03030", width=2)
        if self.game.win_line:
            for i in self.game.win_line:
                r, c = divmod(i, SIZE)
                x, y = self.xy(r, c)
                cv.create_oval(x - 6, y - 6, x + 6, y + 6, outline="#E03030", width=2)

    def update_status(self):
        if self.game.result == DRAW:
            text = "平局：棋盘下满。"
        elif self.game.result == self.human:
            text = "你赢了！点击“新对局”再来一盘。"
        elif self.game.result is not None:
            text = "AI 获胜。点击“新对局”再来一盘。"
        elif self.thinking:
            text = "AI 思考中..."
        else:
            turn = "黑(X)" if self.game.current == BLACK else "白(O)"
            text = f"轮到{turn}，点击棋盘交叉点落子。"
        if self.last_info:
            text += "    " + self.last_info
        self.status.config(text=text)


def main():
    root = tk.Tk()
    GomokuApp(root)
    root.mainloop()


if __name__ == "__main__":
    main()