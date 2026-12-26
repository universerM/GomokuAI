# GomokuAI —— 五子棋 AI（Alpha-Beta 搜索 + 置换表）

仓库地址：https://github.com/universerM/GomokuAI

一个用 **纯 Python 标准库** 实现的五子棋 AI 与对弈程序：核心搜索、评估、棋盘逻辑与界面完全分离，
附带 52 个自动化测试和可复现的性能对比实验。项目目标是把《数据结构与算法》课程中的
**搜索、剪枝、哈希、增量维护、复杂度分析** 落到一个可以玩、可以验证、可以讲清楚的完整项目里。

![对弈中](docs/images/gui_playing.png)
![终局高亮](docs/images/gui_finished.png)

## 1. 项目背景与目标

- **面向谁：** 学习数据结构与算法的同学、想研究棋类搜索算法的爱好者，以及需要课余对弈练习的用户。
- **解决什么问题：** 现成五子棋软件/网页 AI 通常是黑盒，看不到决策过程，无法用于学习；
  教学场景需要一个**算法透明、可解释、可实验**的实现——能输出搜索深度、节点数、评估值、主要变例，
  并能与朴素实现对照验证正确性。
- **已完成功能：**
  - 15×15 自由规则五子棋（五连及以上即胜，无禁手）；
  - 人机对弈：命令行 `play` 与 Tkinter 图形界面，三档难度（搜索深度 2/4/6）；
  - AI 自对弈 `selfplay`，可导出棋谱；局面文件分析 `solve`，输出最佳着法与搜索统计；
  - 悔棋、提示（hint）、胜负判定与获胜连线高亮；
  - 测试套件（52 例）与性能对比实验脚本。

## 2. 课程知识与核心设计

| 模块 | 课程知识 | 要点 |
| :--- | :--- | :--- |
| `gomoku/board.py` | 数组、栈、哈希 | 一维数组棋盘 + 历史栈支持 O(1) 落子/撤销；Zobrist 异或哈希增量维护局面键 |
| `gomoku/evaluate.py` | 模式匹配、增量更新 | 88 条线编码为字节串做棋型匹配；落子只重算受影响的 4 条线，叶子评估 O(1) |
| `gomoku/search.py` | 博弈树搜索、剪枝、散列表 | Negamax + Alpha-Beta 剪枝、迭代加深、限时、置换表（EXACT/LOWER/UPPER 三类条目） |
| `gomoku/engine.py` | 边界条件处理 | 战术层：一步成五直接取胜、单点成五威胁强制封堵 |
| `gomoku/gui.py` | 程序组织、并发 | 界面与逻辑分离；AI 在后台线程搜索，队列 + 事件轮询回主线程 |

**复杂度与取舍（摘要，详见 [docs/design.md](docs/design.md)）：**

- 候选着法限制在已有棋子周围 2 格内，把分支因子从 225 降到约 30–50；
  搜索再按启发式排序截断到根 16 / 内层 10，是“宽度换深度”的近似取舍。
- Alpha-Beta 在理想排序下节点数约 O(b^(d/2))。实测（宽度 8，深度 4）：
  开局局面朴素 Minimax 4681 节点 → Alpha-Beta 438 节点（约 10.7 倍）；
  中局局面 3827 → 114（约 33.6 倍），**三者估值完全一致**。
- 置换表在默认宽度、深度 5 时命中 71 次，节点 3095 → 2781；
  窄宽度下收益有限，文档中如实说明。
- 评估函数是启发式近似（个别棋型会重复计分），靠搜索深度与战术层兜底；
  无静态搜索（quiescence），存在水平线效应，列为已知局限。

## 3. 安装与运行

**环境：** Python ≥ 3.10（开发验证于 3.10.11，Windows / 跨平台）。
**运行时零第三方依赖**（仅标准库，含 tkinter）；测试需要 pytest。

```bash
git clone https://github.com/universerM/GomokuAI.git && cd GomokuAI
python -m pip install -r requirements.txt   # 仅 pytest，运行程序本身不需要
```

最小使用示例（仓库根目录下直接运行，无需安装）：

```bash
python -m gomoku play --human black --difficulty normal   # 命令行对战，输入 H8 或 "7 7"
python -m gomoku.gui                                      # 图形界面，点击落子
python -m gomoku solve examples/fork_win.txt              # 分析示例局面
python -m gomoku selfplay --depth 2 --time 0.2 --record game.txt
```

`solve` 实际输出（完整记录见 [docs/demo_outputs.txt](docs/demo_outputs.txt)）：

```text
最佳着法: I8  (行,列)=(7, 8)
决策来源: search（搜索深度 3，节点 271，速度 4302 节点/秒，评估 99999998）
主要变例: I8 E8 J8
```

评估 99999998 = WIN−2，即“三步内强制成五”；主要变例给出 黑I8 → 白E8 → 黑J8 的杀棋过程。

局面文件格式：15 行 × 15 字符，`.` 空、`X` 黑、`O` 白，`#` 开头为注释；
轮次按黑白子数自动推断（黑先）。示例见 `examples/`。

## 4. 测试与结果

```bash
python -m pytest tests/ -q        # 52 passed
python scripts/benchmark.py       # 性能对比实验（结果存于 docs/benchmark.txt）
```

| 测试文件 | 覆盖内容 |
| :--- | :--- |
| `tests/test_board.py` | 落子/撤销还原、非法输入、四方向与边界/长连胜负、候选生成、文件读写与轮次推断 |
| `tests/test_evaluate.py` | 棋型分值排序、颜色对称性、**增量评估与全量重算在 80 步随机对局中逐 step 一致** |
| `tests/test_search.py` | **Alpha-Beta 与朴素 Minimax 同集合估值一致**（深度 2/3/4）、置换表不改变估值、杀棋距离偏好、限时返回、棋盘状态不变性、主要变例 |
| `tests/test_engine.py` | 一步取胜、强制封堵、先己后人、双威胁合法性、对局状态机、自对弈冒烟 |
| `tests/test_cli.py` | 坐标解析、solve/selfplay 端到端、棋谱导出 |

性能对比（宽度 8，同一着法集合；完整数据 [docs/benchmark.txt](docs/benchmark.txt)）：

| 局面 | 深度 | Minimax 节点 | Alpha-Beta 节点 | +置换表节点 | 估值一致 |
| :--- | :--- | ---: | ---: | ---: | :---: |
| 开局 | 4 | 4681 | 438 | 410 | ✓ |
| 中局 | 4 | 3827 | 114 | 114 | ✓ |

边界与异常情况：越界/重复落子抛出明确错误；超时中断搜索后棋盘完整恢复（有回归测试）；
对方双威胁（必败局面）仍返回合法着法；空棋盘候选为天元。

## 5. 局限与改进

- **规则：** 自由规则，无禁手（专业规则需另加禁手判定）；
- **搜索：** 无静态搜索/延伸，存在水平线效应；宽度截断可能漏掉窄路好棋（战术层兜底一步杀/堵）；
- **评估：** 个别复合棋型重复计分（如 `0011100` 计两个活三），权重为经验值未系统调参；
- **工程：** 单线程搜索（界面已用后台线程），无开局库、无残局库；
- **后续计划：** 加入静态搜索与四/三延伸、Zobrist 置换表持久化、禁手规则开关、Web 界面。

## 6. 项目结构

```text
GomokuAI/
├── gomoku/               # 核心包
│   ├── board.py          # 棋盘、胜负、Zobrist 哈希、候选生成
│   ├── evaluate.py       # 棋型评估与增量维护
│   ├── search.py         # Negamax + Alpha-Beta + 置换表 + 迭代加深
│   ├── engine.py         # 战术层、难度、对局状态机
│   ├── cli.py            # play / selfplay / solve
│   └── gui.py            # Tkinter 界面
├── tests/                # 52 个 pytest 用例
├── examples/             # 示例局面与自对弈棋谱
├── scripts/              # 性能实验与截图脚本
├── docs/                 # 设计文档、协作记录、截图、实验数据、提交报告
├── README.md
├── requirements.txt
└── LICENSE               # MIT
```

## 7. 来源与 AI 使用声明

```text
使用工具：Qoder 智能体（Qoder Desktop，学校提供的 Qoder 服务）
参与环节：需求梳理与选题比较、全部代码初稿生成、调试修复、测试与实验脚本编写、文档整理
本人完成的设计、修改与判断：
  - 选定题目（五子棋 AI）与技术栈（Python 标准库），确定“可运行 + 可验证 + 可解释”的验收目标；
  - 审查模块划分与关键算法（剪枝、置换表、增量评估），确认与课程知识对应；
  - 在本机运行全部测试与实验，核对结果（52 例通过、三种搜索估值一致）；
  - 对 AI 产出进行取舍：例如将脆弱的置换表断言改为确定性验证（见协作记录案例 3）。
验证方法及结果：pytest 52 例全部通过；Alpha-Beta 与朴素 Minimax 交叉验证估值一致；
  增量评估与全量重算逐步对照一致；性能实验数据见 docs/benchmark.txt。
代表性协作案例或记录位置：docs/ai-collaboration.md（3 个案例，含测试抓出的真实 bug 与修复）
引用与复用的外部资源：
  - 棋型模式表与权重为经典五子棋评估方案的常见取值，自行整理实现（无代码复制）；
  - Alpha-Beta / Negamax / Zobrist 哈希为课程与公开教材中的标准算法，独立实现；
  - 未复制任何开源项目代码；README 组织方式参考了作业说明中的清单要求。
```

## 8. 许可证

MIT，见 [LICENSE](LICENSE)。