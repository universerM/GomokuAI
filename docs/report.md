# 课程大作业提交文档：GomokuAI 五子棋 AI

- **姓名：** 马启景
- **院系：** 【请填写院系】
- **课程：** 数据结构与算法（2026 秋季）
- **项目名称：** GomokuAI —— 五子棋 AI（Alpha-Beta 搜索 + 置换表）
- **GitHub 仓库：** 【创建仓库后填写，如 https://github.com/<用户名>/GomokuAI】
- **提交版本：** 标签 `v1.0.0`（评阅时以 `git checkout v1.0.0` 为准）
- **在线演示：** 无（本地命令行 + Tkinter 界面，运行方式见下）

## 一、项目简介

GomokuAI 用纯 Python 标准库实现 15×15 自由规则五子棋的人机对弈与局面分析。
核心是 Negamax + Alpha-Beta 剪枝搜索，配合 Zobrist 哈希置换表、迭代加深限时、
棋型模式评估与增量维护；外层战术层保证一步成五必胜、单点威胁必堵。
提供命令行（对战/自对弈/局面分析）与 Tkinter 图形界面，界面与核心逻辑完全分离。

选题动机：现成棋类 AI 是黑盒，无法用于课程学习；本项目算法透明、决策过程可输出
（深度、节点数、评估值、主要变例），并能与朴素实现对照验证，适合作为课程知识的落地载体。

## 二、核心截图

人机对弈中局（状态栏显示真实搜索统计：深度 3、271 节点、5766 节点/秒）：

![对弈中](images/gui_playing.png)

AI 自对弈终局回放（红圈高亮获胜五连，黑 27 手胜）：

![终局](images/gui_finished.png)

## 三、README 主要内容

### 3.1 功能与运行

环境 Python ≥ 3.10，运行时零第三方依赖；测试需 pytest。仓库根目录下：

```bash
python -m gomoku play --human black --difficulty normal   # 命令行对战
python -m gomoku.gui                                      # 图形界面
python -m gomoku solve examples/fork_win.txt              # 局面分析
python -m gomoku selfplay --depth 2 --time 0.2 --record game.txt
python -m pytest tests/ -q                                # 52 passed
```

### 3.2 课程知识与核心设计

| 模块 | 课程知识 |
| :--- | :--- |
| board.py | 一维数组 + 历史栈（O(1) 落子/撤销）、Zobrist 异或哈希、邻域候选生成 |
| evaluate.py | 字节串模式匹配棋型评估；落子仅重算 4 条受影响线（增量维护） |
| search.py | Negamax、Alpha-Beta 剪枝、散列表置换表（三类条目 + 杀棋分归一化）、迭代加深 |
| engine.py | 战术边界处理、对局状态机 |
| gui.py | 逻辑/界面分离、后台线程 + 队列回主线程 |

复杂度与取舍：候选邻域 + 宽度截断把分支因子从 225 降到 ≤16；
Alpha-Beta 理想排序 O(b^(d/2))，实测深度 4 节点数 4681→438（开局）、3827→114（中局），
且与朴素 Minimax 估值完全一致；置换表默认宽度深度 5 命中 71 次（3095→2781 节点）。
评估为启发式近似、无静态搜索（水平线效应）等局限在 README 第 5 节如实列出。

### 3.3 测试与结果

52 个 pytest 用例全部通过，覆盖：胜负判定（四方向/边界/长连）、非法输入、
增量评估与全量重算逐步一致、剪枝与朴素搜索对照一致、置换表不改变估值、
杀棋距离偏好、超时后棋盘完整性、战术性质、CLI 端到端与自对弈冒烟。
性能实验：`python scripts/benchmark.py`（数据见 docs/benchmark.txt）。

代表性结果：`solve examples/fork_win.txt` 输出最佳着法 I8，评估 99999998（=WIN−2，
三步强制成五），主要变例 I8 E8 J8，与人工推演一致。

### 3.4 来源与 AI 使用声明

使用 Qoder 智能体参与需求梳理、代码初稿、调试、测试与文档；本人完成选题与技术栈决策、
关键设计审查、本机运行验证与取舍判断（详见 README 第 7 节与 docs/ai-collaboration.md
的 3 个真实协作案例）。未复制开源代码；算法为课程标准方法的独立实现。

## 四、提交材料清单

- [x] PDF 主文档（本文件导出）
- [x] 原始 Markdown 附件（本文件）
- [x] 仓库 README、源码、测试、示例、设计文档、协作记录、截图与实验数据
- [x] 提交版本信息（标签 v1.0.0）
- [ ] GitHub 仓库链接（创建仓库并 push 后回填本文件与 PDF）