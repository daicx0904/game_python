# 手势贪吃蛇（game_python）

基于 OpenCV + MediaPipe 摄像头手势识别的贪吃蛇小游戏，使用 Pygame 渲染。玩家移动食指控制蛇头，食指与拇指捏合进行点击。

## 环境要求

- [uv](https://docs.astral.sh/uv/)（用于管理 Python 与依赖）
- Python 3.12.10（由 uv 根据 `.python-version` 自动准备）
- 可用摄像头

## 快速开始

```bash
# 安装依赖（自动创建 .venv，Python 3.12.10）
uv sync

# 运行（注意：需进入 game/ 目录，程序按相对路径读取 questions.json）
cd game
uv run python game_2.py
```

## 脚本说明

| 脚本 | 说明 |
| --- | --- |
| `game/game_2.py` | 最新版本，5 关，手势 + 鼠标操作 |
| `game/game.py` | 上一版主程序 |
| `game/snake.py` | 10 关、答题复活版本；未安装 `getquestion` 时自动使用内置题库 |
| `game/snake_chinese.py` | 中文渲染版本 |
| `game/example.py` | 手部关键点识别示例 |
| `camera_find.py` | 扫描可用摄像头 |

## 依赖管理

```bash
uv add <package>      # 新增依赖并更新 pyproject.toml / uv.lock
uv remove <package>   # 移除依赖
uv lock               # 仅更新锁文件
uv sync               # 按锁文件同步环境
```

依赖版本已在 `pyproject.toml` 中约束：MediaPipe 固定在 `<0.10.30`，因为 0.10.30 起移除了本项目使用的 `mediapipe.solutions.hands` 旧版 API。

## 联网出题（可选）

`game/getquestion.py` 含本地 API Key，已被 `.gitignore` 排除。如需联网出题，请在本地自行创建该文件，并安装可选依赖：

```bash
uv sync --extra llm
```
