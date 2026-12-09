"""交互测试：游戏状态机与键盘交互（不需要摄像头/窗口）。"""

import types

import pygame as pg
import pytest

import app
import snake


@pytest.fixture
def game():
    """构造一个不打开摄像头/窗口的 Game。"""
    g = object.__new__(app.Game)
    g.scale_factor = 1.0
    g.winsize = (640, 480)
    g.screen = pg.Surface((640, 480))
    g.snake_game = snake.SnakeGame(640, 480, 1.0)
    g.game_state = "start_screen"
    g.quit = False
    g.mouse_clicked = False
    return g


# ---------- 状态机：点击按钮 ----------


def test_click_start_enters_playing(game):
    game.snake_game.draw_start_screen = lambda *a, **k: ["start"]

    game.handle_game_states(None, None, None, False)

    assert game.game_state == "playing"
    assert game.snake_game.current_level == 1


def test_playing_without_death_stays_playing(game):
    game.game_state = "playing"
    game.snake_game.game_over = False

    game.handle_game_states(None, None, None, False)

    assert game.game_state == "playing"


def test_death_after_passing_enters_passed(game):
    game.game_state = "playing"
    game.snake_game.game_over = True
    game.snake_game.game_passed = True

    game.handle_game_states(None, None, None, False)

    assert game.game_state == "passed"


def test_death_with_chances_enters_revive_question(game):
    game.game_state = "playing"
    game.snake_game.game_over = True
    game.snake_game.game_passed = False
    game.snake_game.current_revive_chances = 3

    game.handle_game_states(None, None, None, False)

    assert game.game_state == "revive_question"
    assert game.snake_game.current_question is not None
    assert game.snake_game.revive_in_progress is True


def test_death_without_question_ends_game(game, monkeypatch):
    game.game_state = "playing"
    game.snake_game.game_over = True
    game.snake_game.game_passed = False
    game.snake_game.current_revive_chances = 3
    monkeypatch.setattr(
        game.snake_game.question_manager, "get_random_question", lambda: None
    )

    game.handle_game_states(None, None, None, False)

    assert game.game_state == "game_over"


def test_death_without_chances_ends_game(game):
    game.game_state = "playing"
    game.snake_game.game_over = True
    game.snake_game.game_passed = False
    game.snake_game.current_revive_chances = 0

    game.handle_game_states(None, None, None, False)

    assert game.game_state == "game_over"


def test_correct_answer_revives(game):
    game.game_state = "revive_question"
    game.snake_game.current_question = {
        "question": "Q",
        "options": ["A 1", "B 2", "C 3", "D 4"],
        "correct": 2,
    }
    game.snake_game.current_revive_chances = 3
    game.snake_game.draw_revive_question_screen = lambda *a, **k: 2

    game.handle_game_states(None, None, None, False)

    assert game.game_state == "playing"
    assert game.snake_game.game_over is False
    assert game.snake_game.current_revive_chances == 2


def test_wrong_answer_ends_game(game):
    game.game_state = "revive_question"
    game.snake_game.current_question = {
        "question": "Q",
        "options": ["A 1", "B 2", "C 3", "D 4"],
        "correct": 2,
    }
    game.snake_game.current_revive_chances = 3
    game.snake_game.revive_in_progress = True
    game.snake_game.draw_revive_question_screen = lambda *a, **k: 0

    game.handle_game_states(None, None, None, False)

    assert game.game_state == "game_over"
    assert game.snake_game.revive_in_progress is False


def test_restart_from_game_over(game):
    game.game_state = "game_over"
    game.snake_game.score = 123
    game.snake_game.draw_game_over = lambda *a, **k: ["restart"]

    game.handle_game_states(None, None, None, False)

    assert game.game_state == "playing"
    assert game.snake_game.score == 0


def test_menu_from_game_over(game):
    game.game_state = "game_over"
    game.snake_game.draw_game_over = lambda *a, **k: ["menu"]

    game.handle_game_states(None, None, None, False)

    assert game.game_state == "start_screen"


def test_menu_from_passed(game):
    game.game_state = "passed"
    game.snake_game.draw_game_pass_screen = lambda *a, **k: ["menu"]

    game.handle_game_states(None, None, None, False)

    assert game.game_state == "start_screen"


# ---------- 真实绘制路径（无点击）不崩溃 ----------


def test_start_screen_renders(game):
    game.game_state = "start_screen"
    game.handle_game_states(None, None, None, False)
    assert game.game_state == "start_screen"


def test_revive_screen_renders(game):
    game.game_state = "revive_question"
    game.snake_game.current_question = {
        "question": "Q",
        "options": ["A 1", "B 2", "C 3", "D 4"],
        "correct": 0,
    }
    game.snake_game.current_revive_chances = 3
    game.handle_game_states(None, None, None, False)
    assert game.game_state == "revive_question"


def test_game_over_screen_renders(game):
    game.game_state = "game_over"
    game.handle_game_states(None, None, None, False)
    assert game.game_state == "game_over"


def test_passed_screen_renders(game):
    game.game_state = "passed"
    game.handle_game_states(None, None, None, False)
    assert game.game_state == "passed"


# ---------- 键盘交互 ----------


def test_keyboard_quit(game):
    game.handle_keyboard(types.SimpleNamespace(key=pg.K_q))
    assert game.quit is True


def test_keyboard_space_starts(game):
    game.game_state = "start_screen"
    game.handle_keyboard(types.SimpleNamespace(key=pg.K_SPACE))
    assert game.game_state == "playing"


def test_keyboard_b_returns_to_menu(game):
    game.game_state = "playing"
    game.handle_keyboard(types.SimpleNamespace(key=pg.K_b))
    assert game.game_state == "start_screen"


def test_keyboard_restart_when_game_over(game):
    game.game_state = "game_over"
    game.snake_game.score = 50
    game.snake_game.current_level = 4

    game.handle_keyboard(types.SimpleNamespace(key=pg.K_r))

    assert game.game_state == "playing"
    assert game.snake_game.current_level == 1
    assert game.snake_game.score == 0


def test_keyboard_adjusts_pinch_threshold(game):
    before = game.snake_game.pinch_threshold

    game.handle_keyboard(types.SimpleNamespace(key=pg.K_t))
    assert game.snake_game.pinch_threshold == before + 5 * game.scale_factor

    game.handle_keyboard(types.SimpleNamespace(key=pg.K_y))
    assert game.snake_game.pinch_threshold == before
