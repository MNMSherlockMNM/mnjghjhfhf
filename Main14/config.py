"Общие настройки игры."
import time

W, H = 1200, 720
COLS = 4
LIMIT = 5
MAX_ENERGY = 6
ZAP_MS = 700
ATTACK_MS = 450
DECK_SIZE = 30


def now_ms():
    return int(time.monotonic() * 1000)
