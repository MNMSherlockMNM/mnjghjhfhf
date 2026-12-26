"""Каталог карт и фабрика."""
from config import DECK_SIZE

from .beasts import BEASTS
from .mages import MAGES
from .robots import ROBOTS

CATALOG = {cls.key: cls for cls in ROBOTS + BEASTS + MAGES}
ROBOT_DECK = [cls.key for cls in ROBOTS]
BEAST_DECK = [cls.key for cls in BEASTS[1:]]  # белки выдаются отдельно
MAGE_DECK = [cls.key for cls in MAGES]


def create_card(key):
    return CATALOG[key]()


def default_deck(keys=ROBOT_DECK):
    base, extra = divmod(DECK_SIZE, len(keys))
    return {k: base + (i < extra) for i, k in enumerate(keys)}
