import math
import random
import sys

import pygame

W, H = 1200, 720
COLS = 4
LIMIT = 5  # перевес на весах для победы
MAX_ENERGY = 6
MAX_HAND = 10
ZAP_MS = 700  # вспышка значка дрона
ATTACK_MS = 450  # длительность удара
DECK_SIZE = 30
MAX_COPIES = 10  # максимум одинаковых карт
DECK_COPIES = 5  # набор по умолчанию  # 6 видов * 5 = 30 карт

# название, цена, hp, урон, эффект, подсказка
CARDS = {
    "drone": ("Дрон", 1, 1, 0, "drone", "бьёт вошедших"),
    "miner": ("Шахтёр", 2, 1, 1, "miner", "ходит вбок"),
    "auto": ("Автоматон", 3, 1, 1, None, ""),
    "droid": ("Дроидище", 5, 3, 1, None, ""),
    "steam": ("Паробот", 6, 2, 2, None, ""),
    "gunner": ("Пулемётчик", 6, 1, 2, "gunner", "бьёт по бокам"),
}
COLORS = [(90, 215, 200), (230, 120, 90)]


class Card:
    def __init__(self, key):
        self.key = key
        self.name, self.cost, self.hp, self.dmg, self.effect, self.hint = CARDS[key]
        self.direction = 1  # для шахтёра: 1 вправо, -1 влево


class Player:
    def __init__(self, counts=None):
        counts = counts or dict.fromkeys(CARDS, DECK_COPIES)
        self.deck = [Card(k) for k in CARDS for _ in range(counts[k])]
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
    def __init__(self, decks=(None, None)):
        self.players = [Player(d) for d in decks]
        self.board = [[None] * COLS, [None] * COLS]  # board[игрок][столбец]
        self.current = random.randrange(2)
        self.players[self.current].draw(4)
        self.players[1 - self.current].draw(5)
        self.log = [f"Первым ходит игрок {self.current + 1}"]
        self.winner = None
        self.balance = 0  # плюс: ведёт игрок 1, минус: игрок 2
        self.selected = None
        self.hidden = True  # карты скрыты, пока игрок не сел за компьютер
        self.zap = None  # (владелец дрона, столбец, время)
        self.anim = None  # идущая сейчас атака
        self.shown = 0.0  # положение весов на экране
        self.angle = math.pi * self.current  # поворот поля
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
            self.zap = (1 - owner, col, pygame.time.get_ticks())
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
        card.direction = 1 if self.current == 0 else -1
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
        order = row if self.current == 0 else row[::-1]
        for card in [c for c in order if c]:
            col = row.index(card)
            if card.dmg:
                targets = [col - 1, col + 1] if card.effect == "gunner" else [col]
                if self.current == 1:
                    targets = targets[::-1]  # тоже слева направо на экране
                for t in targets:
                    if 0 <= t < COLS:
                        yield col, t  # пауза на анимацию удара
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


def cell_rect(player, col, angle):
    """angle 0: игрок 1 снизу; pi: поле развёрнуто к игроку 2."""
    dx, dy = (col - 1.5) * 160, -95 if player == 1 else 95
    x = 585 + dx * math.cos(angle) - dy * math.sin(angle) * 0.5
    y = 250 + dy * math.cos(angle) + dx * math.sin(angle) * 0.35
    return pygame.Rect(round(x) - 75, round(y) - 85, 150, 170)


def hand_rect(i):
    return pygame.Rect(110 + i * 98, 525, 94, 140)


END_BUTTON = pygame.Rect(40, 440, 180, 50)


def text(screen, fonts, s, pos, size=18, color=(235, 235, 235), center=False):
    img = fonts[size].render(s, True, color)
    rect = img.get_rect(center=pos) if center else img.get_rect(topleft=pos)
    screen.blit(img, rect)


# свои пиксельные роботы: # тёмный пиксель, o светящийся
SPRITES = {
    "drone": """
......##......
......oo......
....######....
..##########..
.###..oo..###.
.###.oooo.###.
.####.oo.####.
..##########..
....#.##.#....
...#..##..#...
..#...##...#..
.###.####.###.""",
    "miner": """
.....oo.......
....####......
...######..##.
...#oo###.##..
...######.#...
....####.##...
..########....
..###oo###....
..########....
##############
#o##o##o##o###
.############.""",
    "auto": """
......##......
....######....
....#oooo#....
....######....
......##......
.############.
##.###oo###.##
##.##oooo##.##
#o.########.o#
....##..##....
....#....#....
..###....###..""",
    "droid": """
....######....
....#o##o#....
.############.
##############
###.#oooo#.###
###.#oooo#.###
###.######.###
###.######.###
oo..######..oo
....###..###..
...####..####.
..#####..#####""",
    "steam": """
..oo..........
...oo.........
...##...##....
...##.######..
.######o##o###
.#############
##.##oooo##.##
##.#o####o#.##
##.##oooo##.##
oo.########.oo
..###....###..
.####....####.""",
    "gunner": """
o............o
#o....##....o#
##...#oo#...##
.##..####..##.
..##..##..##..
...########...
....#oooo#....
....######....
.....####.....
....##..##....
...##....##...
..###....###..""",
}
SPRITES = {key: art.strip().split() for key, art in SPRITES.items()}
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
            if ch != ".":
                shade = color if ch == "#" else (30, 140, 130)
                pygame.draw.rect(screen, shade, (left + x * size, top + y * size, size, size))


INFO = {
    "drone": "Бьёт на 1 вражескую карту, появившуюся напротив.",
    "miner": "После атаки сдвигается вбок и разворачивается у края.",
    "auto": "Без эффектов.",
    "droid": "Без эффектов.",
    "steam": "Без эффектов.",
    "gunner": "Атакует не напротив, а клетки слева и справа от неё.",
}
INK, PAPER = (30, 34, 30), (225, 222, 175)


def draw_card(screen, fonts, card, rect, color, selected=False, flip=False):
    pygame.draw.rect(screen, PAPER, rect, border_radius=4)
    pygame.draw.rect(screen, (255, 140, 40) if selected else color, rect, 5 if selected else 3, border_radius=4)
    text(screen, fonts, card.name, (rect.centerx, rect.y + 13), 14, INK, True)
    for i in range(card.cost):  # цена: ячейки энергии
        pygame.draw.rect(screen, (30, 140, 130), (rect.right - 12 - i * 10, rect.y + 25, 7, 11))
    px = 7 if rect.width > 100 else 6
    pixels(screen, SPRITES[card.key], (rect.centerx, rect.y + 40 + 6 * px), px, INK)
    y = rect.bottom - 16
    text(screen, fonts, str(card.dmg), (rect.x + 14, y), 22, INK, True)
    text(screen, fonts, str(card.hp), (rect.right - 14, y), 22, (170, 40, 40), True)
    icon = card.effect
    if icon == "miner":
        icon = "right" if card.direction * (-1 if flip else 1) == 1 else "left"
    if icon:
        pixels(screen, ICONS[icon], (rect.centerx, y), 3, INK)


def draw_panel(screen, fonts, game):
    mouse = pygame.mouse.get_pos()
    hover = None
    for pl in range(2):
        for col in range(COLS):
            if cell_rect(pl, col, game.angle).collidepoint(mouse):
                hover = game.board[pl][col]
    if not game.hidden:
        for i, c in enumerate(game.players[game.current].hand):
            if hand_rect(i).collidepoint(mouse):
                hover = c

    # справа: описание карты
    pygame.draw.rect(screen, PAPER, (920, 20, 265, 420))
    pygame.draw.line(screen, INK, (920, 70), (1185, 70), 3)
    text(screen, fonts, hover.name if hover else "Описание", (930, 32), 22, INK)
    lines, line = [], ""
    for word in (INFO[hover.key] if hover else "Наведите мышь на карту.").split():
        if fonts[18].size(line + word)[0] > 245:
            lines.append(line)
            line = ""
        line += word + " "
    for i, row in enumerate(lines + [line]):
        text(screen, fonts, row, (930, 85 + i * 26), 18, INK)

    # слева: заряды энергии, весы и события
    p = game.players[game.current]
    for i in range(MAX_ENERGY):
        fill = (110, 240, 210) if i < p.energy else (10, 16, 24)
        pygame.draw.rect(screen, fill, (25 + i * 36, 25, 28, 52), border_radius=3)
    tilt = max(-LIMIT, min(LIMIT, game.shown)) * 9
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
        text(screen, fonts, f"И{pl + 1}: {load}", (x, y + 80), 18, COLORS[pl], True)
    for i, row in enumerate(game.log[-4:]):
        text(screen, fonts, row, (10, 345 + i * 21), 13)


def draw(screen, fonts, game):
    screen.fill((24, 38, 48))
    for box in ((5, 10, 250, 495), (260, 10, 650, 495), (0, 515, W, 205)):
        pygame.draw.rect(screen, (42, 60, 70), box, border_radius=6)
        pygame.draw.rect(screen, (80, 125, 125), box, 3, border_radius=6)
    for pl in range(2):
        for col in range(COLS):
            rect = cell_rect(pl, col, game.angle)
            pygame.draw.rect(screen, (30, 46, 56), rect)
            pygame.draw.rect(screen, (75, 115, 115), rect, 5)
            pygame.draw.rect(screen, (75, 115, 115), rect.inflate(-24, -24), 2)
            pixels(screen, ICONS["wrench"], rect.center, 9, (75, 115, 115))

    attacker, move = None, (0, 0)
    if game.anim:
        _, col, target, start = game.anim
        t = min(1, (pygame.time.get_ticks() - start) / ATTACK_MS)
        swing = math.sin(math.pi * t)  # выпад вперёд и назад
        start_rect = cell_rect(game.current, col, game.angle)
        end_rect = cell_rect(1 - game.current, target, game.angle)
        move = ((end_rect.x - start_rect.x) * 0.65 * swing, (end_rect.y - start_rect.y) * 0.4 * swing)
        attacker = (game.current, col)
    for pl in range(2):
        for col in range(COLS):
            if game.board[pl][col] and (pl, col) != attacker:
                draw_card(screen, fonts, game.board[pl][col], cell_rect(pl, col, game.angle).inflate(-10, -10), COLORS[pl],
                          flip=game.current == 1)
    if attacker:
        card = game.board[attacker[0]][attacker[1]]
        draw_card(screen, fonts, card, cell_rect(*attacker, game.angle).inflate(-10, -10).move(move), COLORS[attacker[0]],
                  flip=game.current == 1)
        if 0.35 < t < 0.75:  # вспышка в месте удара
            hit = cell_rect(1 - game.current, target, game.angle)
            pygame.draw.rect(screen, (255, 80, 60), hit, 7)
            text(screen, fonts, f"-{card.dmg}", hit.center, 30, (255, 80, 60), True)

    if zapping(game):
        owner, col, start = game.zap
        t = (pygame.time.get_ticks() - start) / ZAP_MS
        drone = cell_rect(owner, col, game.angle).center
        victim = cell_rect(1 - owner, col, game.angle).center
        red = (255, 80, 60)
        size = 4 + round(8 * math.sin(math.pi * t))  # значок растёт и сжимается
        pygame.draw.circle(screen, PAPER, drone, size * 5)
        pygame.draw.circle(screen, red, drone, size * 5, 4)
        pixels(screen, ICONS["drone"], drone, size, red)
        if t > 0.4:  # выстрел
            end = [a + (b - a) * min(1, (t - 0.4) * 3) for a, b in zip(drone, victim)]
            pygame.draw.line(screen, red, drone, end, 6)
        if t > 0.7:
            text(screen, fonts, "-1", victim, 30, red, True)

    for pl, y in ((1 - game.current, 30), (game.current, 452)):
        p = game.players[pl]
        info = f"Игрок {pl + 1}   Энергия: {p.energy}/{p.max_energy}   Рука: {len(p.hand)}   Колода: {len(p.deck)}"
        text(screen, fonts, info, (270, y), 22, COLORS[pl])
    draw_panel(screen, fonts, game)

    if game.anim or turning(game):
        return
    if game.winner is not None:
        text(screen, fonts, f"Победил игрок {game.winner + 1}!  R — заново", (W // 2, 610), 30, center=True)
    elif game.hidden:
        text(screen, fonts, f"Ход игрока {game.current + 1}. Щёлкните, чтобы открыть карты",
             (W // 2, 610), 30, COLORS[game.current], True)
    else:
        p = game.players[game.current]
        for i, card in enumerate(p.hand):
            color = COLORS[game.current] if card.cost <= p.energy else (100, 100, 100)
            rect = hand_rect(i)
            if i == game.selected:
                rect = rect.move(0, -8)
            draw_card(screen, fonts, card, rect, color, i == game.selected)
        pygame.draw.rect(screen, PAPER, END_BUTTON, border_radius=6)
        text(screen, fonts, "Конец хода  ->", END_BUTTON.center, 22, INK, True)
        text(screen, fonts, "Выберите карту, затем пустую клетку в своём ряду", (W // 2, 695), 16, center=True)


def zapping(game):
    return game.zap is not None and pygame.time.get_ticks() - game.zap[2] < ZAP_MS


def turning(game):
    return game.angle != math.pi * game.current


def update(game):
    """Каждый кадр: плавно двигает весы и переключает удары."""
    game.shown += (game.balance - game.shown) * 0.08
    goal, step = math.pi * game.current, math.pi / 50  # разворот за 50 кадров
    if not game.anim and not zapping(game):
        game.angle += max(-step, min(step, goal - game.angle))
    if game.anim and pygame.time.get_ticks() - game.anim[3] >= ATTACK_MS:
        next_attack(game, game.anim[0])


def next_attack(game, steps):
    step = next(steps, None)  # здесь применяется урон прошлого удара
    game.anim = (steps, *step, pygame.time.get_ticks()) if step else None


def click(game, pos):
    if game.winner is not None or game.anim or turning(game):
        return
    if game.hidden:
        game.hidden = False
        return
    if END_BUTTON.collidepoint(pos):
        game.selected = None
        next_attack(game, game.end_turn())
        return
    for i in range(len(game.players[game.current].hand)):
        if hand_rect(i).collidepoint(pos):
            game.selected = i
            return
    for col in range(COLS):
        if cell_rect(game.current, col, game.angle).collidepoint(pos):
            game.play(col)


READY_BUTTON = pygame.Rect(480, 600, 240, 55)


def select_buttons(i):
    x = 110 + i * 170
    return pygame.Rect(x, 410, 55, 45), pygame.Rect(x + 75, 410, 55, 45)  # минус, плюс


def draw_select(screen, fonts, player, counts):
    screen.fill((24, 38, 48))
    total = sum(counts.values())
    text(screen, fonts, f"Игрок {player + 1}, соберите колоду: {total}/{DECK_SIZE}",
         (W // 2, 70), 30, COLORS[player], True)
    hover = None
    for i, key in enumerate(CARDS):
        card = Card(key)
        rect = pygame.Rect(105 + i * 170, 140, 140, 180)
        draw_card(screen, fonts, card, rect, COLORS[player])
        if rect.collidepoint(pygame.mouse.get_pos()):
            hover = key
        minus, plus = select_buttons(i)
        for button, sign in ((minus, "-"), (plus, "+")):
            pygame.draw.rect(screen, PAPER, button, border_radius=6)
            text(screen, fonts, sign, button.center, 30, INK, True)
        text(screen, fonts, f"x {counts[key]}", (rect.centerx, 370), 30, center=True)
    text(screen, fonts, INFO[hover] if hover else "Наведите мышь на карту, чтобы узнать эффект.",
         (W // 2, 520), 22, center=True)
    pygame.draw.rect(screen, PAPER if total == DECK_SIZE else (90, 90, 100), READY_BUTTON, border_radius=8)
    text(screen, fonts, "Готово", READY_BUTTON.center, 30, INK, True)


def click_select(counts, pos):
    """Меняет колоду; True, если игрок нажал «Готово» с полной колодой."""
    for i, key in enumerate(CARDS):
        minus, plus = select_buttons(i)
        if minus.collidepoint(pos) and counts[key] > 0:
            counts[key] -= 1
        if plus.collidepoint(pos) and counts[key] < MAX_COPIES and sum(counts.values()) < DECK_SIZE:
            counts[key] += 1
    return READY_BUTTON.collidepoint(pos) and sum(counts.values()) == DECK_SIZE


def choose_decks(screen, fonts, clock, scanlines):
    decks = []
    for player in range(2):
        counts = dict.fromkeys(CARDS, DECK_COPIES)
        ready = False
        while not ready:
            for event in pygame.event.get():
                if event.type == pygame.QUIT:
                    pygame.quit()
                    sys.exit()
                if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
                    ready = click_select(counts, event.pos) or ready
            draw_select(screen, fonts, player, counts)
            screen.blit(scanlines, (0, 0))
            pygame.display.flip()
            clock.tick(60)
        decks.append(counts)
    return decks


def main():
    pygame.init()
    screen = pygame.display.set_mode((W, H))
    pygame.display.set_caption("Роботы: карточная битва")
    fonts = {s: pygame.font.SysFont("arial,dejavusans", s) for s in (13, 14, 16, 18, 22, 30)}
    clock = pygame.time.Clock()
    scanlines = pygame.Surface((W, H), pygame.SRCALPHA)  # эффект старого экрана
    for y in range(0, H, 4):
        pygame.draw.line(scanlines, (0, 0, 0, 55), (0, y), (W, y), 2)
    game = Game(choose_decks(screen, fonts, clock, scanlines))
    while True:
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                pygame.quit()
                sys.exit()
            if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
                click(game, event.pos)
            if event.type == pygame.KEYDOWN and event.key == pygame.K_r:
                game = Game(choose_decks(screen, fonts, clock, scanlines))
        update(game)
        draw(screen, fonts, game)
        screen.blit(scanlines, (0, 0))
        pygame.display.flip()
        clock.tick(60)


if __name__ == "__main__":
    main()