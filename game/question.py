"""题目管理：本地题库兜底，可选 DeepSeek 实时出题。

- 本地题库 ``questions.json`` 为可靠来源，永远可用。
- 可选：配置 DeepSeek API Key 后，后台线程在启动时预生成一批题目缓存起来，
  死亡时直接取用（无缝），用掉一道再异步补一道，无需在死亡时等待。
- API Key 优先读环境变量 ``DEEPSEEK_API_KEY``，否则读本地 ``.api_key`` 文件
  （已加入 .gitignore）：不依赖环境变量，也绝不进版本库。
- 每次出题都会随机打乱选项顺序并重排 ABCD，防止按序号背答案。
"""

from __future__ import annotations

import json
import os
import queue
import random
import re
import threading
import time
from pathlib import Path

# 题库与密钥文件都放在本文件同目录，避免受运行目录影响
_LOCAL_BANK = Path(__file__).with_name("questions.json")
_KEY_FILE = Path(__file__).with_name(".api_key")

_CACHE_SIZE = 3  # 启动时后台预缓存的题目数量
_GEN_ERROR_DELAY = 5.0  # 生成失败后的退避秒数
_GEN_TIMEOUT = 15  # 单次生成请求超时秒数

_OPTION_PREFIX = re.compile(r"^[A-Da-d]\s+")


def _load_local() -> list:
    try:
        data = json.loads(_LOCAL_BANK.read_text(encoding="utf-8"))
        if isinstance(data, list):
            return data
    except Exception:
        pass
    return []


def load_api_key() -> str:
    """优先环境变量，其次本地 .api_key 文件。"""
    env = os.environ.get("DEEPSEEK_API_KEY", "").strip()
    if env:
        return env
    if _KEY_FILE.exists():
        try:
            return _KEY_FILE.read_text(encoding="utf-8").strip()
        except Exception:
            return ""
    return ""


def ensure_api_key() -> str:
    """交互式配置 Key（写入 gitignored 的 .api_key），未配置时每次启动提示。"""
    key = load_api_key()
    if key:
        return key

    try:
        key = input(
            "未检测到 DeepSeek API Key。粘贴 Key 后回车；回车跳过则仅用本地题库: "
        ).strip()
    except (EOFError, OSError):
        key = ""

    if key:
        try:
            _KEY_FILE.write_text(key + "\n", encoding="utf-8")
        except Exception as e:
            print(f"保存 Key 失败: {e}，仅本次进程生效")
        else:
            print(f"已保存到 {_KEY_FILE}（该文件已在 .gitignore 中，不会被提交）")
    return key


def _openai_available() -> bool:
    try:
        import openai  # noqa: F401

        return True
    except Exception:
        return False


def _parse_ai_answer(text: str) -> dict | None:
    """把模型输出解析为 {question, options, correct}，失败返回 None。"""
    lines = [line.strip() for line in text.splitlines() if line.strip()]
    if len(lines) < 6:  # 题干 + 4 个选项 + 答案
        return None

    question = lines[0]
    options = lines[1:5]
    answer = lines[-1].strip().upper()

    if len(answer) != 1 or answer not in "ABCD":
        return None

    return {"question": question, "options": options, "correct": ord(answer) - 65}


def _strip_prefix(option: str) -> str:
    return _OPTION_PREFIX.sub("", option).strip()


def _shuffle_options(question: dict | None) -> dict | None:
    """随机打乱四个选项并重排 ABCD，同时更新 correct 索引。"""
    if not question:
        return question

    options = question.get("options")
    correct = question.get("correct")
    if not isinstance(options, list) or len(options) != 4:
        return question
    if not isinstance(correct, int) or not (0 <= correct < 4):
        return question

    stripped = [_strip_prefix(o) for o in options]
    correct_text = stripped[correct]
    random.shuffle(stripped)
    new_correct = stripped.index(correct_text)

    letters = ("A", "B", "C", "D")
    new_options = [f"{letters[i]} {stripped[i]}" for i in range(4)]
    return {
        "question": question.get("question"),
        "options": new_options,
        "correct": new_correct,
    }


class QuestionManager:
    def __init__(self) -> None:
        self._local = _load_local()
        self._api_key = load_api_key()
        self._queue: queue.Queue = queue.Queue(maxsize=_CACHE_SIZE)
        self._enabled = bool(self._api_key) and _openai_available()

        if self._enabled:
            # 后台线程：启动即预缓存到队列满，消费后自动补题
            threading.Thread(target=self._worker, daemon=True).start()

    @property
    def ai_enabled(self) -> bool:
        return self._enabled

    def get_random_question(self) -> dict | None:
        """返回一道题：优先取已缓存的 AI 题，否则本地题库兜底。"""
        try:
            return _shuffle_options(self._queue.get_nowait())
        except queue.Empty:
            pass

        if self._local:
            return _shuffle_options(random.choice(self._local))
        return None

    def check_answer(self, question, user_answer_index: int) -> bool:
        if not question or "correct" not in question:
            return False
        return question["correct"] == user_answer_index

    def _worker(self) -> None:
        while True:
            question = self._generate_one()
            if question is not None:
                self._queue.put(question)  # 队列满时阻塞，形成自然限流
            else:
                time.sleep(_GEN_ERROR_DELAY)

    def _generate_one(self) -> dict | None:
        try:
            from openai import OpenAI

            client = OpenAI(
                api_key=self._api_key, base_url="https://api.deepseek.com/v1"
            )
            resp = client.chat.completions.create(
                model="deepseek-chat",
                messages=[
                    {"role": "system", "content": "You are a helpful assistant"},
                    {
                        "role": "user",
                        "content": (
                            "请生成一道关于 AI 知识的单选题，难度低，共四个选项。\n"
                            "严格按以下格式输出（不要输出其他内容）：\n"
                            "题目\n"
                            "A 选项\n"
                            "B 选项\n"
                            "C 选项\n"
                            "D 选项\n"
                            "答案序号（如 B）"
                        ),
                    },
                ],
                stream=False,
                timeout=_GEN_TIMEOUT,
            )
            return _parse_ai_answer(resp.choices[0].message.content)
        except Exception:
            return None
