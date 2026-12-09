import time

import pytest

import question


def _wait_until(predicate, timeout=2.0):
    deadline = time.time() + timeout
    while time.time() < deadline:
        if predicate():
            return True
        time.sleep(0.01)
    return predicate()


def test_local_fallback(monkeypatch, tmp_path):
    monkeypatch.delenv("DEEPSEEK_API_KEY", raising=False)
    monkeypatch.setattr(question, "_KEY_FILE", tmp_path / ".api_key")

    qm = question.QuestionManager()
    assert qm.ai_enabled is False

    q = qm.get_random_question()
    assert q is not None
    assert len(q["options"]) == 4
    assert 0 <= q["correct"] < 4
    assert q["options"][q["correct"]][0] in "ABCD"


def test_shuffle_keeps_correct_text_and_reletters():
    original = {
        "question": "Q",
        "options": ["A 苹果", "B 香蕉", "C 梨", "D 桃"],
        "correct": 1,
    }

    seen = set()
    for _ in range(100):
        q = question._shuffle_options(dict(original))
        assert [o[0] for o in q["options"]] == ["A", "B", "C", "D"]
        assert q["options"][q["correct"]][2:] == "香蕉"
        seen.add(q["correct"])

    # 正确答案应能落到任意位置，防背序号
    assert seen == {0, 1, 2, 3}


def test_shuffle_tolerates_missing_prefix():
    q = question._shuffle_options(
        {"question": "Q", "options": ["苹果", "香蕉", "梨", "桃"], "correct": 0}
    )
    assert [o[0] for o in q["options"]] == ["A", "B", "C", "D"]
    assert q["options"][q["correct"]][2:] == "苹果"


def test_check_answer():
    qm = question.QuestionManager()
    assert qm.check_answer({"correct": 2}, 2) is True
    assert qm.check_answer({"correct": 2}, 1) is False
    assert qm.check_answer(None, 0) is False


def test_ai_cache_prefills_and_refills(monkeypatch, tmp_path):
    monkeypatch.setenv("DEEPSEEK_API_KEY", "fake-key")
    monkeypatch.setattr(question, "_KEY_FILE", tmp_path / ".api_key")
    monkeypatch.setattr(question, "_openai_available", lambda: True)

    class FakeManager(question.QuestionManager):
        def _generate_one(self):
            return {
                "question": "AI",
                "options": ["A 1", "B 2", "C 3", "D 4"],
                "correct": 2,
            }

    qm = FakeManager()
    assert qm.ai_enabled is True

    # 启动即预缓存到队列上限（3 道）
    assert _wait_until(lambda: qm._queue.qsize() == 3)

    # 取一道后，后台线程自动补回 3 道
    assert qm.get_random_question() is not None
    assert _wait_until(lambda: qm._queue.qsize() == 3)


def test_load_api_key_reads_env(monkeypatch, tmp_path):
    monkeypatch.setenv("DEEPSEEK_API_KEY", "env-key")
    monkeypatch.setattr(question, "_KEY_FILE", tmp_path / ".api_key")
    assert question.load_api_key() == "env-key"


def test_ensure_api_key_skip_does_not_write(monkeypatch, tmp_path):
    monkeypatch.delenv("DEEPSEEK_API_KEY", raising=False)
    keyfile = tmp_path / ".api_key"
    monkeypatch.setattr(question, "_KEY_FILE", keyfile)
    monkeypatch.setattr("builtins.input", lambda *a, **k: "")

    assert question.ensure_api_key() == ""
    assert not keyfile.exists()


def test_ensure_api_key_saves(monkeypatch, tmp_path):
    monkeypatch.delenv("DEEPSEEK_API_KEY", raising=False)
    keyfile = tmp_path / ".api_key"
    monkeypatch.setattr(question, "_KEY_FILE", keyfile)
    monkeypatch.setattr("builtins.input", lambda *a, **k: "sk-test")

    assert question.ensure_api_key() == "sk-test"
    assert keyfile.read_text(encoding="utf-8").strip() == "sk-test"
