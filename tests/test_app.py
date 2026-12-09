import numpy as np

import app


def test_get_finger_positions_mirrors_and_scales():
    g = object.__new__(app.Game)
    g.winsize = (1280, 960)
    g.scale_factor = 2.0

    landmarks = [[(0, 0)] * 21]
    landmarks[0][8] = (100, 50)
    landmarks[0][4] = (60, 40)

    index_pos, thumb_pos = g.get_finger_positions(landmarks)
    assert index_pos == (1080, 100)
    assert thumb_pos == (1160, 80)


def test_get_finger_positions_empty():
    g = object.__new__(app.Game)
    g.winsize = (1280, 960)
    g.scale_factor = 2.0
    assert g.get_finger_positions([]) == (None, None)


def test_cv2_to_pygame_swaps_axes():
    g = object.__new__(app.Game)
    img = np.zeros((48, 64, 3), np.uint8)
    surf = g.cv2_to_pygame(img)
    assert surf.get_size() == (64, 48)
