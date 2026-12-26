"""Базовые классы карт и общие умения (примеси).

Игра не проверяет названия эффектов: она вызывает методы карты,
а каждый наследник переопределяет то, что у него особенное.
"""


class Card:
    key = name = description = ""
    cost = dmg = 0
    hp = 1
    icon = None
    gem = None
    gem_cost = None
    grows_into = None
    energy_bonus = 0
    mox_bonus = 0
    is_beast = False
    flies = False
    deadly = False
    blocks_flyers = False
    hunts = False
    intercepts = False
    keeps_cell = False

    def __init__(self):
        self.hp = type(self).hp
        self.dmg = type(self).dmg
        self.direction = 1

    # атака
    def power(self, game, owner):
        return self.dmg

    def targets(self, col):
        return [col]

    # розыгрыш
    def can_pay(self, game):
        return self.cost <= game.active.energy

    def pay(self, game, sacrifices):
        if not self.can_pay(game):
            return False
        game.active.energy -= self.cost
        return True


    def on_play(self, game):
        pass

    def on_click(self, game):
        pass

    def on_death(self, game, owner, col):
        pass

    def on_enemy_appeared(self, game, owner, col):
        pass

    def after_attack(self, game, col):
        pass

    def on_sacrifice(self, game, owner, col):
        game.remove_and_check(owner, col)

    def can_survive(self, game, owner):
        return True


class Flyer:
    """Бьёт мимо карт прямо на весы."""
    flies = True
    icon = "fly"


class Blocker:
    """Принимает на себя удар летуна."""
    blocks_flyers = True
    icon = "jumper"


class Hunter:
    """Гончая: прыгает напротив занявшей пустую клетку карты."""
    hunts = True
    icon = "hound"


class Sidestepper:
    """После атаки сдвигается вбок."""
    icon = "miner"

    def after_attack(self, game, col):
        game.sidestep(self, col)
