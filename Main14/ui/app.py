"""Окно и главный цикл."""
import sys

import pygame

from config import H, W
from game import Game

from .controller import GameController
from .deck_screen import DeckScreen
from .game_view import GameView
from .painter import Painter


class App:
    def __init__(self):
        pygame.init()
        self.screen = pygame.display.set_mode((W, H))
        pygame.display.set_caption("Battle card Game")
        self.painter = Painter(self.screen)
        self.view = GameView(self.painter)
        self.clock = pygame.time.Clock()
        self.scanlines = pygame.Surface((W, H), pygame.SRCALPHA)
        for y in range(0, H, 4):
            pygame.draw.line(self.scanlines, (0, 0, 0, 55), (0, y), (W, y), 2)

    def events(self):
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                pygame.quit()
                sys.exit()
            yield event

    def show(self):
        self.screen.blit(self.scanlines, (0, 0))
        pygame.display.flip()
        self.clock.tick(60)

    def choose_deck(self, player):
        deck_screen = DeckScreen(self.painter, player)
        ready = False
        while not ready:
            for event in self.events():
                if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
                    ready = deck_screen.click(event.pos) or ready
            deck_screen.draw()
            self.show()
        return deck_screen.counts

    def new_match(self):
        return GameController(Game([self.choose_deck(0), self.choose_deck(1)]))

    def run(self):
        ui = self.new_match()
        while True:
            for event in self.events():
                if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
                    ui.click(event.pos)
                if event.type == pygame.KEYDOWN and event.key == pygame.K_r:
                    ui = self.new_match()
            ui.update()
            self.view.draw(ui)
            self.show()
