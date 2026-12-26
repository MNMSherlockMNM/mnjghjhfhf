"""Экран сбора колоды одного игрока."""
import pygame

from cards import BEAST_DECK, MAGE_DECK, ROBOT_DECK, create_card, default_deck
from config import DECK_SIZE, W

from .layout import CLASS_BUTTON, CLEAR_BUTTON, READY_BUTTON, select_buttons
from .painter import COLORS, INK, PAPER

PAGES = [(ROBOT_DECK, "К зверям ->"), (BEAST_DECK, "К магам ->"), (MAGE_DECK, "К роботам ->")]


class DeckScreen:
    def __init__(self, painter, player):
        self.painter = painter
        self.player = player
        self.page = 0
        self.counts = dict.fromkeys(ROBOT_DECK + BEAST_DECK + MAGE_DECK, 0)
        self.counts.update(default_deck())

    @property
    def total(self):
        return sum(self.counts.values())

    def draw(self):
        painter = self.painter
        screen = painter.screen
        screen.fill((24, 38, 48))
        painter.text(f"Игрок {self.player + 1}, соберите колоду: {self.total}/{DECK_SIZE}",
                     (W // 2, 50), 30, COLORS[self.player], True)
        keys, label = PAGES[self.page]
        painter.button(CLEAR_BUTTON, "Очистить", radius=8)
        painter.button(CLASS_BUTTON, label, radius=8)
        info = "Наведите мышь на карту, чтобы узнать эффект."
        for i, key in enumerate(keys):
            card = create_card(key)
            rect = pygame.Rect(105 + i % 6 * 170, 95 + i // 6 * 250, 140, 175)
            painter.card(card, rect, COLORS[self.player])
            if rect.collidepoint(pygame.mouse.get_pos()):
                info = card.description
            minus, plus = select_buttons(i)
            for button, sign in ((minus, "-"), (plus, "+")):
                pygame.draw.rect(screen, PAPER, button, border_radius=6)
                painter.text(sign, button.center, 30, INK, True)
            painter.text(f"x {self.counts[key]}", (rect.centerx, minus.centery), 30, center=True)
        painter.text(info, (W // 2, 600), 22, center=True)
        painter.button(READY_BUTTON, "Готово", 30, PAPER if self.total == DECK_SIZE else (90, 90, 100), 8)

    def click(self, pos):
        """True, если нажато «Готово» с полной колодой."""
        if CLASS_BUTTON.collidepoint(pos):
            self.page = (self.page + 1) % len(PAGES)
            return False
        if CLEAR_BUTTON.collidepoint(pos):
            self.counts.update(dict.fromkeys(self.counts, 0))
        for i, key in enumerate(PAGES[self.page][0]):
            minus, plus = select_buttons(i)
            if minus.collidepoint(pos) and self.counts[key] > 0:
                self.counts[key] -= 1
            if plus.collidepoint(pos) and self.total < DECK_SIZE:
                self.counts[key] += 1
        return READY_BUTTON.collidepoint(pos) and self.total == DECK_SIZE
