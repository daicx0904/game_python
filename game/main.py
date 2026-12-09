"""游戏入口。"""

import argparse

import pygame
import pygame as pg

from app import Game
from question import ensure_api_key


def main():
    parser = argparse.ArgumentParser(description="手势贪吃蛇")
    parser.add_argument(
        "--scale", type=float, default=1.5, help="画面放大系数（如 2.0）"
    )
    parser.add_argument("--camera", type=int, default=0, help="摄像头编号")
    args = parser.parse_args()

    ensure_api_key()

    try:
        game = Game(scale_factor=args.scale, camera_id=args.camera)
    except ValueError as e:
        print(f"启动失败: {e}")
        print("请确认摄像头已连接且未被其他程序占用，可用摄像头见 camera_find.py")
        pg.quit()
        return

    print("贪吃蛇游戏说明:")
    print("- 移动食指来控制蛇头")
    print("- 食指和拇指捏合可以点击按钮，也可以用鼠标点击")
    print("- 吃到红色食物可以增加分数")
    print("- 避免撞到边界和蓝色障碍物")
    print("- 游戏共有5关，难度递增")
    print("- 每吃5个食物进入下一关")
    print("- 每局有3次答题复活机会，答对复活，答错结束本局")
    print(f"- 当前放大系数: {args.scale}")
    print(f"- 捏合阈值: {game.snake_game.pinch_threshold}")
    print(
        "- 实时出题: "
        + (
            "已启用"
            if game.snake_game.question_manager.ai_enabled
            else "未启用（本地题库兜底）"
        )
    )

    while not game.quit:
        game.loop()

    pygame.quit()


if __name__ == "__main__":
    main()
