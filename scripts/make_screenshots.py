"""生成 README 用截图：真实启动 GUI，AI 真实走子后截取窗口。

用法：python scripts/make_screenshots.py
输出：docs/images/gui_playing.png, docs/images/gui_finished.png
"""

import ctypes
import sys
import time
import tkinter as tk
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from PIL import ImageGrab

from gomoku.board import BLACK, WHITE
from gomoku.cli import parse_coord
from gomoku.gui import GomokuApp

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "docs" / "images"


def wait_ai(app, root, timeout=30):
    t0 = time.monotonic()
    while app.thinking:
        root.update()
        time.sleep(0.02)
        if time.monotonic() - t0 > timeout:
            raise RuntimeError("AI 思考超时")
    root.update()


def grab(root, path):
    root.lift()
    root.attributes("-topmost", True)
    root.focus_force()
    root.update()
    time.sleep(0.4)
    x, y = root.winfo_rootx(), root.winfo_rooty()
    w, h = root.winfo_width(), root.winfo_height()
    ImageGrab.grab(bbox=(x, y, x + w, y + h)).save(path)
    root.attributes("-topmost", False)
    print(f"已保存 {path}")


def shot_playing():
    root = tk.Tk()
    app = GomokuApp(root, human=BLACK, difficulty="normal")
    root.update()
    moves = [(7, 7), (8, 8), (6, 6), (9, 9), (6, 8), (8, 6), (9, 6), (5, 5), (10, 10)]
    played = 0
    for r, c in moves:
        if app.game.result is not None or played >= 4:
            break
        if app.game.board.get(r, c) != 0:
            continue  # AI 可能已占用该点，换备用点
        app.game.play(r, c)
        played += 1
        app.draw()
        app.schedule_ai()
        wait_ai(app, root)
    app.update_status()
    grab(root, OUT / "gui_playing.png")
    root.destroy()


def shot_finished():
    root = tk.Tk()
    # 先以执黑创建（不触发 AI），回放完毕后再改视角，避免后台 AI 干扰回放
    app = GomokuApp(root, human=BLACK, difficulty="normal")
    root.update()
    record = (ROOT / "examples" / "selfplay_record.txt").read_text(encoding="utf-8")
    n = 0
    for line in record.splitlines():
        parts = line.split()
        if len(parts) == 3 and parts[1] in ("X", "O"):
            app.game.play(*parse_coord(parts[2]))
            n += 1
    app.human = WHITE
    app.last_info = f"AI 自对弈棋谱回放：共 {n} 手"
    app.draw()
    app.update_status()
    grab(root, OUT / "gui_finished.png")
    root.destroy()


if __name__ == "__main__":
    try:
        ctypes.windll.shcore.SetProcessDpiAwareness(1)
    except Exception:
        pass
    OUT.mkdir(parents=True, exist_ok=True)
    shot_playing()
    shot_finished()