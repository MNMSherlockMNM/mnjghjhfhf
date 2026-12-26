"""Где что находится на экране."""
import math

import pygame

END_BUTTON = pygame.Rect(40, 440, 180, 50)
HAMMER_BUTTON = pygame.Rect(40, 385, 180, 45)
READY_BUTTON = pygame.Rect(480, 630, 240, 55)
CLASS_BUTTON = pygame.Rect(950, 25, 220, 50)
CLEAR_BUTTON = pygame.Rect(30, 25, 180, 50)


def cell_rect(player, col, angle):
    """angle 0: игрок 1 снизу; pi: поле развёрнуто к игроку 2."""
    dx, dy = (col - 1.5) * 160, -95 if player == 1 else 95
    x = 585 + dx * math.cos(angle) - dy * math.sin(angle) * 0.5
    y = 250 + dy * math.cos(angle) + dx * math.sin(angle) * 0.35
    return pygame.Rect(round(x) - 75, round(y) - 85, 150, 170)


def hand_rect(i, n):
    step = min(98, 1080 // max(1, n - 1))
    return pygame.Rect(20 + i * step, 525, 94, 140)


def select_buttons(i):
    x, y = 105 + i % 6 * 170, 280 + i // 6 * 250
    return pygame.Rect(x, y, 40, 36), pygame.Rect(x + 100, y, 40, 36)  # минус, плюс
