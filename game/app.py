"""游戏应用层：摄像头到 pygame 的主循环与状态机。"""

import cv2
import pygame as pg

import hand as hd
from snake import SnakeGame


class Game:
    def __init__(self, scale_factor=1.0, camera_id=0):
        pg.init()
        pg.display.set_caption("贪吃蛇")

        self.hand = hd.HandBind(
            camera_id=camera_id,
            handdraw=True,
            draw_fps=False,
            draw_index=False,
            verbose=False,
            max_hands=1,
        )

        original_size = self.hand.get_img_size()
        self.scale_factor = scale_factor
        self.winsize = (
            int(original_size[0] * scale_factor),
            int(original_size[1] * scale_factor),
        )
        self.screen = pg.display.set_mode(self.winsize)
        self.clock = pg.time.Clock()
        self.quit = False

        self.snake_game = SnakeGame(original_size[0], original_size[1], scale_factor)

        self.game_state = "start_screen"
        self.mouse_clicked = False

    def loop(self):
        for event in pg.event.get():
            if event.type == pg.QUIT:
                self.quit = True
                return
            elif event.type == pg.KEYDOWN:
                self.handle_keyboard(event)
            elif event.type == pg.MOUSEBUTTONDOWN:
                if event.button == 1:
                    self.mouse_clicked = True

        success, processed_img, landmarks = self.hand.process_frame()

        if success:
            frame_surface = self.cv2_to_pygame(cv2.flip(processed_img, 1))

            if self.scale_factor != 1.0:
                frame_surface = pg.transform.scale(frame_surface, self.winsize)

            self.screen.blit(frame_surface, (0, 0))

            index_pos, thumb_pos = self.get_finger_positions(landmarks)

            mouse_pos = pg.mouse.get_pos()
            mouse_click = getattr(self, "mouse_clicked", False)
            self.mouse_clicked = False

            self.handle_game_states(index_pos, thumb_pos, mouse_pos, mouse_click)

            pg.display.flip()
            self.clock.tick(60)
        else:
            # 摄像头读取失败时给提示而不是卡死/崩溃
            self.screen.fill((20, 20, 20))
            msg = self.snake_game.font_medium.render(
                "摄像头不可用，请检查设备后重试", True, (255, 80, 80)
            )
            self.screen.blit(
                msg,
                (
                    self.screen.get_width() // 2 - msg.get_width() // 2,
                    self.screen.get_height() // 2 - msg.get_height() // 2,
                ),
            )
            pg.display.flip()
            self.clock.tick(10)

    def cv2_to_pygame(self, cv2_img):
        rgb_img = cv2.cvtColor(cv2_img, cv2.COLOR_BGR2RGB)
        rotated_img = cv2.transpose(rgb_img)
        return pg.surfarray.make_surface(rotated_img)

    def get_finger_positions(self, landmarks):
        index_pos = None
        thumb_pos = None

        if landmarks and len(landmarks) > 0:
            img_height, img_width = self.winsize[1], self.winsize[0]

            original_index_pos = landmarks[0][8]
            original_thumb_pos = landmarks[0][4]

            index_pos = (
                img_width - int(original_index_pos[0] * self.scale_factor),
                int(original_index_pos[1] * self.scale_factor),
            )
            thumb_pos = (
                img_width - int(original_thumb_pos[0] * self.scale_factor),
                int(original_thumb_pos[1] * self.scale_factor),
            )

        return index_pos, thumb_pos

    def handle_keyboard(self, event):
        if event.key == pg.K_q:
            self.quit = True
        elif event.key == pg.K_r and self.game_state == "game_over":
            self.snake_game.current_level = 1
            self.snake_game.reset_game()
            self.game_state = "playing"
        elif event.key == pg.K_SPACE and self.game_state == "start_screen":
            self.game_state = "playing"
        elif event.key == pg.K_b and self.game_state == "playing":
            self.game_state = "start_screen"
        elif event.key == pg.K_t:
            self.snake_game.pinch_threshold += 5 * self.scale_factor
            print(f"捏合阈值调整为: {self.snake_game.pinch_threshold}")
        elif event.key == pg.K_y:
            self.snake_game.pinch_threshold = max(
                10 * self.scale_factor,
                self.snake_game.pinch_threshold - 5 * self.scale_factor,
            )
            print(f"捏合阈值调整为: {self.snake_game.pinch_threshold}")

    def handle_game_states(self, index_pos, thumb_pos, mouse_pos, mouse_click):
        if self.game_state == "start_screen":
            buttons_clicked = self.snake_game.draw_start_screen(
                self.screen, index_pos, thumb_pos, mouse_pos, mouse_click
            )

            for button in buttons_clicked:
                if button == "start":
                    self.snake_game.current_level = 1
                    self.snake_game.reset_game()
                    self.game_state = "playing"

        elif self.game_state == "playing":
            if not self.snake_game.game_over:
                self.snake_game.update(index_pos, thumb_pos)
                self.snake_game.draw(self.screen, index_pos)
            else:
                if self.snake_game.game_passed:
                    self.game_state = "passed"
                elif self.snake_game.current_revive_chances > 0:
                    self.snake_game.current_question = (
                        self.snake_game.question_manager.get_random_question()
                    )
                    if self.snake_game.current_question is None:
                        self.game_state = "game_over"
                    else:
                        self.snake_game.revive_in_progress = True
                        self.game_state = "revive_question"
                else:
                    self.game_state = "game_over"

        elif self.game_state == "passed":
            buttons_clicked = self.snake_game.draw_game_pass_screen(
                self.screen, index_pos, thumb_pos, mouse_pos, mouse_click
            )

            for button in buttons_clicked:
                if button == "menu":
                    self.snake_game.current_level = 1
                    self.snake_game.reset_game()
                    self.game_state = "start_screen"

        elif self.game_state == "revive_question":
            selected_option = self.snake_game.draw_revive_question_screen(
                self.screen, index_pos, thumb_pos, mouse_pos, mouse_click
            )

            if selected_option is not None:
                if self.snake_game.question_manager.check_answer(
                    self.snake_game.current_question, selected_option
                ):
                    self.snake_game.revive_player()
                    self.game_state = "playing"
                    self.snake_game.current_revive_chances -= 1
                else:
                    self.snake_game.revive_in_progress = False
                    self.game_state = "game_over"

        elif self.game_state == "game_over":
            buttons_clicked = self.snake_game.draw_game_over(
                self.screen, index_pos, thumb_pos, mouse_pos, mouse_click
            )

            for button in buttons_clicked:
                if button == "restart":
                    self.snake_game.current_level = 1
                    self.snake_game.reset_game()
                    self.game_state = "playing"
                elif button == "menu":
                    self.snake_game.current_level = 1
                    self.snake_game.reset_game()
                    self.game_state = "start_screen"

    def __del__(self):
        pg.quit()
