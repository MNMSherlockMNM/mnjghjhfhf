"""Звери: платят жертвами (каплями крови)."""
from .base import Blocker, Card, Flyer, Hunter, Sidestepper


class Beast(Card):
    is_beast = True

    def can_pay(self, game):
        return self.cost <= sum(1 for c in game.board[game.current] if c)

    def pay(self, game, sacrifices):
        if len(sacrifices) < self.cost:
            return False
        for col in sacrifices:
            victim = game.board[game.current][col]
            if victim:  # бомба могла взорвать соседнюю жертву
                victim.on_sacrifice(game, game.current, col)
        return True


class Squirrel(Beast):
    key, name = "squirrel", "Белка"
    description = "Ничего не умеет, зато годится в жертву."


class Frog(Blocker, Beast):
    key, name, cost, hp, dmg = "frog", "Лягушка", 1, 2, 1
    description = "Принимает на себя удар летуна напротив."


class Fawn(Sidestepper, Beast):
    key, name, cost, dmg, grows_into = "fawn", "Оленёнок", 1, 1, "deer"
    description = "Ходит вбок. На следующем вашем ходу станет Оленем."


class Deer(Sidestepper, Beast):
    key, name, cost, hp, dmg = "deer", "Олень", 2, 4, 2
    description = "После атаки сдвигается вбок."


class Cub(Beast):
    key, name, cost, dmg, grows_into = "cub", "Волчонок", 1, 1, "wolf"
    description = "На следующем вашем ходу станет Волком."


class Wolf(Beast):
    key, name, cost, hp, dmg = "wolf", "Волк", 2, 2, 3
    description = "Без эффектов."


class Stoat(Beast):
    key, name, cost, hp, dmg = "stoat", "Горностай", 1, 2, 1
    description = "Без эффектов."


class Cat(Beast):
    key, name, cost, icon, keeps_cell = "cat", "Кошка", 1, "cat", True
    description = "Даёт кровь, но не умирает при жертве."

    def on_sacrifice(self, game, owner, col):
        pass


class Mole(Beast):
    key, name, cost, hp, icon = "mole", "Крот", 1, 4, "mole"
    intercepts = True
    description = "Перебегает под удар в пустую клетку своего ряда."


class Raven(Flyer, Beast):
    key, name, cost, hp, dmg = "raven", "Ворон", 2, 3, 2
    description = "Летун: бьёт мимо карт на весы."


class Hawk(Flyer, Beast):
    key, name, cost, dmg = "hawk", "Ястреб", 2, 3
    description = "Летун: бьёт мимо карт на весы."


class Dog(Hunter, Beast):
    key, name, cost, hp, dmg = "dog", "Пёс-гончая", 2, 3, 2
    description = "Прыгает напротив вражеской карты, занявшей пустую клетку."


class Viper(Beast):
    key, name, cost, dmg, icon, deadly = "viper", "Гадюка", 2, 1, "viper", True
    description = "Убивает карту одним ударом."


BEASTS = [Squirrel, Frog, Fawn, Deer, Cub, Wolf, Stoat, Cat, Mole, Raven, Hawk, Dog, Viper]
