import random
import sys

import pygame

W, H = 1000, 720
COLS = 4
PLAYER_HP = 15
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
        self.name, self.cost, self.hp, self.dmg, self.effect, self.hint = CARDS[key]
        self.direction = 1  # для шахтёра: 1 вправо, -1 влево


class Player:
    def __init__(self):
        self.deck = [Card(k) for k in CARDS for _ in range(DECK_COPIES)]
        random.shuffle(self.deck)
        self.hand = []
        self.hp = PLAYER_HP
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
            self.players[enemy].hp -= dmg
            self.log.append(f"Игрок {enemy + 1} получает {dmg} урона")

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
        if self.players[enemy].hp <= 0:
            self.winner = self.current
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


def draw_card(screen, fonts, card, rect, color, selected=False):
    pygame.draw.rect(screen, color, rect, border_radius=8)
    if selected:
        pygame.draw.rect(screen, (255, 220, 60), rect, 4, border_radius=8)
    x, y = rect.center
    text(screen, fonts, card.name, (x, rect.y + 18), 16, center=True)
    text(screen, fonts, f"Цена {card.cost}", (x, rect.y + 45), 16, center=True)
    text(screen, fonts, card.hint, (x, y + 10), 13, center=True)
    text(screen, fonts, f"HP {card.hp}  ATK {card.dmg}", (x, rect.bottom - 20), 16, center=True)
    if card.effect == "miner":
        text(screen, fonts, "->" if card.direction == 1 else "<-", (x, y + 32), 22, center=True)


def draw(screen, fonts, game):
    screen.fill((28, 30, 38))
    for pl in range(2):
        for col in range(COLS):
            rect = cell_rect(pl, col)
            pygame.draw.rect(screen, (55, 58, 70), rect, border_radius=8)
            if game.board[pl][col]:
                draw_card(screen, fonts, game.board[pl][col], rect.inflate(-10, -10), COLORS[pl])

    for pl, y in ((1, 30), (0, 455)):
        p = game.players[pl]
        info = (f"Игрок {pl + 1}   HP: {p.hp}   Энергия: {p.energy}/{p.max_energy}"
                f"   Рука: {len(p.hand)}   Колода: {len(p.deck)}")
        text(screen, fonts, info, (40, y), 22, COLORS[pl])

    text(screen, fonts, "События:", (730, 70), 22)
    for i, line in enumerate(game.log[-12:]):
        text(screen, fonts, line, (710, 105 + i * 26), 14)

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