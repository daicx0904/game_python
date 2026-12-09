import pytest

import obstacle


def test_center_and_radius():
    o = obstacle.Obstacle(10, 20, 40, 60)
    assert obstacle.obstacle_center(o) == (30, 50)
    assert obstacle.obstacle_radius(o) == 20


def test_rect_contains_point_boundaries():
    o = obstacle.Obstacle(10, 10, 100, 50)
    assert o.contains_point((10, 10))
    assert o.contains_point((110, 60))
    assert not o.contains_point((111, 30))
    assert not o.contains_point((50, 61))


def test_rect_distance_to_point():
    o = obstacle.Obstacle(10, 10, 100, 50)
    assert o.distance_to_point((50, 30)) == 0
    assert o.distance_to_point((5, 30)) == 5
    assert o.distance_to_point((0, 0)) == pytest.approx(10 * 2**0.5)


def test_circle_contains_and_distance():
    o = obstacle.Obstacle(0, 0, 40, 40, "circle")  # 中心 (20, 20)，半径 20
    assert o.contains_point((20, 20))
    assert o.contains_point((20, 39))
    assert not o.contains_point((20, 41))
    assert o.distance_to_point((20, 20)) == 0
    assert o.distance_to_point((20, 50)) == 10
