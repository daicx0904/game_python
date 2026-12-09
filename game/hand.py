"""摄像头 + MediaPipe 手部关键点识别（HandLandmarker / Tasks API）。"""

import time
from pathlib import Path

import cv2
import mediapipe as mp
from mediapipe.tasks.python import BaseOptions
from mediapipe.tasks.python.vision import (
    HandLandmarker,
    HandLandmarkerOptions,
    HandLandmarksConnections,
    RunningMode,
)

# 模型文件与本文件同目录，避免受运行时工作目录影响
_MODEL_PATH = Path(__file__).with_name("hand_landmarker.task").resolve()


class HandBind:
    def __init__(
        self,
        camera_id: int = 0,
        handdraw: bool = False,
        draw_fps: bool = False,
        draw_index: bool = False,
        verbose: bool = False,
        max_hands: int = 2,
        detection_confidence: float = 0.5,
        tracking_confidence: float = 0.5,
    ):
        self.handdraw = handdraw
        self.draw_fps = draw_fps
        self.draw_index = draw_index
        self.verbose = verbose
        self._released = False

        self.cap = cv2.VideoCapture(camera_id)
        if not self.cap.isOpened():
            raise ValueError(f"无法打开摄像头 {camera_id}")

        options = HandLandmarkerOptions(
            base_options=BaseOptions(model_asset_path=str(_MODEL_PATH)),
            running_mode=RunningMode.VIDEO,
            num_hands=max_hands,
            min_hand_detection_confidence=detection_confidence,
            min_hand_presence_confidence=detection_confidence,
            min_tracking_confidence=tracking_confidence,
        )
        self.hands = HandLandmarker.create_from_options(options)

        self.frame_count = 0
        self.fps = 0
        self.start_time = time.time()

    def fps_calculate(self, img) -> None:
        """计算并显示 FPS"""
        if not self.draw_fps:
            return

        self.frame_count += 1
        elapsed_time = time.time() - self.start_time

        if elapsed_time >= 1:
            self.fps = self.frame_count / elapsed_time
            self.frame_count = 0
            self.start_time = time.time()

        cv2.putText(
            img,
            f"FPS: {self.fps:.2f}",
            (10, 30),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.7,
            (0, 255, 0),
            2,
        )

    def _draw_landmarks(self, img, hand_landmarks) -> None:
        """手动画出关键点与连线（替代已移除的 solutions.drawing_utils）。"""
        h, w = img.shape[:2]
        points = [(int(lm.x * w), int(lm.y * h)) for lm in hand_landmarks]

        for conn in HandLandmarksConnections.HAND_CONNECTIONS:
            cv2.line(img, points[conn.start], points[conn.end], (0, 255, 0), 2)

        for x, y in points:
            cv2.circle(img, (x, y), 3, (0, 0, 255), -1)

    def process_frame(self):
        """处理单帧图像，返回 (成功, 图像, 每只手关键点像素坐标列表)"""
        if self._released:
            return False, None, []

        ret, img = self.cap.read()
        if not ret:
            return False, None, []

        imgrgb = cv2.cvtColor(img, cv2.COLOR_BGR2RGB)
        mp_image = mp.Image(image_format=mp.ImageFormat.SRGB, data=imgrgb)
        timestamp_ms = int(time.monotonic() * 1000)
        result = self.hands.detect_for_video(mp_image, timestamp_ms)

        img_height, img_width = img.shape[:2]
        hand_landmarks_list = []

        if result.hand_landmarks:
            for hand_idx, hand_landmarks in enumerate(result.hand_landmarks):
                if self.handdraw:
                    self._draw_landmarks(img, hand_landmarks)

                current_hand_landmarks = []

                for i, lm in enumerate(hand_landmarks):
                    x_pos, y_pos = int(lm.x * img_width), int(lm.y * img_height)
                    current_hand_landmarks.append((x_pos, y_pos))

                    if self.draw_index:
                        cv2.putText(
                            img,
                            str(i),
                            (x_pos - 15, y_pos + 5),
                            cv2.FONT_HERSHEY_COMPLEX,
                            0.3,
                            (0, 255, 255),
                            1,
                        )

                    if self.verbose and hand_idx == 0:
                        print(f"Hand {hand_idx}, Landmark {i}: ({x_pos}, {y_pos})")

                hand_landmarks_list.append(current_hand_landmarks)

        self.fps_calculate(img)
        return True, img, hand_landmarks_list

    def get_img_size(self) -> tuple[int, int]:
        """返回摄像头的宽度和高度"""
        return int(self.cap.get(cv2.CAP_PROP_FRAME_WIDTH)), int(
            self.cap.get(cv2.CAP_PROP_FRAME_HEIGHT)
        )

    def __release(self):
        if self._released:
            return

        self._released = True

        if hasattr(self, "cap") and self.cap.isOpened():
            self.cap.release()

        if hasattr(self, "hands") and self.hands:
            try:
                self.hands.close()
            except Exception as e:
                print(f"关闭 MediaPipe 时出现警告: {e}")

        cv2.destroyAllWindows()
        print("资源已释放")

    def __del__(self):
        """释放资源"""
        if not getattr(self, "_released", True):
            self.__release()
