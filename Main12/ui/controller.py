"""Ввод игрока и состояние интерфейса: выбор, анимации, поворот поля."""
import math

from config import ATTACK_MS, ZAP_MS, now_ms

from .layout import END_BUTTON, HAMMER_BUTTON, cell_rect, hand_rect


class GameController:
    def __init__(self, game):
        self.game = game
        self.selected = None  # номер карты в руке
        self.marked = set()  # клетки, выбранные в жертву
        self.hidden = True  # карты скрыты, пока игрок не сел за компьютер
        self.hammer = False
        self.anim = None  # (удары, откуда, куда, время)
        self.shown = 0.0  # положение весов на экране
        self.angle = math.pi * game.current

    def zapping(self):
        return self.game.zap is not None and now_ms() - self.game.zap[2] < ZAP_MS

    def turning(self):
        return self.angle != math.pi * self.game.current

    def update(self):
        self.shown += (self.game.balance - self.shown) * 0.08
        goal, step = math.pi * self.game.current, math.pi / 50
        if not self.anim and not self.zapping():
            self.angle += max(-step, min(step, goal - self.angle))
        if self.anim and now_ms() - self.anim[3] >= ATTACK_MS:
            self.next_attack(self.anim[0])

    def next_attack(self, steps):
        player = self.anim_owner
        step = next(steps, None)  # здесь применяется урон прошлого удара
        self.anim = (steps, *step, now_ms()) if step else None
        if step is None and self.game.current != player:  # ход перешёл
            self.hidden = True
            self.reset_choice()

    def reset_choice(self):
        self.selected = None
        self.marked = set()
        self.hammer = False

    def click(self, pos):
        game = self.game
        if game.winner is not None or self.anim or self.turning():
            return
        if self.hidden:
            self.hidden = False
        elif game.need_draw:
            if HAMMER_BUTTON.collidepoint(pos) or END_BUTTON.collidepoint(pos):
                game.take(END_BUTTON.collidepoint(pos))
        elif END_BUTTON.collidepoint(pos):
            self.reset_choice()
            self.anim_owner = game.current
            self.next_attack(game.end_turn())
        elif HAMMER_BUTTON.collidepoint(pos):
            hammer = not self.hammer
            self.reset_choice()
            self.hammer = hammer
        elif not self.click_hand(pos):
            for col in range(len(game.board[0])):
                if cell_rect(game.current, col, self.angle).collidepoint(pos):
                    self.click_cell(col)

    def click_hand(self, pos):
        n = len(self.game.active.hand)
        for i in reversed(range(n)):  # верхняя карта перекрывает соседнюю
            if hand_rect(i, n).collidepoint(pos):
                self.reset_choice()
                self.selected = i
                return True
        return False

    def click_cell(self, col):
        game = self.game
        target = game.board[game.current][col]
        if self.hammer:
            if target:
                game.remove_and_check(game.current, col)
                self.hammer = False
        elif self.selected is None:
            if target:
                target.on_click(game)
        else:
            card = game.active.hand[self.selected]
            ready = col in self.marked and len(self.marked) == card.cost  # второй щелчок
            if target and card.is_beast and not (ready and not target.keeps_cell):
                self.mark(col, card.cost)
            else:
                self.play(col)

    def mark(self, col, cost):
        if col in self.marked:
            self.marked.remove(col)
        elif len(self.marked) < cost:
            self.marked.add(col)

    def play(self, col):
        row = self.game.board[self.game.current]
        self.marked = {c for c in self.marked if row[c]}  # жертва могла уже погибнуть
        if self.game.play(self.selected, col, self.marked):
            self.selected = None
            self.marked = set()
