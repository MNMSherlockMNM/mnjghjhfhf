import math
import random
import sys

import pygame

W, H = 1200, 720
COLS = 4
LIMIT = 5  # перевес на весах для победы
MAX_ENERGY = 6
ZAP_MS = 700  # вспышка значка дрона
ATTACK_MS = 450  # длительность удара
DECK_SIZE = 30

# название, цена, hp, урон, эффект, подсказка
CARDS = {
    "drone": ("Дрон", 1, 1, 0, "drone", "бьёт вошедших"),
    "miner": ("Шахтёр", 2, 1, 1, "miner", "ходит вбок"),
    "auto": ("Автоматон", 3, 1, 1, None, ""),
    "droid": ("Дроидище", 5, 3, 1, None, ""),
    "steam": ("Паробот", 6, 2, 2, None, ""),
    "gunner": ("Пулемётчик", 6, 1, 2, "gunner", "бьёт по бокам"),
    "jumper": ("Попрыгунчик", 1, 2, 0, "jumper", ""),
    "energy": ("Энергобот", 2, 1, 0, "energy", ""),
    "bomb": ("Бомбобот", 2, 1, 1, "bomb", ""),
    "gamble": ("Азарт-бот", 3, 1, 0, "gamble", ""),
    "fly": ("Мошкадрон", 3, 1, 1, "fly", ""),
    "hound": ("Гончая", 6, 2, 2, "hound", ""),
    # звери: цена в каплях крови
    "squirrel": ("Белка", 0, 1, 0, None, ""),
    "frog": ("Лягушка", 1, 2, 1, "jumper", ""),
    "fawn": ("Оленёнок", 1, 1, 1, "miner", ""),
    "deer": ("Олень", 2, 4, 2, "miner", ""),
    "cub": ("Волчонок", 1, 1, 1, None, ""),
    "wolf": ("Волк", 2, 2, 3, None, ""),
    "stoat": ("Горностай", 1, 2, 1, None, ""),
    "cat": ("Кошка", 1, 1, 0, "cat", ""),
    "mole": ("Крот", 1, 4, 0, "mole", ""),
    "raven": ("Ворон", 2, 3, 2, "fly", ""),
    "hawk": ("Ястреб", 2, 1, 3, "fly", ""),
    "dog": ("Пёс-гончая", 2, 3, 2, "hound", ""),
    "viper": ("Гадюка", 2, 1, 1, "viper", ""),
    # маги: бесплатно или за самоцвет (см. GEM_COST)
    "mox_green": ("Зелёный мокс", 0, 1, 0, "mox", ""),
    "mox_orange": ("Оранж. мокс", 0, 1, 0, "mox", ""),
    "mox_blue": ("Синий мокс", 0, 1, 0, "mox", ""),
    "apprentice": ("Ученик мага", 0, 1, 1, "needgem", ""),
    "green_mage": ("Зелёный маг", 0, 2, 0, "gemmage", ""),
    "sage": ("Мл. мудрец", 0, 2, 1, None, ""),
    "witch": ("Оранж. ведьма", 0, 1, 0, "witch", ""),
    "golem": ("Голем", 0, 1, 1, "golem", ""),
    "dummy": ("Манекен", 0, 3, 0, None, ""),
    "blue_mage": ("Синий маг", 0, 1, 0, "scholar", ""),
    "fanatic": ("Фанат камней", 0, 1, 2, "needgem", ""),
    "soarer": ("Парящий маг", 0, 1, 1, "fly", ""),
}
MOX = {"mox_green": "green", "mox_orange": "orange", "mox_blue": "blue"}  # какой самоцвет даёт
GEM_COST = {"green_mage": "green", "sage": "green", "witch": "orange", "golem": "orange",
            "dummy": "orange", "blue_mage": "blue", "fanatic": "blue", "soarer": "blue"}
GEM_COLORS = {"green": (40, 160, 70), "orange": (230, 130, 20), "blue": (40, 100, 220)}
BEASTS = list(CARDS)[list(CARDS).index("squirrel"):list(CARDS).index("mox_green")]
MAGE_DECK = list(CARDS)[list(CARDS).index("mox_green"):]
GROWS = {"fawn": "deer", "cub": "wolf"}
ROBOT_DECK = [k for k in CARDS if k not in BEASTS and k not in MAGE_DECK]
BEAST_DECK = BEASTS[1:]  # белки выдаются отдельно
COLORS = [(90, 215, 200), (230, 120, 90)]


class Card:
    def __init__(self, key):
        self.key = key
        self.name, self.cost, self.hp, self.dmg, self.effect, self.hint = CARDS[key]
        self.direction = 1  # для шахтёра: 1 вправо, -1 влево


def default_deck(keys=ROBOT_DECK):
    base, extra = divmod(DECK_SIZE, len(keys))
    return {k: base + (i < extra) for i, k in enumerate(keys)}


class Player:
    def __init__(self, counts=None):
        counts = counts or default_deck()
        self.deck = [Card(k) for k in counts for _ in range(counts[k])]
        random.shuffle(self.deck)
        self.hand = []
        self.energy = 0
        self.max_energy = 0
        self.limit = 0  # максимум с учётом энергоботов

    def draw(self, n=1):
        for _ in range(n):
            if self.deck:
                card = self.deck.pop()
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
        self.hammer = False  # выбран молоток
        self.zap = None  # (владелец дрона, столбец, время)
        self.anim = None  # идущая сейчас атака
        self.shown = 0.0  # положение весов на экране
        self.angle = math.pi * self.current  # поворот поля
        self.start_turn()

    def start_turn(self):
        p = self.players[self.current]
        p.max_energy = min(MAX_ENERGY, p.max_energy + 1)
        bots = sum(1 for c in self.board[self.current] if c and c.effect == "energy")
        p.limit = min(MAX_ENERGY, p.max_energy + bots)
        p.energy = p.limit
        self.need_draw = True  # игрок выбирает, откуда взять карту
        self.marked = set()  # клетки, выбранные в жертву
        for col, card in enumerate(self.board[self.current]):
            if card and card.key in GROWS:  # вырастает через ход
                adult = Card(GROWS[card.key])
                adult.hp -= CARDS[card.key][2] - card.hp
                adult.direction = card.direction
                self.board[self.current][col] = adult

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
            self.destroy(owner, col)

    def gems(self, owner):
        """Цвета самоцветов на стороне игрока."""
        return [MOX[c.key] for c in self.board[owner] if c and c.key in MOX]

    def power(self, owner, card):
        """Сила атаки с учётом самоцветов и ведьм."""
        if card.effect == "gemmage":
            return self.gems(owner).count("green")
        if card.key in MOX:
            return card.dmg + sum(1 for c in self.board[owner] if c and c.effect == "witch")
        return card.dmg

    def check_gems(self):
        """Ученик и фанат умирают, если на их стороне нет самоцветов."""
        for owner in (0, 1):
            for col, card in enumerate(self.board[owner]):
                if card and card.effect == "needgem" and not self.gems(owner):
                    self.remove(owner, col)

    def destroy(self, owner, col):
        self.remove(owner, col)
        self.check_gems()  # после всего взрыва и появления самоцветов

    def remove(self, owner, col):
        card = self.board[owner][col]
        if not card:
            return
        self.board[owner][col] = None
        self.log.append(f"{card.name} (игрок {owner + 1}) уничтожен")
        if card.effect == "bomb":  # взрыв: слева, справа и напротив
            for o, c in ((owner, col - 1), (owner, col + 1), (1 - owner, col)):
                if 0 <= c < COLS:
                    self.remove(o, c)
        if card.effect == "golem":
            self.board[owner][col] = Card("mox_orange")
            self.log.append("Голем оставляет оранжевый самоцвет")

    def arrived(self, owner, col):
        """Карта заняла клетку: реагируют вражеские дроны и гончие."""
        self.drone_check(owner, col)
        enemy = 1 - owner
        row = self.board[enemy]
        if not self.board[owner][col] or row[col]:
            return
        hounds = [i for i, c in enumerate(row) if c and c.effect == "hound"]
        if hounds:
            i = min(hounds, key=lambda h: abs(h - col))
            row[col], row[i] = row[i], None
            self.log.append("Гончая прыгает напротив")
            self.drone_check(enemy, col)

    def gamble(self, col):
        p = self.players[self.current]
        card = self.board[self.current][col]
        if card and card.effect == "gamble" and p.energy >= 1:
            p.energy -= 1
            card.dmg = random.randint(1, 6)
            self.log.append(f"Азарт-бот: сила {card.dmg}")

    def take(self, squirrel):
        p = self.players[self.current]
        if squirrel:
            p.hand.append(Card("squirrel"))  # белки не кончаются
        elif p.deck:
            p.draw()
        else:
            return
        self.need_draw = False

    def affordable(self, card):
        p = self.players[self.current]
        if card.key in GEM_COST:
            return GEM_COST[card.key] in self.gems(self.current)
        if card.key in BEASTS:
            return card.cost <= sum(1 for c in self.board[self.current] if c)
        return card.cost <= p.energy

    def mark(self, col):
        card = self.players[self.current].hand[self.selected]
        if col in self.marked:
            self.marked.remove(col)
        elif len(self.marked) < card.cost:
            self.marked.add(col)

    def play(self, col):
        p = self.players[self.current]
        row = self.board[self.current]
        if self.selected is None:
            return
        card = p.hand[self.selected]
        self.marked = {c for c in self.marked if row[c]}  # жертва могла уже погибнуть
        # клетка должна быть пустой или освободиться после жертвы
        if row[col] and (col not in self.marked or row[col].effect in ("cat", "golem")):
            return
        if card.key in BEASTS:
            if len(self.marked) < card.cost:
                return
            for c in self.marked:
                if row[c] and row[c].effect != "cat":  # бомба могла взорвать соседнюю жертву
                    self.destroy(self.current, c)
            self.marked = set()
        elif not self.affordable(card):
            return
        else:
            p.energy -= card.cost
        card.direction = 1 if self.current == 0 else -1
        self.board[self.current][col] = p.hand.pop(self.selected)
        self.selected = None
        if card.effect == "scholar":
            p.draw(len(self.gems(self.current)))
        self.arrived(self.current, col)
        self.check_gems()

    def attack(self, col, dmg, flying=False, deadly=False):
        enemy = 1 - self.current
        row = self.board[enemy]
        moles = [i for i, c in enumerate(row) if c and c.effect == "mole"]
        if moles and not row[col] and not flying:
            i = min(moles, key=lambda m: abs(m - col))
            row[col], row[i] = row[i], None
            self.arrived(enemy, col)
        target = self.board[enemy][col]
        if target and (not flying or target.effect == "jumper"):
            self.hurt(enemy, col, target.hp if deadly else dmg)
        else:
            self.balance += dmg if self.current == 0 else -dmg
            self.log.append(f"Игрок {self.current + 1} кладёт на весы {dmg}")

    def end_turn(self):
        self.log = []
        row = self.board[self.current]
        # запоминаем карты заранее, чтобы шахтёр не атаковал дважды
        order = row if self.current == 0 else row[::-1]
        for card in [c for c in order if c]:
            if card not in row:
                continue
            col = row.index(card)
            if self.power(self.current, card):
                targets = [col - 1, col + 1] if card.effect == "gunner" else [col]
                if self.current == 1:
                    targets = targets[::-1]  # тоже слева направо на экране
                for t in targets:
                    if 0 <= t < COLS:
                        if card not in row:
                            break
                        yield col, t  # пауза на анимацию удара
                        self.attack(t, self.power(self.current, card), card.effect == "fly", card.effect == "viper")
            if card.effect == "miner" and card in row:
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
            self.arrived(self.current, new)


def cell_rect(player, col, angle):
    """angle 0: игрок 1 снизу; pi: поле развёрнуто к игроку 2."""
    dx, dy = (col - 1.5) * 160, -95 if player == 1 else 95
    x = 585 + dx * math.cos(angle) - dy * math.sin(angle) * 0.5
    y = 250 + dy * math.cos(angle) + dx * math.sin(angle) * 0.35
    return pygame.Rect(round(x) - 75, round(y) - 85, 150, 170)


def hand_rect(i, n):
    step = min(98, 1080 // max(1, n - 1))
    return pygame.Rect(20 + i * step, 525, 94, 140)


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
    "jumper": """
....######....
...#o####o#...
...########...
....######....
.....####.....
...########...
.....####.....
...########...
.....####.....
...########...
..##########..
.############.""",
    "energy": """
.....oooo.....
...########...
...#..oo..#...
...#.oo...#...
...#.oooo.#...
...#...oo.#...
...#..oo..#...
...########...
....##..##....
...###..###...
..............
..............""",
    "bomb": """
.........oo...
........#.....
.......#......
....######....
..##########..
..##o####o##..
.############.
.#####oo#####.
..##########..
....######....
...##....##...
..###....###..""",
    "gamble": """
..........oo..
.########..#..
.#o####o#..#..
.########..#..
.###oo###.##..
.#########....
.#o####o#.....
.########.....
..#....#......
..#....#......
.##....##.....
..............""",
    "fly": """
oo..........oo
oooo......oooo
.oooo....oooo.
..ooo####ooo..
....#o##o#....
....######....
.....####.....
....######....
.....####.....
....#.##.#....
...#..##..#...
..............""",
    "hound": """
..........#.#.
..........###.
.........##o##
#........#####
.#......###...
..#########...
.##########...
.###oo####....
.#########....
.##.....##....
.#.#....#.#...
##.##..##.##..""",
}
SPRITES.update({'squirrel': '..........###. .#.#.....##### .###.....##... .#o##....##... .#####...##... ...######.##.. ...#########.. ...##...###...', 'frog': '..###....###.. .##o##..##o##. .############. ##############  .##oooooooo##. ##.########.## #...##..##...# ###.##..##.###', 'fawn': '..#.#......... ..###......... .#o##......... ######........ ...###o##o##.. ...#########.. ...#.#...#.#.. ...#.#...#.#..', 'deer': '#.#.#..#.#.#.. .###....###... ...#....#..... ...######..... ..##o##o###### ....########## ....##....##.. ....#......#..', 'cub': '.............. .#..#......... .####......... #o###.......## ###########.## ..##########.. ..##......##.. ..##......##..', 'wolf': '.#..#......... .####......... ##o##...##.... #########.###. ..##########.# ..#########..# ..##.#...##.#. ..#..#...#..#.', 'stoat': '.##........... #o##.......... #####......... ..###......### ..##########oo .....########. .....#.....#.. ....##....##..', 'cat': '.#...#........ .##.##......## .#####.......# .#o#o#.......# ..###........# ..##########.# ..##########.. ..#.#....#.#..', 'mole': '.............. .....####..... ...########... ..##########.. .#o###########  oo########### ##############  ##.##....##.##', 'raven': '.......##..... ..####.###.... .##o#####..... oo#########... ..##########.. ....########## ......#..#.... .....##.##....', 'hawk': '#............# ###........### ####..##..#### .#####o#####.. ...########... .....####..... ......##...... .....#..#.....', 'viper': '....####...... ...##o###..... ...######oo... ......###..... ....###....... ..###......... ..##########.. ....########..'})
_gem = ".....####..... ...########... ..##########.. .############. ..##########.. ...########... .....####..... ......##......"
SPRITES.update({k: _gem for k in MOX})
SPRITES.update({
    "apprentice": "......##...... .....####..... ....######.... ..##########.. ....#.##.#.... ....######.... ...########... ...##....##...",
    "green_mage": "......##....#. .....####..### ...########.#. ....#.##.#..#. ....######..#. ...########### ..########..#. ..########..#.",
    "sage": "....######.... ...########... ...#.####.#... ...########... ...#......#... ....#....#.... .....#..#..... ......##......",
    "witch": "......##...... .....###...... .....####..... ....######.... .############. ....#.##.#.... ....######.... ...########...",
    "golem": "....######.... ....#.##.#.... .############. ###.######.### ###.##..##.### ##..######..## ....##..##.... ...###..###...",
    "dummy": "......##...... .....####..... ......##...... .############. .....####..... .....####..... ......##...... ....######....",
    "blue_mage": "......##...... ....######.... ....#.##.#.... ....######.... ..##########.. .###......###. .####....####. ..##########..",
    "fanatic": "#...######...# .#..#.##.#..#. ..#.######.#.. ...########... ....######.... ....######.... ....##..##.... ...##....##...",
    "soarer": "......##...... .....####..... ##..#.##.#..## ###.######.### .############. ....######.... .....####..... ......##......",
})
SPRITES["dog"] = SPRITES["hound"]
SPRITES = {key: art.strip().split() for key, art in SPRITES.items()}
ICONS = {
    "gem": ["..###..", ".#####.", "#######", "#######", ".#####.", "..###..", "...#..."],
    "needgem": [".#####.", "#######", "#..#..#", "#######", ".##.##.", ".#####.", ".#.#.#."],
    "witch": [".......", ".#...#.", "###.##.", ".#...#.", ".....#.", "....###", "......."],
    "golem": ["..###..", ".#####.", "..###..", "...#...", ".......", "#.#.#.#", "#######"],
    "scholar": ["####...", "#..#...", "#.####.", "#.#..#.", "###..#.", "..#..#.", "..####."],
    "drone": ["..###..", ".#...#.", "#..#..#", "#.###.#", "#..#..#", ".#...#.", "..###.."],
    "right": [".......", "....#..", "....##.", "#######", "....##.", "....#..", "......."],
    "left": [".......", "..#....", ".##....", "#######", ".##....", "..#....", "......."],
    "gunner": ["##...##", "###.###", "#.#.#.#", "...#...", "...#...", "...#...", "..###.."],
    "bolt": ["...##..", "..##...", ".##....", ".#####.", "...##..", "..##...", ".##...."],
    "jumper": ["#######", "#.....#", "#..#..#", "#.###.#", ".#.#.#.", "..#.#..", "...#..."],
    "energy": ["...##..", "..##...", ".##....", ".#####.", "...##..", "..##...", ".##...."],
    "bomb": [".....#.", "....#..", "..###..", ".#####.", ".#####.", ".#####.", "..###.."],
    "gamble": ["#######", "#.....#", "#.#.#.#", "#..#..#", "#.#.#.#", "#.....#", "#######"],
    "fly": ["#.....#", "##...##", "###.###", "#######", "..###..", "...#...", "......."],
    "hound": [".#...#.", ".#.#.#.", "...#...", "..###..", ".#####.", ".#####.", "..#.#.."],
    "hammer": [".#####.", "#######", ".#####.", "...#...", "...#...", "...#...", "...#..."],
    "cat": [".##.##.", "#######", "#######", "#######", ".#####.", "..###..", "...#..."],
    "mole": ["...#...", "...#...", "...#...", "#.###.#", ".#####.", "..###..", "...#..."],
    "viper": [".#####.", "#######", "#..#..#", "#..#..#", "#######", ".#.#.#.", ".#.#.#."],
    "grow": ["...#...", "..###..", ".#####.", "#######", "..###..", "..###..", "..###.."],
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
    "jumper": "Принимает на себя удар летуна, стоящего напротив.",
    "energy": "Пока на поле, даёт +1 энергию в начале хода (не больше 6).",
    "bomb": "Погибая, уничтожает карты слева, справа и напротив.",
    "gamble": "Щёлкните по нему на поле: за 1 энергию получит силу от 1 до 6.",
    "fly": "Летун: бьёт мимо карт прямо на весы. Останавливает только Попрыгунчик.",
    "hound": "Гаечная гончая: прыгает напротив вражеской карты, занявшей пустую клетку.",
    "drone": "Бьёт на 1 вражескую карту, появившуюся напротив.",
    "miner": "После атаки сдвигается вбок и разворачивается у края.",
    "auto": "Без эффектов.",
    "droid": "Без эффектов.",
    "steam": "Без эффектов.",
    "gunner": "Атакует не напротив, а клетки слева и справа от неё.",
}
INFO.update({'squirrel': 'Ничего не умеет, зато годится в жертву.', 'frog': 'Принимает на себя удар летуна напротив.', 'fawn': 'Ходит вбок. На следующем вашем ходу станет Оленем.', 'deer': 'После атаки сдвигается вбок.', 'cub': 'На следующем вашем ходу станет Волком.', 'wolf': 'Без эффектов.', 'stoat': 'Без эффектов.', 'cat': 'Даёт кровь, но не умирает при жертве.', 'mole': 'Перебегает под удар в пустую клетку своего ряда.', 'raven': 'Летун: бьёт мимо карт на весы.', 'hawk': 'Летун: бьёт мимо карт на весы.', 'dog': 'Прыгает напротив вражеской карты, занявшей пустую клетку.', 'viper': 'Убивает карту одним ударом.'})
INFO.update({
    "mox_green": "Даёт зелёный самоцвет.",
    "mox_orange": "Даёт оранжевый самоцвет.",
    "mox_blue": "Даёт синий самоцвет.",
    "apprentice": "Умирает, если на вашей стороне нет самоцветов.",
    "green_mage": "Нужен зелёный самоцвет. Сила равна числу зелёных самоцветов на вашей стороне.",
    "sage": "Нужен зелёный самоцвет. Без эффектов.",
    "witch": "Нужен оранжевый самоцвет. Пока на поле, ваши моксы получают +1 к атаке.",
    "golem": "Нужен оранжевый самоцвет. Погибая, оставляет на своей клетке оранжевый мокс.",
    "dummy": "Нужен оранжевый самоцвет. Без эффектов.",
    "blue_mage": "Нужен синий самоцвет. При выходе: возьмите по карте за каждый ваш мокс на поле.",
    "fanatic": "Нужен синий самоцвет. Умирает, если на вашей стороне нет самоцветов.",
    "soarer": "Нужен синий самоцвет. Летун: бьёт мимо карт на весы.",
})
INK, PAPER = (30, 34, 30), (225, 222, 175)


def draw_card(screen, fonts, card, rect, color, selected=False, flip=False, power=None):
    pygame.draw.rect(screen, PAPER, rect, border_radius=4)
    pygame.draw.rect(screen, (255, 140, 40) if selected else color, rect, 5 if selected else 3, border_radius=4)
    text(screen, fonts, card.name, (rect.centerx, rect.y + 13), 14, INK, True)
    for i in range(card.cost):
        if card.key in BEASTS:  # капли крови
            x = rect.right - 10 - i * 12
            pygame.draw.circle(screen, (180, 40, 40), (x, rect.y + 33), 5)
            pygame.draw.polygon(screen, (180, 40, 40), [(x - 4, rect.y + 31), (x, rect.y + 23), (x + 4, rect.y + 31)])
        else:  # ячейки энергии
            pygame.draw.rect(screen, (30, 140, 130), (rect.right - 12 - i * 10, rect.y + 25, 7, 11))
    if card.key in GEM_COST:  # нужен самоцвет
        pixels(screen, ICONS["gem"], (rect.right - 13, rect.y + 32), 2, GEM_COLORS[GEM_COST[card.key]])
    if card.key in GROWS:
        pixels(screen, ICONS["grow"], (rect.x + 14, rect.y + 32), 2, INK)
    px = 7 if rect.width > 100 else 6
    tint = GEM_COLORS[MOX[card.key]] if card.key in MOX else INK
    pixels(screen, SPRITES[card.key], (rect.centerx, rect.y + 40 + 6 * px), px, tint)
    y = rect.bottom - 16
    dmg = card.dmg if power is None else power
    if card.effect != "gemmage":
        text(screen, fonts, str(dmg), (rect.x + 14, y), 22, INK, True)
    else:  # вместо силы значок, на поле внутри него видна и цифра
        pixels(screen, ICONS["gem"], (rect.x + 14, y), 3, GEM_COLORS["green"])
        if power is not None:
            text(screen, fonts, str(power), (rect.x + 14, y), 18, PAPER, True)
    text(screen, fonts, str(card.hp), (rect.right - 14, y), 22, (170, 40, 40), True)
    icon = card.effect
    if icon == "miner":
        icon = "right" if card.direction * (-1 if flip else 1) == 1 else "left"
    if icon == "mox":
        pixels(screen, ICONS["gem"], (rect.centerx, y), 3, GEM_COLORS[MOX[card.key]])
    elif icon and icon != "gemmage":
        pixels(screen, ICONS[icon], (rect.centerx, y), 3, INK)


HAMMER_BUTTON = pygame.Rect(40, 385, 180, 45)


def draw_panel(screen, fonts, game):
    mouse = pygame.mouse.get_pos()
    hover = None
    for pl in range(2):
        for col in range(COLS):
            if cell_rect(pl, col, game.angle).collidepoint(mouse):
                hover = game.board[pl][col]
    if not game.hidden:
        for i, c in enumerate(game.players[game.current].hand):
            if hand_rect(i, len(game.players[game.current].hand)).collidepoint(mouse):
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
    for i, row in enumerate(game.log[-3:]):
        text(screen, fonts, row, (10, 315 + i * 21), 13)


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
                          flip=game.current == 1, power=game.power(pl, game.board[pl][col]))
    if attacker:
        card = game.board[attacker[0]][attacker[1]]
        draw_card(screen, fonts, card, cell_rect(*attacker, game.angle).inflate(-10, -10).move(move), COLORS[attacker[0]],
                  flip=game.current == 1, power=game.power(attacker[0], card))
        if 0.35 < t < 0.75:  # вспышка в месте удара
            hit = cell_rect(1 - game.current, target, game.angle)
            pygame.draw.rect(screen, (255, 80, 60), hit, 7)
            text(screen, fonts, f"-{game.power(attacker[0], card)}", hit.center, 30, (255, 80, 60), True)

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
        info = f"Игрок {pl + 1}   " + f"Энергия: {p.energy}/{p.limit}" + f"   Рука: {len(p.hand)}   Колода: {len(p.deck)}"
        text(screen, fonts, info, (270, y), 22, COLORS[pl])
    draw_panel(screen, fonts, game)

    for col in game.marked:  # жертвы
        pygame.draw.rect(screen, (255, 60, 60), cell_rect(game.current, col, game.angle), 6)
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
            color = COLORS[game.current] if game.affordable(card) else (100, 100, 100)
            rect = hand_rect(i, len(p.hand))
            if i == game.selected:
                rect = rect.move(0, -8)
            draw_card(screen, fonts, card, rect, color, i == game.selected)
        if game.need_draw:
            for button, label in ((HAMMER_BUTTON, f"Колода ({len(p.deck)})"), (END_BUTTON, "Белка")):
                pygame.draw.rect(screen, PAPER, button, border_radius=6)
                text(screen, fonts, label, button.center, 22, INK, True)
        else:
            pygame.draw.rect(screen, (230, 90, 70) if game.hammer else PAPER, HAMMER_BUTTON, border_radius=6)
            pixels(screen, ICONS["hammer"], (70, HAMMER_BUTTON.centery), 5, INK)
            text(screen, fonts, "Молоток", (145, HAMMER_BUTTON.centery), 22, INK, True)
            pygame.draw.rect(screen, PAPER, END_BUTTON, border_radius=6)
            text(screen, fonts, "Конец хода  ->", END_BUTTON.center, 22, INK, True)
        text(screen, fonts, ("Возьмите карту: из колоды или белку (кнопки слева)" if game.need_draw else "Выберите карту (зверям отметьте жертвы), затем клетку"), (W // 2, 695), 16, center=True)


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
    if game.need_draw:
        if HAMMER_BUTTON.collidepoint(pos) or END_BUTTON.collidepoint(pos):
            game.take(END_BUTTON.collidepoint(pos))
        return
    if END_BUTTON.collidepoint(pos):
        game.selected = None
        game.hammer = False
        next_attack(game, game.end_turn())
        return
    if HAMMER_BUTTON.collidepoint(pos):
        game.hammer = not game.hammer
        game.marked = set()
        game.selected = None
        return
    n = len(game.players[game.current].hand)
    for i in reversed(range(n)):  # верхняя карта перекрывает соседнюю
        if hand_rect(i, n).collidepoint(pos):
            game.selected = i
            game.marked = set()
            game.hammer = False
            return
    for col in range(COLS):
        if cell_rect(game.current, col, game.angle).collidepoint(pos):
            if game.hammer:
                if game.board[game.current][col]:
                    game.destroy(game.current, col)
                    game.hammer = False
            elif game.board[game.current][col] and game.selected is None:
                game.gamble(col)
            elif game.board[game.current][col] and game.players[game.current].hand[game.selected].key in BEASTS:
                if col in game.marked and len(game.marked) == game.players[game.current].hand[game.selected].cost \
                        and game.board[game.current][col].effect not in ("cat", "golem"):
                    game.play(col)  # второй щелчок: поставить на место жертвы
                else:
                    game.mark(col)
            else:
                game.play(col)


READY_BUTTON = pygame.Rect(480, 630, 240, 55)


CLASS_BUTTON = pygame.Rect(950, 25, 220, 50)
CLEAR_BUTTON = pygame.Rect(30, 25, 180, 50)
page = ROBOT_DECK  # открытая вкладка выбора колоды


def select_buttons(i):
    x, y = 105 + i % 6 * 170, 280 + i // 6 * 250
    return pygame.Rect(x, y, 40, 36), pygame.Rect(x + 100, y, 40, 36)  # минус, плюс


def draw_select(screen, fonts, player, counts):
    screen.fill((24, 38, 48))
    total = sum(counts.values())
    text(screen, fonts, f"Игрок {player + 1}, соберите колоду: {total}/{DECK_SIZE}",
         (W // 2, 50), 30, COLORS[player], True)
    pygame.draw.rect(screen, PAPER, CLEAR_BUTTON, border_radius=8)
    text(screen, fonts, "Очистить", CLEAR_BUTTON.center, 22, INK, True)
    hover = None
    pygame.draw.rect(screen, PAPER, CLASS_BUTTON, border_radius=8)
    label = "Следующая страница ->" if page is ROBOT_DECK else "Следующая страница ->" if page is BEAST_DECK else "Следующая страница ->"
    text(screen, fonts, label, CLASS_BUTTON.center, 22, INK, True)
    for i, key in enumerate(page):
        card = Card(key)
        rect = pygame.Rect(105 + i % 6 * 170, 95 + i // 6 * 250, 140, 175)
        draw_card(screen, fonts, card, rect, COLORS[player])
        if rect.collidepoint(pygame.mouse.get_pos()):
            hover = key
        minus, plus = select_buttons(i)
        for button, sign in ((minus, "-"), (plus, "+")):
            pygame.draw.rect(screen, PAPER, button, border_radius=6)
            text(screen, fonts, sign, button.center, 30, INK, True)
        text(screen, fonts, f"x {counts[key]}", (rect.centerx, minus.centery), 30, center=True)
    text(screen, fonts, INFO[hover] if hover else "Наведите мышь на карту, чтобы узнать эффект.",
         (W // 2, 600), 22, center=True)
    pygame.draw.rect(screen, PAPER if total == DECK_SIZE else (90, 90, 100), READY_BUTTON, border_radius=8)
    text(screen, fonts, "Готово", READY_BUTTON.center, 30, INK, True)


def click_select(counts, pos):
    """Меняет колоду; True, если игрок нажал «Готово» с полной колодой."""
    if CLASS_BUTTON.collidepoint(pos):
        global page
        page = BEAST_DECK if page is ROBOT_DECK else MAGE_DECK if page is BEAST_DECK else ROBOT_DECK
        return False
    if CLEAR_BUTTON.collidepoint(pos):
        counts.update(dict.fromkeys(counts, 0))
    for i, key in enumerate(page):
        minus, plus = select_buttons(i)
        if minus.collidepoint(pos) and counts[key] > 0:
            counts[key] -= 1
        if plus.collidepoint(pos) and sum(counts.values()) < DECK_SIZE:
            counts[key] += 1
    return READY_BUTTON.collidepoint(pos) and sum(counts.values()) == DECK_SIZE


def choose_decks(screen, fonts, clock, scanlines):
    decks = []
    for player in range(2):
        counts = dict.fromkeys(ROBOT_DECK + BEAST_DECK + MAGE_DECK, 0)
        counts.update(default_deck())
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