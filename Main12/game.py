import random

from cards import create_card
from config import COLS, LIMIT, MAX_ENERGY, now_ms
from player import Player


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
        self.zap = None  # (владелец дрона, столбец, время)
        self.need_draw = True
        self.start_turn()

    @property
    def active(self):
        return self.players[self.current]

    def gems(self, owner):
        return [c.gem for c in self.board[owner] if c and c.gem]

    # ход
    def start_turn(self):
        p = self.active
        row = self.board[self.current]
        p.max_energy = min(MAX_ENERGY, p.max_energy + 1)
        p.limit = min(MAX_ENERGY, p.max_energy + sum(c.energy_bonus for c in row if c))
        p.energy = p.limit
        self.need_draw = True  # игрок выбирает, откуда взять карту
        for col, card in enumerate(row):
            if card and card.grows_into:
                adult = create_card(card.grows_into)
                adult.hp -= type(card).hp - card.hp  # раны сохраняются
                adult.direction = card.direction
                row[col] = adult

    def take(self, squirrel):
        if squirrel:
            self.active.hand.append(create_card("squirrel"))  # белки не кончаются
        elif self.active.deck:
            self.active.draw()
        else:
            return
        self.need_draw = False

    def play(self, index, col, sacrifices=()):
        """Выкладывает карту из руки; True, если получилось."""
        row = self.board[self.current]
        card = self.active.hand[index]
        if row[col] and (col not in sacrifices or row[col].keeps_cell):
            return False
        if not card.pay(self, sacrifices):
            return False
        card.direction = 1 if self.current == 0 else -1
        row[col] = self.active.hand.pop(index)
        card.on_play(self)
        self.arrived(self.current, col)
        self.check_survivors()
        return True

    def end_turn(self):
        """Генератор: перед каждым ударом отдаёт (откуда, куда) для анимации."""
        self.log = []
        row = self.board[self.current]
        # запоминаем карты заранее, чтобы шахтёр не атаковал дважды
        order = row if self.current == 0 else row[::-1]
        for card in [c for c in order if c]:
            if card not in row:
                continue
            col = row.index(card)
            if card.power(self, self.current):
                targets = card.targets(col)
                if self.current == 1:
                    targets = targets[::-1]  # тоже слева направо на экране
                for t in targets:
                    if card not in row:
                        break
                    yield col, t
                    self.attack(t, card.power(self, self.current), card.flies, card.deadly)
            if card in row:
                card.after_attack(self, col)

        if abs(self.balance) >= LIMIT:
            self.winner = 0 if self.balance > 0 else 1
            return
        self.current = 1 - self.current
        self.start_turn()

    # бой и перемещения
    def attack(self, col, dmg, flying=False, deadly=False):
        enemy = 1 - self.current
        row = self.board[enemy]
        guards = [i for i, c in enumerate(row) if c and c.intercepts]
        if guards and not row[col] and not flying:
            self.jump(enemy, min(guards, key=lambda i: abs(i - col)), col)
            self.arrived(enemy, col)
        target = row[col]
        if target and (not flying or target.blocks_flyers):
            self.hurt(enemy, col, target.hp if deadly else dmg)
        else:
            self.balance += dmg if self.current == 0 else -dmg
            self.log.append(f"Игрок {self.current + 1} кладёт на весы {dmg}")

    def jump(self, owner, src, dst):
        row = self.board[owner]
        row[dst], row[src] = row[src], None

    def sidestep(self, card, col):
        if not 0 <= col + card.direction < COLS:
            card.direction *= -1
        new = col + card.direction
        if self.board[self.current][new] is None:  # занятая клетка: ждёт
            self.jump(self.current, col, new)
            self.arrived(self.current, new)

    def arrived(self, owner, col):
        """Карта заняла клетку: реагируют враг напротив и гончие."""
        self.notify_opposite(owner, col)
        enemy = 1 - owner
        row = self.board[enemy]
        if not self.board[owner][col] or row[col]:
            return
        hunters = [i for i, c in enumerate(row) if c and c.hunts]
        if hunters:
            self.jump(enemy, min(hunters, key=lambda i: abs(i - col)), col)
            self.log.append("Гончая прыгает напротив")
            self.notify_opposite(enemy, col)

    def notify_opposite(self, owner, col):
        watcher = self.board[1 - owner][col]
        if self.board[owner][col] and watcher:
            watcher.on_enemy_appeared(self, 1 - owner, col)

    def zap_card(self, drone_owner, col):
        owner = 1 - drone_owner
        self.zap = (drone_owner, col, now_ms())
        self.log.append(f"Дрон наносит 1 урон: {self.board[owner][col].name}")
        self.hurt(owner, col, 1)

    # гибель
    def hurt(self, owner, col, dmg):
        card = self.board[owner][col]
        card.hp -= dmg
        if card.hp <= 0:
            self.remove_and_check(owner, col)

    def remove(self, owner, col):
        card = self.board[owner][col]
        if not card:
            return
        self.board[owner][col] = None
        self.log.append(f"{card.name} (игрок {owner + 1}) уничтожен")
        card.on_death(self, owner, col)

    def remove_and_check(self, owner, col):
        self.remove(owner, col)
        self.check_survivors()  # после всего взрыва

    def check_survivors(self):
        for owner in (0, 1):
            for col, card in enumerate(self.board[owner]):
                if card and not card.can_survive(self, owner):
                    self.remove(owner, col)
