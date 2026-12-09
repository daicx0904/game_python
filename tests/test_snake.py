import pytest

import constants
import snake
from obstacle import Obstacle


@pytest.fixture
def game():
    return snake.SnakeGame(640, 480, 1.0)


def test_construct(game):
    assert game.width == 640
    assert game.height == 480
    assert game.max_level == 5
    assert game.current_level == 1
    assert len(game.snake_pos) == 3
    assert game.snake_length == 3
    assert game.score == 0
    assert len(game.obstacles) >= 1

    # 食物不与障碍物重叠
    for o in game.obstacles:
        assert o.distance_to_point(game.food_pos) >= constants.FOOD_RADIUS + 12


def test_head_clearance(game):
    head = game.snake_pos[0]
    for o in game.obstacles:
        center = (o.x + o.width // 2, o.y + o.height // 2)
        assert game.distance(center, head) >= constants.SNAKE_HEAD_CLEARANCE


def test_move_towards_finger(game):
    game.snake_pos = [(320, 240), (300, 240), (280, 240)]
    game.snake_length = 3
    game.obstacles = []
    game.food_pos = (600, 240)
    game.last_move_time = 0

    start = game.snake_pos[0]
    game.update((start[0] + 100, start[1]))

    assert game.snake_pos[0][0] > start[0]
    assert game.snake_pos[0][1] == start[1]
    assert game.game_over is False


def test_obstacle_collision_uses_head_radius(game):
    game.snake_pos = [(100, 100), (80, 100), (60, 100)]
    game.snake_length = 3
    # 障碍物左边缘距蛇头中心 13px；向右移动约 8px 后距离 5px < HEAD_RADIUS
    game.obstacles = [Obstacle(113, 90, 20, 20)]
    game.food_pos = (500, 100)
    game.last_move_time = 0

    game.update((500, 100))

    assert game.game_over is True


def test_level_up_after_five_foods(game):
    game.snake_pos = [(320, 240), (300, 240), (280, 240)]
    game.snake_length = 3
    game.obstacles = []
    game.last_move_time = 0

    for _ in range(5):
        game.last_move_time = 0
        game.food_pos = (game.snake_pos[0][0] + 5, game.snake_pos[0][1])
        game.update((game.snake_pos[0][0] + 100, game.snake_pos[0][1]))
        assert game.game_over is False

    assert game.current_level == 2
    assert game.foods_eaten_this_level == 0
    assert game.score > 0


def test_revive_resets_snake(game):
    game.game_over = True
    game.current_revive_chances = 3

    assert game.revive_player() is True
    assert game.game_over is False
    assert len(game.snake_pos) == 3
    assert game.snake_length == 3


def test_revive_blocked_without_chances(game):
    game.game_over = True
    game.current_revive_chances = 0

    assert game.revive_player() is False
    assert game.game_over is True


def test_generate_food_avoids_obstacles(game):
    for _ in range(20):
        game.food_pos = game.generate_food()
        for o in game.obstacles:
            assert o.distance_to_point(game.food_pos) >= constants.FOOD_RADIUS + 12
