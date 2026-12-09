"""题目管理。

- 本地题库 ``questions.json`` 是可靠来源，永远可用。
- 可选：设置环境变量 ``DEEPSEEK_API_KEY`` 后，后台实时调用 DeepSeek 生成题目；
  未配置、未安装 openai 或生成失败时自动回退到本地题库。
"""

from __future__ import annotations

import json
import os
import random
import threading
from pathlib import Path

# 题库与本文件同目录，避免受运行时工作目录影响
_LOCAL_BANK = Path(__file__).with_name("questions.json")


def _load_local() -> list:
    try:
        data = json.loads(_LOCAL_BANK.read_text(encoding="utf-8"))
        if isinstance(data, list):
            return data
    except Exception:
        pass
    return []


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


class QuestionManager:
    def __init__(self) -> None:
        self._local = _load_local()
        self._api_key = os.environ.get("DEEPSEEK_API_KEY", "").strip()
        self._ai_ready: list = []
        self._lock = threading.Lock()
        self._generating = False
        if self._api_key:
            self._prefetch()

    @property
    def ai_enabled(self) -> bool:
        return bool(self._api_key)

    def get_random_question(self) -> dict | None:
        """返回一道题：优先使用已生成的 AI 题，否则用本地题库兜底。"""
        question = None

        with self._lock:
            if self._ai_ready:
                question = self._ai_ready.pop(0)

        if question is None and self._local:
            question = random.choice(self._local)

        self._prefetch()
        return question

    def check_answer(self, question, user_answer_index: int) -> bool:
        if not question or "correct" not in question:
            return False
        return question["correct"] == user_answer_index

    def _prefetch(self) -> None:
        """后台预生成一道 AI 题，供下一次复活使用。"""
        if not self._api_key or self._generating:
            return
        self._generating = True
        threading.Thread(target=self._generate, daemon=True).start()

    def _generate(self) -> None:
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
                timeout=10,
            )
            question = _parse_ai_answer(resp.choices[0].message.content)
            if question:
                with self._lock:
                    self._ai_ready.append(question)
        except Exception:
            # 未安装 openai、无网络或接口异常时，静默回退到本地题库
            pass
        finally:
            self._generating = False
