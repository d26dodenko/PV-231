"""Карточная логика Blackjack из курсового проекта Casino."""

import random


def _bj_new_deck():
    ranks = ["2", "3", "4", "5", "6", "7", "8", "9", "10", "J", "Q", "K", "A"]
    suits = ["S", "H", "D", "C"]
    deck = [f"{r}{s}" for r in ranks for s in suits]
    random.shuffle(deck)
    return deck


def _bj_rank(card: str):
    return card[:-1]


def _bj_value(hand):
    total = 0
    aces = 0
    for c in hand:
        r = _bj_rank(c)
        if r in ("J", "Q", "K"):
            total += 10
        elif r == "A":
            aces += 1
            total += 11
        else:
            total += int(r)
    while total > 21 and aces > 0:
        total -= 10
        aces -= 1
    return total


def _bj_is_blackjack(hand):
    return len(hand) == 2 and _bj_value(hand) == 21


def _bj_deal(deck, hand, n=1):
    for _ in range(n):
        if not deck:
            return
        hand.append(deck.pop())
