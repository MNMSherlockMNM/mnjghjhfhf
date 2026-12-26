"""Роботы: платят энергией."""
import random

from config import COLS

from .base import Blocker, Card, Flyer, Hunter, Sidestepper


class Drone(Card):
    key, name, cost, icon = "drone", "Дрон", 1, "drone"
    description = "Бьёт на 1 вражескую карту, появившуюся напротив."

    def on_enemy_appeared(self, game, owner, col):
        game.zap_card(owner, col)


class Miner(Sidestepper, Card):
    key, name, cost, dmg = "miner", "Шахтёр", 2, 1
    description = "После атаки сдвигается вбок и разворачивается у края."


class Automaton(Card):
    key, name, cost, dmg = "auto", "Автоматон", 3, 1
    description = "Без эффектов."


class BigDroid(Card):
    key, name, cost, hp, dmg = "droid", "Дроидище", 5, 3, 1
    description = "Без эффектов."


class SteamBot(Card):
    key, name, cost, hp, dmg = "steam", "Паробот", 6, 2, 2
    description = "Без эффектов."


class Gunner(Card):
    key, name, cost, dmg, icon = "gunner", "Пулемётчик", 6, 2, "gunner"
    description = "Атакует не напротив, а клетки слева и справа от неё."

    def targets(self, col):
        return [c for c in (col - 1, col + 1) if 0 <= c < COLS]


class Jumper(Blocker, Card):
    key, name, cost, hp = "jumper", "Попрыгунчик", 1, 2
    description = "Принимает на себя удар летуна, стоящего напротив."


class EnergyBot(Card):
    key, name, cost, icon = "energy", "Энергобот", 2, "energy"
    energy_bonus = 1
    description = "Пока на поле, даёт +1 энергию в начале хода."


class BombBot(Card):
    key, name, cost, dmg, icon = "bomb", "Бомбобот", 2, 1, "bomb"
    description = "Погибая, уничтожает карты слева, справа и напротив."

    def on_death(self, game, owner, col):
        for o, c in ((owner, col - 1), (owner, col + 1), (1 - owner, col)):
            if 0 <= c < COLS:
                game.remove(o, c)


class GambleBot(Card):
    key, name, cost, icon = "gamble", "Азарт-бот", 3, "gamble"
    description = "Щёлкните по нему на поле: за 1 энергию получит силу от 1 до 6."

    def on_click(self, game):
        if game.active.energy >= 1:
            game.active.energy -= 1
            self.dmg = random.randint(1, 6)
            game.log.append(f"Азарт-бот: сила {self.dmg}")


class FlyDrone(Flyer, Card):
    key, name, cost, dmg = "fly", "Мошкадрон", 3, 1
    description = "Летун: бьёт мимо карт."


class Hound(Hunter, Card):
    key, name, cost, hp, dmg = "hound", "Гончая", 6, 2, 2
    description = "Гаечная гончая: прыгает напротив вражеской карты, занявшей пустую клетку."


ROBOTS = [Drone, Miner, Automaton, BigDroid, SteamBot, Gunner, Jumper,
          EnergyBot, BombBot, GambleBot, FlyDrone, Hound]
