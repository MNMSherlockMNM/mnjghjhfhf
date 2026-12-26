"""Базовое рисование: текст, пиксели, кнопки и карты."""
import pygame

from .assets import ICONS, SPRITES

INK, PAPER = (30, 34, 30), (225, 222, 175)
COLORS = [(90, 215, 200), (230, 120, 90)]
GEM_COLORS = {"green": (40, 160, 70), "orange": (230, 130, 20), "blue": (40, 100, 220)}


class Painter:
    def __init__(self, screen):
        self.screen = screen
        self.fonts = {s: pygame.font.SysFont("arial,dejavusans", s) for s in (13, 14, 16, 18, 22, 30)}

    def text(self, s, pos, size=18, color=(235, 235, 235), center=False):
        img = self.fonts[size].render(s, True, color)
        rect = img.get_rect(center=pos) if center else img.get_rect(topleft=pos)
        self.screen.blit(img, rect)

    def pixels(self, art, center, size, color):
        left = center[0] - len(art[0]) * size // 2
        top = center[1] - len(art) * size // 2
        for y, line in enumerate(art):
            for x, ch in enumerate(line):
                if ch != ".":
                    shade = color if ch == "#" else (30, 140, 130)
                    pygame.draw.rect(self.screen, shade, (left + x * size, top + y * size, size, size))

    def button(self, rect, label, size=22, fill=PAPER, radius=6):
        pygame.draw.rect(self.screen, fill, rect, border_radius=radius)
        self.text(label, rect.center, size, INK, True)

    def name_lines(self, name, width):
        font = self.fonts[14]
        cuts = [i for i, ch in enumerate(name) if ch in " -"]
        if font.size(name)[0] <= width or not cuts:
            return [name]
        pairs = [(name[:i + 1].strip(), name[i + 1:]) for i in cuts]
        return list(min(pairs, key=lambda p: max(font.size(s)[0] for s in p)))

    def card(self, card, rect, color, selected=False, flip=False, power=None):
        screen = self.screen
        pygame.draw.rect(screen, PAPER, rect, border_radius=4)
        pygame.draw.rect(screen, (255, 140, 40) if selected else color, rect, 5 if selected else 3, border_radius=4)
        lines = self.name_lines(card.name, rect.width - 8)
        for i, line in enumerate(lines):
            self.text(line, (rect.centerx, rect.y + 13 + i * 14), 14, INK, True)
        shift = 10 if len(lines) > 1 else 0
        for i in range(card.cost):
            if card.is_beast:
                x = rect.right - 10 - i * 12
                pygame.draw.circle(screen, (180, 40, 40), (x, rect.y + 33 + shift), 5)
                pygame.draw.polygon(screen, (180, 40, 40), [(x - 4, rect.y + 31 + shift), (x, rect.y + 23 + shift), (x + 4, rect.y + 31 + shift)])
            else:
                pygame.draw.rect(screen, (30, 140, 130), (rect.right - 12 - i * 10, rect.y + 25 + shift, 7, 11))
        if card.gem_cost:
            self.pixels(ICONS["gem_" + card.gem_cost], (rect.right - 13, rect.y + 32 + shift), 2, GEM_COLORS[card.gem_cost])
        if card.grows_into:
            self.pixels(ICONS["grow"], (rect.x + 14, rect.y + 32 + shift), 2, INK)
        px = 7 if rect.width > 100 else 6
        if shift and rect.height < 170:
            px -= 1
        self.pixels(SPRITES[card.key], (rect.centerx, rect.y + 40 + shift + 6 * px), px,
                    GEM_COLORS.get(card.gem, INK))
        y = rect.bottom - 16
        if card.icon == "gemmage":
            self.pixels(ICONS["gem_green"], (rect.x + 16, y), 4, GEM_COLORS["green"])
            if power is not None:
                self.text(str(power), (rect.x + 16, y + 5), 16, PAPER, True)
        else:
            self.text(str(card.dmg if power is None else power), (rect.x + 14, y), 22, INK, True)
        self.text(str(card.hp), (rect.right - 14, y), 22, (170, 40, 40), True)
        if card.icon == "mox":
            self.pixels(ICONS["gem_" + card.gem], (rect.centerx, y), 3, GEM_COLORS[card.gem])
        elif card.icon == "miner":
            side = "right" if card.direction * (-1 if flip else 1) == 1 else "left"
            self.pixels(ICONS[side], (rect.centerx, y), 3, INK)
        elif card.icon and card.icon != "gemmage":
            self.pixels(ICONS[card.icon], (rect.centerx, y), 3, INK)
