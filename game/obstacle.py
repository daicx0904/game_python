"""障碍物实体与几何工具。"""

import pygame as pg


def obstacle_center(o):
    return (o.x + o.width // 2, o.y + o.height // 2)


def obstacle_radius(o):
    return min(o.width, o.height) // 2


class Obstacle:
    def __init__(self, x, y, width, height, obstacle_type="rectangle"):
        self.x = x
        self.y = y
        self.width = width
        self.height = height
        self.type = obstacle_type
        self.color = (100, 100, 255)

    def contains_point(self, point):
        x, y = point
        if self.type == "rectangle":
            return (
                self.x <= x <= self.x + self.width
                and self.y <= y <= self.y + self.height
            )
        elif self.type == "circle":
            center_x = self.x + self.width // 2
            center_y = self.y + self.height // 2
            radius = min(self.width, self.height) // 2
            return ((x - center_x) ** 2 + (y - center_y) ** 2) <= radius**2
        return False

    def distance_to_point(self, point):
        """计算点到障碍物的最短距离"""
        x, y = point
        if self.type == "rectangle":
            dx = max(self.x - x, 0, x - (self.x + self.width))
            dy = max(self.y - y, 0, y - (self.y + self.height))
            return (dx**2 + dy**2) ** 0.5
        elif self.type == "circle":
            center_x = self.x + self.width // 2
            center_y = self.y + self.height // 2
            radius = min(self.width, self.height) // 2
            distance_to_center = ((x - center_x) ** 2 + (y - center_y) ** 2) ** 0.5
            return max(0, distance_to_center - radius)
        return float("inf")

    def draw(self, screen):
        if self.type == "rectangle":
            pg.draw.rect(screen, self.color, (self.x, self.y, self.width, self.height))
            pg.draw.rect(
                screen, (255, 255, 255), (self.x, self.y, self.width, self.height), 2
            )
        elif self.type == "circle":
            center = (self.x + self.width // 2, self.y + self.height // 2)
            radius = min(self.width, self.height) // 2
            pg.draw.circle(screen, self.color, center, radius)
            pg.draw.circle(screen, (255, 255, 255), center, radius, 2)
