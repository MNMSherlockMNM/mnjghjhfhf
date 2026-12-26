"""Отрисовка партии. Только читает состояние, ничего не меняет."""
import math

import pygame

from config import ATTACK_MS, COLS, LIMIT, MAX_ENERGY, W, ZAP_MS, now_ms

from .assets import ICONS
from .layout import END_BUTTON, HAMMER_BUTTON, cell_rect, hand_rect
from .painter import COLORS, INK, PAPER

RED = (255, 80, 60)


class GameView:
    def __init__(self, painter):
        self.painter = painter
        self.screen = painter.screen

    def draw(self, ui):
        self.screen.fill((24, 38, 48))
        self.draw_field(ui)
        self.draw_cards(ui)
        self.draw_zap(ui)
        self.draw_players(ui)
        self.draw_description(ui)
        self.draw_scales(ui)
        for col in ui.marked:  # жертвы
            pygame.draw.rect(self.screen, (255, 60, 60), cell_rect(ui.game.current, col, ui.angle), 6)
        if not ui.anim and not ui.turning():
            self.draw_controls(ui)

    def draw_field(self, ui):
        for box in ((5, 10, 250, 495), (260, 10, 650, 495), (0, 515, W, 205)):
            pygame.draw.rect(self.screen, (42, 60, 70), box, border_radius=6)
            pygame.draw.rect(self.screen, (80, 125, 125), box, 3, border_radius=6)
        for pl in range(2):
            for col in range(COLS):
                rect = cell_rect(pl, col, ui.angle)
                pygame.draw.rect(self.screen, (30, 46, 56), rect)
                pygame.draw.rect(self.screen, (75, 115, 115), rect, 5)
                pygame.draw.rect(self.screen, (75, 115, 115), rect.inflate(-24, -24), 2)
                self.painter.pixels(ICONS["wrench"], rect.center, 9, (75, 115, 115))

    def draw_board_card(self, ui, pl, col, move=(0, 0)):
        game = ui.game
        card = game.board[pl][col]
        self.painter.card(card, cell_rect(pl, col, ui.angle).inflate(-10, -10).move(move), COLORS[pl],
                          flip=game.current == 1, power=card.power(game, pl))

    def draw_cards(self, ui):
        game = ui.game
        attacker = (game.current, ui.anim[1]) if ui.anim else None
        for pl in range(2):
            for col in range(COLS):
                if game.board[pl][col] and (pl, col) != attacker:
                    self.draw_board_card(ui, pl, col)
        if not attacker:
            return
        _, col, target, start = ui.anim
        t = min(1, (now_ms() - start) / ATTACK_MS)
        swing = math.sin(math.pi * t)  # выпад вперёд и назад
        start_rect = cell_rect(game.current, col, ui.angle)
        hit = cell_rect(1 - game.current, target, ui.angle)
        self.draw_board_card(ui, *attacker,
                             move=((hit.x - start_rect.x) * 0.65 * swing, (hit.y - start_rect.y) * 0.4 * swing))
        if 0.35 < t < 0.75:  # вспышка в месте удара
            pygame.draw.rect(self.screen, RED, hit, 7)
            power = game.board[game.current][col].power(game, game.current)
            self.painter.text(f"-{power}", hit.center, 30, RED, True)

    def draw_zap(self, ui):
        if not ui.zapping():
            return
        owner, col, start = ui.game.zap
        t = (now_ms() - start) / ZAP_MS
        drone = cell_rect(owner, col, ui.angle).center
        victim = cell_rect(1 - owner, col, ui.angle).center
        size = 4 + round(8 * math.sin(math.pi * t))
        pygame.draw.circle(self.screen, PAPER, drone, size * 5)
        pygame.draw.circle(self.screen, RED, drone, size * 5, 4)
        self.painter.pixels(ICONS["drone"], drone, size, RED)
        if t > 0.4:  # выстрел
            end = [a + (b - a) * min(1, (t - 0.4) * 3) for a, b in zip(drone, victim)]
            pygame.draw.line(self.screen, RED, drone, end, 6)
        if t > 0.7:
            self.painter.text("-1", victim, 30, RED, True)

    def draw_players(self, ui):
        game = ui.game
        for pl, y in ((1 - game.current, 30), (game.current, 452)):
            p = game.players[pl]
            self.painter.text(f"Игрок {pl + 1}   Энергия: {p.energy}/{p.limit}   Рука: {len(p.hand)}   "
                              f"Колода: {len(p.deck)}", (270, y), 22, COLORS[pl])

    def hovered(self, ui):
        mouse = pygame.mouse.get_pos()
        hover = None
        for pl in range(2):
            for col in range(COLS):
                if cell_rect(pl, col, ui.angle).collidepoint(mouse):
                    hover = ui.game.board[pl][col]
        if not ui.hidden:
            hand = ui.game.active.hand
            for i, card in enumerate(hand):
                if hand_rect(i, len(hand)).collidepoint(mouse):
                    hover = card
        return hover

    def draw_description(self, ui):
        hover = self.hovered(ui)
        pygame.draw.rect(self.screen, PAPER, (920, 20, 265, 420))
        pygame.draw.line(self.screen, INK, (920, 70), (1185, 70), 3)
        self.painter.text(hover.name if hover else "Описание", (930, 32), 22, INK)
        lines, line = [], ""
        for word in (hover.description if hover else "Наведите мышь на карту.").split():
            if self.painter.fonts[18].size(line + word)[0] > 245:
                lines.append(line)
                line = ""
            line += word + " "
        for i, row in enumerate(lines + [line]):
            self.painter.text(row, (930, 85 + i * 26), 18, INK)

    def draw_scales(self, ui):
        screen, game = self.screen, ui.game
        for i in range(MAX_ENERGY):
            fill = (110, 240, 210) if i < game.active.energy else (10, 16, 24)
            pygame.draw.rect(screen, fill, (25 + i * 36, 25, 28, 52), border_radius=3)
        tilt = max(-LIMIT, min(LIMIT, ui.shown)) * 9
        left, right = (60, 180 - tilt), (200, 180 + tilt)
        pygame.draw.line(screen, PAPER, (130, 160), (130, 290), 8)
        pygame.draw.line(screen, PAPER, (90, 290), (170, 290), 8)
        pygame.draw.line(screen, PAPER, left, right, 8)
        pygame.draw.circle(screen, PAPER, (130, 160), 11)
        for pl, (x, y) in enumerate((left, right)):
            pygame.draw.circle(screen, PAPER, (x, round(y)), 8)
            pygame.draw.lines(screen, PAPER, False, [(x - 35, y + 55), (x, y), (x + 35, y + 55)], 3)
            pygame.draw.rect(screen, PAPER, (x - 40, y + 55, 80, 9))
            load = max(0, -game.balance if pl == 0 else game.balance)
            self.painter.text(f"И{pl + 1}: {load}", (x, y + 80), 18, COLORS[pl], True)
        for i, row in enumerate(game.log[-3:]):
            self.painter.text(row, (10, 315 + i * 21), 13)

    def draw_controls(self, ui):
        game, painter = ui.game, self.painter
        if game.winner is not None:
            painter.text(f"Победил игрок {game.winner + 1}!  R — заново", (W // 2, 610), 30, center=True)
            return
        if ui.hidden:
            painter.text(f"Ход игрока {game.current + 1}. Щёлкните, чтобы открыть карты",
                         (W // 2, 610), 30, COLORS[game.current], True)
            return
        hand = game.active.hand
        for i, card in enumerate(hand):
            color = COLORS[game.current] if card.can_pay(game) else (100, 100, 100)
            rect = hand_rect(i, len(hand))
            if i == ui.selected:
                rect = rect.move(0, -8)
            painter.card(card, rect, color, i == ui.selected)
        if game.need_draw:
            painter.button(HAMMER_BUTTON, f"Колода ({len(game.active.deck)})")
            painter.button(END_BUTTON, "Белка")
            hint = "Возьмите карту: из колоды или белку (кнопки слева)"
        else:
            pygame.draw.rect(self.screen, (230, 90, 70) if ui.hammer else PAPER, HAMMER_BUTTON, border_radius=6)
            painter.pixels(ICONS["hammer"], (70, HAMMER_BUTTON.centery), 5, INK)
            painter.text("Молоток", (145, HAMMER_BUTTON.centery), 22, INK, True)
            painter.button(END_BUTTON, "Конец хода  ->")
            hint = "Выберите карту (зверям отметьте жертвы), затем клетку"
        painter.text(hint, (W // 2, 695), 16, center=True)
