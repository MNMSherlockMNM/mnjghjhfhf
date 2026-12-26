"""Маги и моксы: платят самоцветами, которые не тратятся."""
from .base import Card, Flyer


class Mage(Card):
    def can_pay(self, game):
        return self.gem_cost is None or self.gem_cost in game.gems(game.current)


class Mox(Mage):
    icon = "mox"

    def power(self, game, owner):
        return self.dmg + sum(c.mox_bonus for c in game.board[owner] if c)


class GreenMox(Mox):
    key, name, gem = "mox_green", "Зелёный мокс", "green"
    description = "Даёт зелёный самоцвет."


class OrangeMox(Mox):
    key, name, gem = "mox_orange", "Оранжевый мокс", "orange"
    description = "Даёт оранжевый самоцвет."


class BlueMox(Mox):
    key, name, gem = "mox_blue", "Синий мокс", "blue"
    description = "Даёт синий самоцвет."


class GemDependent(Mage):
    """Умирает без самоцветов на своей стороне."""
    icon = "needgem"

    def can_survive(self, game, owner):
        return bool(game.gems(owner))


class Apprentice(GemDependent):
    key, name, dmg = "apprentice", "Ученик мага", 1
    description = "Умирает, если на вашей стороне нет самоцветов."


class GreenMage(Mage):
    key, name, hp, icon, gem_cost = "green_mage", "Зелёный маг", 2, "gemmage", "green"
    description = "Нужен зелёный самоцвет. Сила равна числу зелёных самоцветов на вашей стороне."

    def power(self, game, owner):
        return game.gems(owner).count("green")


class Sage(Mage):
    key, name, hp, dmg, gem_cost = "sage", "Младший мудрец", 2, 1, "green"
    description = "Нужен зелёный самоцвет. Без эффектов."


class Witch(Mage):
    key, name, icon, gem_cost = "witch", "Оранжевая ведьма", "witch", "orange"
    mox_bonus = 1
    description = "Нужен оранжевый самоцвет. Пока на поле, ваши моксы получают +1 к атаке."


class Golem(Mage):
    key, name, dmg, icon, gem_cost = "golem", "Голем", 1, "golem", "orange"
    keeps_cell = True
    description = "Нужен оранжевый самоцвет. Погибая, оставляет на своей клетке оранжевый мокс."

    def on_death(self, game, owner, col):
        game.board[owner][col] = OrangeMox()
        game.log.append("Голем оставляет оранжевый самоцвет")


class Dummy(Mage):
    key, name, hp, gem_cost = "dummy", "Манекен чародея", 3, "orange"
    description = "Нужен оранжевый самоцвет. Без эффектов."


class BlueMage(Mage):
    key, name, icon, gem_cost = "blue_mage", "Синий маг", "scholar", "blue"
    description = "Нужен синий самоцвет. При выходе: возьмите по карте за каждый ваш мокс на поле."

    def on_play(self, game):
        game.active.draw(len(game.gems(game.current)))


class Fanatic(GemDependent):
    key, name, dmg, gem_cost = "fanatic", "Фанат самоцветов", 2, "blue"
    description = "Нужен синий самоцвет. Умирает, если на вашей стороне нет самоцветов."


class Soarer(Flyer, Mage):
    key, name, dmg, gem_cost = "soarer", "Парящий маг", 1, "blue"
    description = "Нужен синий самоцвет. Летун: бьёт мимо карт на весы."


MAGES = [GreenMox, OrangeMox, BlueMox, Apprentice, GreenMage, Sage, Witch,
         Golem, Dummy, BlueMage, Fanatic, Soarer]
