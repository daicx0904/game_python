# 手势贪吃蛇（game_python）

基于 OpenCV + MediaPipe 摄像头手势识别的贪吃蛇小游戏，使用 Pygame 渲染。移动食指控制蛇头，食指与拇指捏合进行点击。

## 玩法

- 共 5 关，每关吃满 5 个食物进入下一关，第 5 关吃满即通关。
- 撞到障碍物、第 3 关起撞墙都会死亡。
- 死亡后可答题复活（答对继续，答错结束本局），每局共 3 次复活机会。
- 复活题目来自本地题库 `game/questions.json`（30 道）；可选实时生成（见下）。

## 环境要求

- [uv](https://docs.astral.sh/uv/)（管理 Python 与依赖）
- Python 3.12.10（uv 根据 `.python-version` 自动准备）
- 可用摄像头

## 快速开始

```bash
uv sync
uv run python game/main.py
```

画面默认按 1.5 倍放大摄像头。如需更大画面（例如 1920×1080 屏幕配 540×540 摄像头），用 `--scale`：

```bash
uv run python game/main.py --scale 2.0
```

也可指定摄像头：`uv run python game/main.py --camera 1`。游戏元素（蛇、食物、障碍物）为固定屏幕像素，放大系数只放大画面，不会把它们一起等比放大。

运行后可用键位：`空格` 开始，`q` 退出，`b` 返回主菜单，`r`（结束画面）重开，`t`/`y` 调整捏合阈值。

## 可选：AI 实时出题

默认使用本地题库，无需任何密钥。如需让复活题实时生成：

```bash
uv sync --extra llm
uv run python game/main.py
```

首次运行会提示你粘贴 DeepSeek API Key，并保存到 `game/.api_key`（已加入 `.gitignore`，不会被提交）；之后自动读取，也可随时编辑该文件更换 Key。启动时会后台预缓存几道题，死亡时直接取用、用完自动补题。

出题时会随机打乱选项顺序并重排 ABCD，避免背序号。生成失败或无 Key 时自动回退本地题库，游戏不受影响。

## 测试

```bash
uv run pytest
```

## 文件说明

| 文件 | 说明 |
| --- | --- |
| `game/main.py` | 游戏入口（命令行参数、启动） |
| `game/app.py` | `Game`：摄像头 → pygame 主循环与状态机 |
| `game/snake.py` | `SnakeGame`：关卡/移动/碰撞/复活与界面绘制 |
| `game/obstacle.py` | `Obstacle`：障碍物实体与几何工具 |
| `game/constants.py` | 游戏常量与字体加载 |
| `game/hand.py` | `HandBind`：摄像头 + MediaPipe 手势关键点 |
| `game/hand_landmarker.task` | MediaPipe 手部关键点模型（约 7.8MB，随仓库打包） |
| `game/question.py` | `QuestionManager`：本地题库 + 可选 AI 出题 |
| `game/questions.json` | 本地题库 |
| `game/example.py` | 手部关键点识别示例 |
| `camera_find.py` | 枚举可用摄像头 |

## 依赖管理

```bash
uv add <package>      # 新增依赖并更新 pyproject.toml / uv.lock
uv remove <package>   # 移除依赖
uv lock               # 仅更新锁文件
uv sync               # 按锁文件同步环境
```

MediaPipe 使用 1.x 的 Tasks API（`HandLandmarker`），模型文件 `game/hand_landmarker.task` 已随仓库打包（约 7.8MB）。
