"Общие настройки игры."
import time

W, H = 1200, 720
COLS = 4
LIMIT = 5  # перевес на весах для победы
MAX_ENERGY = 6
ZAP_MS = 700  # вспышка значка дрона
ATTACK_MS = 450  # длительность удара
DECK_SIZE = 30


def now_ms():
    return int(time.monotonic() * 1000)
