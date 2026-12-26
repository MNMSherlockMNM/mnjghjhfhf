import random
import sys

import pygame

W, H = 1000, 720
COLS = 4
LIMIT = 5  # перевес на весах для победы
MAX_ENERGY = 6
MAX_HAND = 10
DECK_COPIES = 5  # 6 видов * 5 = 30 карт

# название, цена, hp, урон, эффект, подсказка
CARDS = {
    "drone": ("Дрон", 1, 1, 0, "drone", "бьёт вошедших"),
    "miner": ("Шахтёр", 2, 1, 1, "miner", "ходит вбок"),
    "auto": ("Автоматон", 3, 1, 1, None, ""),
    "droid": ("Дроидище", 5, 3, 1, None, ""),
    "steam": ("Паробот", 6, 2, 2, None, ""),
    "gunner": ("Пулемётчик", 6, 1, 2, "gunner", "бьёт по бокам"),
}
COLORS = [(70, 130, 200), (200, 80, 80)]


class Card:
    def __init__(self, key):
        self.key = key
        self.name, self.cost, self.hp, self.dmg, self.effect, self.hint = CARDS[key]
        self.direction = 1  # для шахтёра: 1 вправо, -1 влево


class Player:
    def __init__(self):
        self.deck = [Card(k) for k in CARDS for _ in range(DECK_COPIES)]
        random.shuffle(self.deck)
        self.hand = []
        self.energy = 0
        self.max_energy = 0

    def draw(self, n=1):
        for _ in range(n):
            if self.deck:
                card = self.deck.pop()
                if len(self.hand) < MAX_HAND:  # лишняя карта сгорает
                    self.hand.append(card)


class Game:
    def __init__(self):
        self.players = [Player(), Player()]
        self.board = [[None] * COLS, [None] * COLS]  # board[игрок][столбец]
        self.current = random.randrange(2)
        self.players[self.current].draw(4)
        self.players[1 - self.current].draw(5)
        self.log = [f"Первым ходит игрок {self.current + 1}"]
        self.winner = None
        self.balance = 0  # плюс: ведёт игрок 1, минус: игрок 2
        self.selected = None
        self.hidden = True  # карты скрыты, пока игрок не сел за компьютер
        self.start_turn()

    def start_turn(self):
        p = self.players[self.current]
        p.max_energy = min(MAX_ENERGY, p.max_energy + 1)
        p.energy = p.max_energy
        p.draw()

    def drone_check(self, owner, col):
        """Карта игрока owner появилась в столбце col: вражеский дрон бьёт её."""
        enemy = self.board[1 - owner][col]
        card = self.board[owner][col]
        if card and enemy and enemy.effect == "drone":
            self.log.append(f"Дрон наносит 1 урон: {card.name}")
            self.hurt(owner, col, 1)

    def hurt(self, owner, col, dmg):
        card = self.board[owner][col]
        card.hp -= dmg
        if card.hp <= 0:
            self.board[owner][col] = None
            self.log.append(f"{card.name} (игрок {owner + 1}) уничтожен")

    def play(self, col):
        p = self.players[self.current]
        if self.selected is None or self.board[self.current][col]:
            return
        card = p.hand[self.selected]
        if card.cost > p.energy:
            return
        p.energy -= card.cost
        self.board[self.current][col] = p.hand.pop(self.selected)
        self.selected = None
        self.drone_check(self.current, col)

    def attack(self, col, dmg):
        enemy = 1 - self.current
        if self.board[enemy][col]:
            self.hurt(enemy, col, dmg)
        else:
            self.balance += dmg if self.current == 0 else -dmg
            self.log.append(f"Игрок {self.current + 1} кладёт на весы {dmg}")

    def end_turn(self):
        self.log = []
        row = self.board[self.current]
        # запоминаем карты заранее, чтобы шахтёр не атаковал дважды
        for card in [c for c in row if c]:
            col = row.index(card)
            if card.dmg:
                targets = [col - 1, col + 1] if card.effect == "gunner" else [col]
                for t in targets:
                    if 0 <= t < COLS:
                        self.attack(t, card.dmg)
            if card.effect == "miner":
                self.move_miner(card, col)

        enemy = 1 - self.current
        if abs(self.balance) >= LIMIT:
            self.winner = 0 if self.balance > 0 else 1
            return
        self.current = enemy
        self.selected = None
        self.hidden = True
        self.start_turn()

    def move_miner(self, card, col):
        if not 0 <= col + card.direction < COLS:
            card.direction *= -1
        new = col + card.direction
        row = self.board[self.current]
        if row[new] is None:  # занятая клетка: шахтёр ждёт
            row[col], row[new] = None, card
            self.drone_check(self.current, new)


def cell_rect(player, col):
    # игрок 1 снизу, игрок 2 сверху
    return pygame.Rect(40 + col * 165, 70 if player == 1 else 260, 150, 170)


def hand_rect(i):
    return pygame.Rect(10 + i * 98, 525, 94, 140)


END_BUTTON = pygame.Rect(730, 455, 230, 50)


def text(screen, fonts, s, pos, size=18, color=(235, 235, 235), center=False):
    img = fonts[size].render(s, True, color)
    rect = img.get_rect(center=pos) if center else img.get_rect(topleft=pos)
    screen.blit(img, rect)


# свои пиксельные роботы 8x8
SPRITES = {
    "drone": ["...##...", ".######.", "##.##.##", "########", ".######.", "..#..#..", ".#....#.", "........"],
    "miner": ["..###...", ".#####.#", "..#.#.#.", "..###.#.", ".#####..", "########", "#.#..#.#", ".#....#."],
    "auto": ["...#....", "..####..", "..#..#..", "..####..", ".######.", "#.####.#", "..#..#..", ".##..##."],
    "droid": [".######.", ".#.##.#.", ".######.", "########", "########", "##.##.##", ".##..##.", "###..###"],
    "steam": [".#..#...", "..##.#..", ".#####..", ".#.#.#..", "########", "########", "##....##", "##....##"],
    "gunner": ["...##...", "..#..#..", "#.####.#", "########", "#.####.#", "..####..", "..#..#..", ".##..##."],
}
ICONS = {
    "drone": ["..###..", ".#...#.", "#..#..#", "#.###.#", "#..#..#", ".#...#.", "..###.."],
    "right": [".......", "....#..", "....##.", "#######", "....##.", "....#..", "......."],
    "left": [".......", "..#....", ".##....", "#######", ".##....", "..#....", "......."],
    "gunner": ["##...##", "###.###", "#.#.#.#", "...#...", "...#...", "...#...", "..###.."],
    "bolt": ["...##..", "..##...", ".##....", ".#####.", "...##..", "..##...", ".##...."],
    "wrench": [".#...#.", "##...##", "###.###", ".#####.", "..###..", "..###..", "..###.."],
}


def pixels(screen, art, center, size, color):
    left = center[0] - len(art[0]) * size // 2
    top = center[1] - len(art) * size // 2
    for y, line in enumerate(art):
        for x, ch in enumerate(line):
            if ch == "#":
                pygame.draw.rect(screen, color, (left + x * size, top + y * size, size, size))


INFO = {
    "drone": "Бьёт на 1 вражескую карту, появившуюся напротив.",
    "miner": "После атаки сдвигается вбок и разворачивается у края.",
    "auto": "Без эффектов.",
    "droid": "Без эффектов.",
    "steam": "Без эффектов.",
    "gunner": "Атакует не напротив, а клетки слева и справа от неё.",
}
INK, PAPER = (30, 34, 30), (225, 222, 175)


def draw_card(screen, fonts, card, rect, color, selected=False):
    pygame.draw.rect(screen, PAPER, rect, border_radius=4)
    pygame.draw.rect(screen, (255, 140, 40) if selected else color, rect, 5 if selected else 3, border_radius=4)
    text(screen, fonts, card.name, (rect.centerx, rect.y + 13), 14, INK, True)
    for i in range(card.cost):  # цена: ячейки энергии
        pygame.draw.rect(screen, (30, 140, 130), (rect.right - 12 - i * 10, rect.y + 25, 7, 11))
    px = 7 if rect.width > 100 else 6
    for y, line in enumerate(SPRITES[card.key]):
        for x, ch in enumerate(line):
            if ch == "#":
                pygame.draw.rect(screen, INK, (rect.centerx - 4 * px + x * px, rect.y + 40 + y * px, px, px))
    y = rect.bottom - 16
    text(screen, fonts, str(card.dmg), (rect.x + 14, y), 22, INK, True)
    text(screen, fonts, str(card.hp), (rect.right - 14, y), 22, (170, 40, 40), True)
    icon = card.effect
    if icon == "miner":
        icon = "right" if card.direction == 1 else "left"
    if icon:
        pixels(screen, ICONS[icon], (rect.centerx, y), 3, INK)


def draw_panel(screen, fonts, game):
    mouse = pygame.mouse.get_pos()
    hover = None
    for pl in range(2):
        for col in range(COLS):
            if cell_rect(pl, col).collidepoint(mouse):
                hover = game.board[pl][col]
    if not game.hidden:
        for i, c in enumerate(game.players[game.current].hand):
            if hand_rect(i).collidepoint(mouse):
                hover = c
    box = pygame.Rect(710, 20, 280, 170)
    pygame.draw.rect(screen, PAPER, box)
    lines, line = [], ""
    for word in (INFO[hover.key] if hover else "Наведите мышь на карту.").split():
        if fonts[18].size(line + word)[0] > 260:
            lines.append(line)
            line = ""
        line += word + " "
    lines.append(line)
    if hover:
        text(screen, fonts, hover.name, (720, 28), 22, INK)
    for i, line in enumerate(lines):
        text(screen, fonts, line, (720, 62 + i * 23), 18, INK)

    # весы: тяжёлая чаша опускается к тому, кому наносят урон
    tilt = max(-LIMIT, min(LIMIT, game.balance)) * 6
    left, right = (750, 240 - tilt), (950, 240 + tilt)  # слева игрок 1, справа игрок 2
    pygame.draw.line(screen, PAPER, (850, 240), (850, 315), 6)
    pygame.draw.line(screen, PAPER, left, right, 6)
    for pl, (x, y) in enumerate((left, right)):
        pygame.draw.lines(screen, PAPER, False, [(x - 30, y + 40), (x, y), (x + 30, y + 40)], 2)
        pygame.draw.rect(screen, COLORS[pl], (x - 35, y + 40, 70, 8))
        load = max(0, -game.balance if pl == 0 else game.balance)
        text(screen, fonts, f"И{pl + 1}: {load}", (x, y + 62), 18, COLORS[pl], True)

    for i, line in enumerate(game.log[-5:]):
        text(screen, fonts, line, (710, 340 + i * 21), 14)


def draw(screen, fonts, game):
    screen.fill((28, 30, 38))
    for x in range(20, W, 80):  # заклёпки на фоне
        for y in range(20, H, 80):
            pygame.draw.circle(screen, (45, 48, 60), (x, y), 4)
    for pl in range(2):
        for col in range(COLS):
            rect = cell_rect(pl, col)
            pygame.draw.rect(screen, (55, 58, 70), rect, border_radius=8)
            pixels(screen, ICONS["wrench"], rect.center, 9, (70, 74, 90))
            if game.board[pl][col]:
                draw_card(screen, fonts, game.board[pl][col], rect.inflate(-10, -10), COLORS[pl])

    for pl, y in ((1, 30), (0, 455)):
        p = game.players[pl]
        info = (f"Игрок {pl + 1}   Энергия: {p.energy}/{p.max_energy}"
                f"   Рука: {len(p.hand)}   Колода: {len(p.deck)}")
        text(screen, fonts, info, (40, y), 22, COLORS[pl])

    draw_panel(screen, fonts, game)
    for pl, y in ((1, 42), (0, 467)):  # заряды энергии
        for i in range(game.players[pl].energy):
            pixels(screen, ICONS["bolt"], (600 + i * 20, y), 3, (255, 210, 60))

    if game.winner is not None:
        text(screen, fonts, f"Победил игрок {game.winner + 1}!  R — заново",
             (W // 2, 600), 30, center=True)
    elif game.hidden:
        text(screen, fonts, f"Ход игрока {game.current + 1}. Щёлкните, чтобы открыть карты",
             (W // 2, 600), 30, COLORS[game.current], center=True)
    else:
        p = game.players[game.current]
        for i, card in enumerate(p.hand):
            color = COLORS[game.current] if card.cost <= p.energy else (90, 90, 100)
            draw_card(screen, fonts, card, hand_rect(i), color, i == game.selected)
        pygame.draw.rect(screen, (60, 150, 90), END_BUTTON, border_radius=10)
        text(screen, fonts, "Завершить ход", END_BUTTON.center, 22, center=True)
        text(screen, fonts, "Выберите карту, затем пустую клетку в своём ряду",
             (W // 2, 695), 16, center=True)


def click(game, pos):
    if game.winner is not None:
        return
    if game.hidden:
        game.hidden = False
        return
    if END_BUTTON.collidepoint(pos):
        game.end_turn()
        return
    for i in range(len(game.players[game.current].hand)):
        if hand_rect(i).collidepoint(pos):
            game.selected = i
            return
    for col in range(COLS):
        if cell_rect(game.current, col).collidepoint(pos):
            game.play(col)


def main():
    pygame.init()
    screen = pygame.display.set_mode((W, H))
    pygame.display.set_caption("Роботы: карточная битва")
    fonts = {s: pygame.font.SysFont("arial,dejavusans", s) for s in (13, 14, 16, 18, 22, 30)}
    clock = pygame.time.Clock()
    game = Game()
    while True:
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                pygame.quit()
                sys.exit()
            if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
                click(game, event.pos)
            if event.type == pygame.KEYDOWN and event.key == pygame.K_r:
                game = Game()
        draw(screen, fonts, game)
        pygame.display.flip()
        clock.tick(30)


if __name__ == "__main__":
    main()