import random

from cards import create_card, default_deck


class Player:
    def __init__(self, counts=None):
        counts = counts or default_deck()
        self.deck = [create_card(k) for k in counts for _ in range(counts[k])]
        random.shuffle(self.deck)
        self.hand = []
        self.energy = 0
        self.max_energy = 0
        self.limit = 0

    def draw(self, n=1):
        for _ in range(n):
            if self.deck:
                self.hand.append(self.deck.pop())
