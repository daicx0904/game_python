"""贪吃蛇核心：关卡、移动、碰撞、复活与各界面绘制。"""

import random
import time

import pygame as pg

from constants import (
    FOOD_RADIUS,
    HEAD_RADIUS,
    OBSTACLE_GAP,
    SEGMENT_DISTANCE,
    SNAKE_HEAD_CLEARANCE,
    SNAKE_LINE_WIDTH,
    WALL_THICKNESS,
    load_font,
)
from obstacle import Obstacle, obstacle_center, obstacle_radius
from question import QuestionManager


class SnakeGame:
    def __init__(self, width=640, height=480, scale_factor=1.0):
        self.score = 0
        self.scale_factor = scale_factor
        self.base_width = width
        self.base_height = height
        # 世界坐标 = 摄像头分辨率 × 放大系数（仅用于窗口与背景缩放）
        self.width = int(width * scale_factor)
        self.height = int(height * scale_factor)

        self.pinch_threshold = 20 * scale_factor
        self.pinch_cooldown = 0.5
        self.last_pinch_time = 0
        self.obstacles = []
        self.current_level = 1
        self.max_level = 5
        self.question_manager = QuestionManager()
        self.max_revive_chances = 3
        self.current_revive_chances = self.max_revive_chances
        self.current_question = None
        self.revive_in_progress = False
        self.game_passed = False

        self.foods_eaten_this_level = 0

        pg.font.init()
        # 字体固定像素，不随放大系数缩放
        self.font_large = load_font(40)
        self.font_medium = load_font(24)
        self.font_small = load_font(16)

        self.line_spacing = 1.5

        self.cursor_color = (255, 255, 0)
        self.pinch_active = False

        self.snake_pos = []
        self.food_pos = (0, 0)

        self.reset_game()

    def reset_game(self):
        self.current_level = 1
        self.obstacles = []

        # 蛇从画面中心出发，随后障碍物会避开蛇头/蛇身
        start_x, start_y = self.width // 2, self.height // 2
        self.snake_pos = [(start_x, start_y)]
        for i in range(1, 3):
            self.snake_pos.append((start_x - i * SEGMENT_DISTANCE, start_y))
        self.snake_length = 3

        self.generate_obstacles()
        self.food_pos = self.generate_food()

        self.score = 0
        self.game_over = False
        self.game_passed = False
        self.last_finger_pos = None
        self.last_thumb_pos = None
        self.last_move_time = time.time()
        self.last_head_pos = self.snake_pos[0]

        self.current_revive_chances = self.max_revive_chances
        self.revive_in_progress = False

        self.foods_eaten_this_level = 0

    def generate_obstacles(self):
        self.obstacles = []

        # 数量随关卡线性增长，避免后期过于密集
        base_count = 4 + self.current_level * 2

        for _ in range(base_count):
            min_size = 20 + self.current_level * random.randint(1, 4)
            max_size = 40 + self.current_level * random.randint(4, 8)
            width = random.randint(min_size, max_size)
            height = random.randint(min_size, max_size)

            for _ in range(60):
                x = random.randint(30, max(31, self.width - width - 30))
                y = random.randint(30, max(31, self.height - height - 30))
                cx, cy = x + width // 2, y + height // 2
                r = min(width, height) // 2

                # 蛇头周围留出空白，避免生成即死亡
                if (
                    self.snake_pos
                    and self.distance((cx, cy), self.snake_pos[0])
                    < SNAKE_HEAD_CLEARANCE
                ):
                    continue
                # 避开蛇身
                if any(
                    self.distance((cx, cy), p) < r + OBSTACLE_GAP
                    for p in self.snake_pos[1:]
                ):
                    continue
                # 障碍物之间保持间距
                if any(
                    self.distance((cx, cy), obstacle_center(o))
                    < r + obstacle_radius(o) + OBSTACLE_GAP
                    for o in self.obstacles
                ):
                    continue

                obstacle_type = "circle" if random.random() < 0.12 else "rectangle"
                self.obstacles.append(Obstacle(x, y, width, height, obstacle_type))
                break

        # 第 3 关起四周加墙
        if self.current_level >= 3:
            bw = WALL_THICKNESS
            self.obstacles.append(Obstacle(0, 0, self.width, bw))
            self.obstacles.append(Obstacle(0, 0, bw, self.height))
            self.obstacles.append(Obstacle(0, self.height - bw, self.width, bw))
            self.obstacles.append(Obstacle(self.width - bw, 0, bw, self.height))

        # 第 5 关中心十字
        if self.current_level == 5:
            cx, cy = self.width // 2, self.height // 2
            w, h = 24, 140
            self.obstacles.append(Obstacle(cx - w // 2, cy - h // 2, w, h))
            self.obstacles.append(Obstacle(cx - h // 2, cy - w // 2, h, w))

    def generate_food(self):
        for _ in range(500):
            food_pos = (
                random.randint(30, max(31, self.width - 30)),
                random.randint(30, max(31, self.height - 30)),
            )
            # 不与障碍物重叠（食物本身占 FOOD_RADIUS）
            if any(
                o.distance_to_point(food_pos) < FOOD_RADIUS + 12 for o in self.obstacles
            ):
                continue
            # 不与蛇身重叠
            if any(
                self.distance(food_pos, p) < FOOD_RADIUS + 20 for p in self.snake_pos
            ):
                continue
            return food_pos
        return (self.width // 2, self.height // 2)

    def distance(self, pos1, pos2):
        return ((pos1[0] - pos2[0]) ** 2 + (pos1[1] - pos2[1]) ** 2) ** 0.5

    def is_pinch_gesture(self, index_pos, thumb_pos):
        if index_pos is None or thumb_pos is None:
            self.pinch_active = False
            return False

        dist = self.distance(index_pos, thumb_pos)
        current_time = time.time()

        if current_time - self.last_pinch_time < self.pinch_cooldown:
            return False

        if dist < self.pinch_threshold:
            self.last_pinch_time = current_time
            self.pinch_active = True
            return True
        else:
            self.pinch_active = False

        return False

    def is_point_in_rect(self, point, rect):
        if point is None:
            return False
        x, y = point
        rx, ry, rw, rh = rect
        return rx <= x <= rx + rw and ry <= y <= ry + rh

    def update_snake_position(self, new_head):
        self.snake_pos.insert(0, new_head)

        if len(self.snake_pos) > self.snake_length:
            self.snake_pos.pop()

    def gamepass(self):
        self.game_passed = True
        self.game_over = True

    def draw_game_pass_screen(
        self, screen, index_pos, thumb_pos, mouse_pos=None, mouse_click=False
    ):
        overlay = pg.Surface((self.width, self.height), pg.SRCALPHA)
        overlay.fill((0, 0, 0, 200))
        screen.blit(overlay, (0, 0))

        title_text = self.font_large.render("恭喜你通过游戏！", True, (255, 255, 0))
        subtitle_text = self.font_medium.render(
            f"最终分数: {self.score}", True, (255, 255, 255)
        )
        level_text = self.font_medium.render(
            f"达到关卡: {self.current_level}", True, (255, 255, 255)
        )

        title_y = self.height // 2 - 100
        screen.blit(
            title_text,
            (self.width // 2 - title_text.get_width() // 2, title_y),
        )

        subtitle_y = title_y + int(title_text.get_height() * self.line_spacing)
        screen.blit(
            subtitle_text,
            (self.width // 2 - subtitle_text.get_width() // 2, subtitle_y),
        )

        level_y = subtitle_y + int(subtitle_text.get_height() * self.line_spacing)
        screen.blit(
            level_text,
            (self.width // 2 - level_text.get_width() // 2, level_y),
        )

        button_width = 200
        button_height = 60
        button_y = level_y + int(level_text.get_height() * self.line_spacing * 2)

        menu_button_rect = (
            self.width // 2 - button_width // 2,
            button_y,
            button_width,
            button_height,
        )

        menu_hover = self.is_point_in_rect(index_pos, menu_button_rect) or (
            mouse_pos and self.is_point_in_rect(mouse_pos, menu_button_rect)
        )

        self.draw_button(
            screen,
            "返回主菜单",
            (menu_button_rect[0], menu_button_rect[1]),
            (menu_button_rect[2], menu_button_rect[3]),
            is_hovered=menu_hover,
        )

        buttons_clicked = []
        pinch_detected = self.is_pinch_gesture(index_pos, thumb_pos)

        if pinch_detected or mouse_click:
            if menu_hover:
                buttons_clicked.append("menu")

        if index_pos:
            self.draw_cursor(screen, index_pos)

        if mouse_pos:
            pg.draw.circle(screen, (255, 255, 0), mouse_pos, 8)

        return buttons_clicked

    def revive_player(self):
        if self.current_revive_chances > 0:
            max_attempts = 100
            for attempt in range(max_attempts):
                start_x = random.randint(100, self.width - 100)
                start_y = random.randint(100, self.height - 100)

                too_close = False
                for obstacle in self.obstacles:
                    if (
                        obstacle.distance_to_point((start_x, start_y))
                        < HEAD_RADIUS + 20
                    ):
                        too_close = True
                        break

                if not too_close:
                    self.snake_pos = [(start_x, start_y)]

                    for i in range(1, 3):
                        self.snake_pos.append((start_x - i * SEGMENT_DISTANCE, start_y))

                    self.snake_length = 3
                    self.food_pos = self.generate_food()

                    self.game_over = False
                    self.game_passed = False
                    self.revive_in_progress = False
                    self.last_finger_pos = None
                    self.last_thumb_pos = None
                    self.last_move_time = time.time()
                    self.last_head_pos = self.snake_pos[0]

                    return True

        return False

    def update(self, finger_pos, thumb_pos=None):
        if self.game_over or self.revive_in_progress:
            return

        current_time = time.time()
        if current_time - self.last_move_time < 0.05:
            return
        self.last_move_time = current_time

        if finger_pos is None:
            if self.last_finger_pos:
                finger_pos = self.last_finger_pos
            else:
                return
        else:
            self.last_finger_pos = finger_pos

        if thumb_pos:
            self.last_thumb_pos = thumb_pos

        x, y = finger_pos
        x = max(20, min(self.width - 20, x))
        y = max(20, min(self.height - 20, y))
        finger_pos = (x, y)

        current_head = self.snake_pos[0]
        dx = finger_pos[0] - current_head[0]
        dy = finger_pos[1] - current_head[1]
        dist = self.distance(current_head, finger_pos)

        min_speed = 2
        max_speed = 8
        min_dist_threshold = 20
        max_dist_threshold = 150

        if dist < 3:
            return

        if dist <= min_dist_threshold:
            move_dist = min_speed
        elif dist >= max_dist_threshold:
            move_dist = max_speed
        else:
            speed_ratio = (dist - min_dist_threshold) / (
                max_dist_threshold - min_dist_threshold
            )
            move_dist = min_speed + speed_ratio * (max_speed - min_speed)

        move_dist = min(move_dist, max_speed)

        dir_x = dx / dist
        dir_y = dy / dist

        new_head = (
            int(current_head[0] + dir_x * move_dist),
            int(current_head[1] + dir_y * move_dist),
        )

        new_x, new_y = new_head
        if self.current_level >= 3:
            if new_x < 0 or new_x >= self.width or new_y < 0 or new_y >= self.height:
                self.game_over = True
                return
        else:
            new_x = max(15, min(self.width - 15, new_x))
            new_y = max(15, min(self.height - 15, new_y))

        new_head = (new_x, new_y)

        # 以整个蛇头圆作为碰撞体积
        for obstacle in self.obstacles:
            if obstacle.distance_to_point(new_head) < HEAD_RADIUS:
                self.game_over = True
                return

        self.update_snake_position(new_head)

        if self.distance(new_head, self.food_pos) < HEAD_RADIUS + FOOD_RADIUS:
            base_score = 10
            level_bonus = self.current_level * 5
            self.score += base_score + level_bonus
            self.snake_length += 1

            self.foods_eaten_this_level += 1

            if self.foods_eaten_this_level >= 5:
                if self.current_level == 5:
                    self.gamepass()
                elif self.current_level < self.max_level:
                    self.current_level += 1
                    self.foods_eaten_this_level = 0
                    self.generate_obstacles()

            self.food_pos = self.generate_food()

    def draw(self, screen, finger_pos=None):
        for obstacle in self.obstacles:
            obstacle.draw(screen)

        if len(self.snake_pos) > 1:
            for i in range(len(self.snake_pos) - 1):
                start_pos = self.snake_pos[i]
                end_pos = self.snake_pos[i + 1]

                color_ratio = i / len(self.snake_pos)
                color = (0, int(200 * (1 - color_ratio)), 0)

                pg.draw.line(screen, color, start_pos, end_pos, SNAKE_LINE_WIDTH)

        if self.snake_pos:
            head_pos = self.snake_pos[0]
            pg.draw.circle(screen, (0, 255, 0), head_pos, HEAD_RADIUS)
            pg.draw.circle(screen, (255, 255, 255), head_pos, HEAD_RADIUS, 2)

        pg.draw.circle(screen, (255, 0, 0), self.food_pos, FOOD_RADIUS)
        pg.draw.circle(screen, (255, 255, 255), self.food_pos, FOOD_RADIUS, 2)

        if finger_pos:
            pg.draw.circle(screen, (255, 255, 0), finger_pos, 6)

        # 左上角信息提示（小号字体）
        hud_x, hud_y = 10, 10
        for text in (
            f"分数: {self.score}",
            f"关卡: {self.current_level}/{self.max_level}",
            f"本关食物: {self.foods_eaten_this_level}/5",
            f"复活: {self.current_revive_chances}",
        ):
            surf = self.font_small.render(text, True, (255, 255, 255))
            screen.blit(surf, (hud_x, hud_y))
            hud_y += int(surf.get_height() * 1.35)

        if self.last_finger_pos is None:
            hint_y = self.height - 40
            hint_text = self.font_medium.render(
                "请把手放在画面内!", True, (255, 255, 0)
            )
            screen.blit(hint_text, (self.width // 2 - 150, hint_y))

    def draw_cursor(self, screen, finger_pos):
        if finger_pos:
            color = (0, 255, 0) if self.pinch_active else (255, 255, 0)
            pg.draw.circle(screen, color, finger_pos, 6)

    def draw_button(self, screen, text, position, size, is_hovered=False):
        x, y = position
        w, h = size

        color = (0, 150, 255) if is_hovered else (0, 100, 200)
        pg.draw.rect(screen, color, (x, y, w, h))
        pg.draw.rect(screen, (255, 255, 255), (x, y, w, h), 2)

        text_surface = self.font_medium.render(text, True, (255, 255, 255))
        text_rect = text_surface.get_rect(center=(x + w // 2, y + h // 2))
        screen.blit(text_surface, text_rect)

        return (x, y, w, h)

    def draw_start_screen(
        self, screen, index_pos, thumb_pos, mouse_pos=None, mouse_click=False
    ):
        overlay = pg.Surface((self.width, self.height), pg.SRCALPHA)
        overlay.fill((0, 0, 0, 180))
        screen.blit(overlay, (0, 0))

        title_text = self.font_large.render("贪吃蛇", True, (0, 255, 0))
        title_y = self.height // 2 - 120
        screen.blit(
            title_text,
            (self.width // 2 - title_text.get_width() // 2, title_y),
        )

        desc_y = title_y + int(title_text.get_height() * self.line_spacing)
        desc_lines = [
            "通关条件: 在第5关吃到5个食物",
            "每关需要吃5个食物进入下一关",
            "第3关开始: 碰到墙壁就会死",
        ]

        for i, line in enumerate(desc_lines):
            desc_text = self.font_small.render(line, True, (255, 255, 255))
            line_y = desc_y + i * int(desc_text.get_height() * self.line_spacing)
            screen.blit(
                desc_text,
                (self.width // 2 - desc_text.get_width() // 2, line_y),
            )

        button_width = 200
        button_height = 60

        last_desc_y = desc_y + len(desc_lines) * int(
            self.font_small.get_height() * self.line_spacing
        )
        button_y = last_desc_y + 20

        start_button_rect = (
            self.width // 2 - button_width // 2,
            button_y,
            button_width,
            button_height,
        )
        start_button_hover = self.is_point_in_rect(index_pos, start_button_rect) or (
            mouse_pos and self.is_point_in_rect(mouse_pos, start_button_rect)
        )
        start_button = self.draw_button(
            screen,
            "开始游戏",
            (start_button_rect[0], start_button_rect[1]),
            (start_button_rect[2], start_button_rect[3]),
            is_hovered=start_button_hover,
        )

        buttons_clicked = []
        pinch_detected = self.is_pinch_gesture(index_pos, thumb_pos)

        if pinch_detected or mouse_click:
            if start_button_hover:
                buttons_clicked.append("start")

        hint1_y = self.height - 80
        hint1 = self.font_small.render("使用手势或鼠标进行交互", True, (255, 255, 0))
        screen.blit(hint1, (self.width // 2 - hint1.get_width() // 2, hint1_y))

        hint2_y = hint1_y + int(hint1.get_height() * self.line_spacing)
        hint2 = self.font_small.render(
            "手势: 捏合点击 | 鼠标: 左键点击", True, (255, 255, 0)
        )
        screen.blit(hint2, (self.width // 2 - hint2.get_width() // 2, hint2_y))

        if index_pos:
            self.draw_cursor(screen, index_pos)

            if thumb_pos:
                dist = self.distance(index_pos, thumb_pos)

                finger_radius = 8
                pg.draw.circle(screen, (255, 0, 0), index_pos, finger_radius, 2)
                pg.draw.circle(screen, (255, 255, 0), thumb_pos, finger_radius, 2)

                if dist < self.pinch_threshold * 2:
                    line_color = (
                        (0, 255, 0) if dist < self.pinch_threshold else (255, 165, 0)
                    )
                    pg.draw.line(screen, line_color, index_pos, thumb_pos, 2)

                if pinch_detected:
                    pinch_text = self.font_medium.render("已点击!", True, (0, 255, 0))
                    screen.blit(
                        pinch_text, (self.width // 2 - pinch_text.get_width() // 2, 30)
                    )

        if mouse_pos:
            pg.draw.circle(screen, (255, 255, 0), mouse_pos, 8)

        return buttons_clicked

    def draw_revive_question_screen(
        self, screen, index_pos, thumb_pos, mouse_pos=None, mouse_click=False
    ):
        """绘制复活问题屏幕"""
        overlay = pg.Surface((self.width, self.height), pg.SRCALPHA)
        overlay.fill((0, 0, 0, 200))
        screen.blit(overlay, (0, 0))

        title_y = 50
        title_text = self.font_large.render("复活挑战!", True, (255, 255, 0))
        screen.blit(
            title_text, (self.width // 2 - title_text.get_width() // 2, title_y)
        )

        revive_y = title_y + int(title_text.get_height() * self.line_spacing)
        revive_text = self.font_medium.render(
            f"剩余复活次数: {self.current_revive_chances}", True, (255, 255, 255)
        )
        screen.blit(
            revive_text, (self.width // 2 - revive_text.get_width() // 2, revive_y)
        )

        option_rects = []
        if self.current_question:
            question_y = revive_y + int(
                revive_text.get_height() * self.line_spacing * 2
            )
            question_text = self.font_medium.render(
                self.current_question["question"], True, (255, 255, 255)
            )
            screen.blit(
                question_text,
                (self.width // 2 - question_text.get_width() // 2, question_y),
            )

            options = self.current_question["options"]
            option_height = 50
            option_width = 400
            start_y = question_y + int(
                question_text.get_height() * self.line_spacing * 2
            )

            # 增加选项之间的间距
            option_spacing = 25  # 从15增加到25

            for i, option in enumerate(options):
                option_rect = (
                    self.width // 2 - option_width // 2,
                    start_y + i * (option_height + option_spacing),
                    option_width,
                    option_height,
                )
                is_hovered = self.is_point_in_rect(index_pos, option_rect) or (
                    mouse_pos and self.is_point_in_rect(mouse_pos, option_rect)
                )
                self.draw_button(
                    screen,
                    option,
                    (option_rect[0], option_rect[1]),
                    (option_rect[2], option_rect[3]),
                    is_hovered,
                )
                option_rects.append((i, option_rect))
        else:
            no_question_y = revive_y + int(
                revive_text.get_height() * self.line_spacing * 2
            )
            no_question_text = self.font_medium.render(
                "正在加载题目...", True, (255, 255, 255)
            )
            screen.blit(
                no_question_text,
                (self.width // 2 - no_question_text.get_width() // 2, no_question_y),
            )

        selected_option = None
        pinch_detected = self.is_pinch_gesture(index_pos, thumb_pos)

        if pinch_detected or mouse_click:
            for option_idx, rect in option_rects:
                if self.is_point_in_rect(index_pos, rect) or (
                    mouse_pos and self.is_point_in_rect(mouse_pos, rect)
                ):
                    selected_option = option_idx
                    break

        if index_pos:
            self.draw_cursor(screen, index_pos)

        if mouse_pos:
            pg.draw.circle(screen, (255, 255, 0), mouse_pos, 8)

        return selected_option

    def draw_game_over(
        self, screen, index_pos, thumb_pos, mouse_pos=None, mouse_click=False
    ):
        self.draw(screen, index_pos)

        overlay = pg.Surface((self.width, self.height), pg.SRCALPHA)
        overlay.fill((0, 0, 0, 180))
        screen.blit(overlay, (0, 0))

        game_over_y = self.height // 2 - 100
        game_over_text = self.font_large.render("游戏结束", True, (255, 0, 0))
        screen.blit(
            game_over_text,
            (self.width // 2 - game_over_text.get_width() // 2, game_over_y),
        )

        score_y = game_over_y + int(game_over_text.get_height() * self.line_spacing)
        score_text = self.font_medium.render(
            f"分数: {self.score}", True, (255, 255, 255)
        )
        screen.blit(
            score_text,
            (self.width // 2 - score_text.get_width() // 2, score_y),
        )

        level_y = score_y + int(score_text.get_height() * self.line_spacing)
        level_text = self.font_medium.render(
            f"达到关卡: {self.current_level}", True, (255, 255, 255)
        )
        screen.blit(
            level_text,
            (self.width // 2 - level_text.get_width() // 2, level_y),
        )

        if self.current_revive_chances == 0:
            no_revive_y = level_y + int(level_text.get_height() * self.line_spacing)
            no_revive_text = self.font_medium.render(
                "复活次数已用尽", True, (255, 0, 0)
            )
            screen.blit(
                no_revive_text,
                (
                    self.width // 2 - no_revive_text.get_width() // 2,
                    no_revive_y,
                ),
            )

        # 调整按钮大小和位置，改为左右排列并放在屏幕下方
        button_width = 180
        button_height = 50

        # 计算按钮起始Y坐标，放在屏幕下方
        button_start_y = self.height - 100

        # 计算按钮之间的间距和起始X坐标
        button_spacing = 40
        total_buttons_width = button_width * 2 + button_spacing
        start_x = (self.width - total_buttons_width) // 2

        # 重新开始按钮 - 左侧
        restart_button_rect = (
            start_x,
            button_start_y,
            button_width,
            button_height,
        )
        restart_hover = self.is_point_in_rect(index_pos, restart_button_rect) or (
            mouse_pos and self.is_point_in_rect(mouse_pos, restart_button_rect)
        )
        self.draw_button(
            screen,
            "重新开始",
            (restart_button_rect[0], restart_button_rect[1]),
            (restart_button_rect[2], restart_button_rect[3]),
            is_hovered=restart_hover,
        )

        # 返回主菜单按钮 - 右侧
        menu_button_rect = (
            start_x + button_width + button_spacing,
            button_start_y,
            button_width,
            button_height,
        )
        menu_hover = self.is_point_in_rect(index_pos, menu_button_rect) or (
            mouse_pos and self.is_point_in_rect(mouse_pos, menu_button_rect)
        )
        self.draw_button(
            screen,
            "返回主菜单",
            (menu_button_rect[0], menu_button_rect[1]),
            (menu_button_rect[2], menu_button_rect[3]),
            is_hovered=menu_hover,
        )

        buttons_clicked = []
        pinch_detected = self.is_pinch_gesture(index_pos, thumb_pos)

        if pinch_detected or mouse_click:
            if restart_hover:
                buttons_clicked.append("restart")
            elif menu_hover:
                buttons_clicked.append("menu")

        if index_pos:
            self.draw_cursor(screen, index_pos)

        if mouse_pos:
            pg.draw.circle(screen, (255, 255, 0), mouse_pos, 8)

        return buttons_clicked
