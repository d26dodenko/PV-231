import unittest
from random import Random
from unittest.mock import patch

from blackjack import _bj_deal, _bj_is_blackjack, _bj_new_deck, _bj_rank, _bj_value


class DeckTests(unittest.TestCase):
    def test_deck_contains_each_card_once(self):
        deck = _bj_new_deck()
        expected = {rank + suit for rank in "2 3 4 5 6 7 8 9 10 J Q K A".split() for suit in "SHDC"}
        self.assertEqual(len(deck), 52)
        self.assertEqual(set(deck), expected)

    def test_deck_uses_shuffled_order(self):
        with patch("blackjack.random.shuffle", side_effect=Random(3).shuffle) as shuffle:
            deck = _bj_new_deck()

        shuffle.assert_called_once_with(deck)
        unshuffled = [rank + suit for rank in "2 3 4 5 6 7 8 9 10 J Q K A".split() for suit in "SHDC"]
        self.assertNotEqual(deck, unshuffled)

    def test_deal_defaults_to_one_card(self):
        deck, hand = ["2S", "3H"], ["4D"]
        _bj_deal(deck, hand)
        self.assertEqual(hand, ["4D", "3H"])
        self.assertEqual(deck, ["2S"])

    def test_two_cards_are_dealt_from_end(self):
        deck, hand = ["2S", "3H", "4D"], []
        _bj_deal(deck, hand, 2)
        self.assertEqual(hand, ["4D", "3H"])
        self.assertEqual(deck, ["2S"])

    def test_deal_stops_when_deck_is_exhausted(self):
        deck, hand = ["2S"], ["4D"]
        _bj_deal(deck, hand, 2)
        self.assertEqual(hand, ["4D", "2S"])
        self.assertEqual(deck, [])

    def test_zero_cards_leaves_deck_and_hand_unchanged(self):
        deck, hand = ["2S"], ["4D"]
        _bj_deal(deck, hand, 0)
        self.assertEqual(hand, ["4D"])
        self.assertEqual(deck, ["2S"])


class HandTests(unittest.TestCase):
    def test_two_character_rank(self):
        self.assertEqual(_bj_rank("10H"), "10")

    def test_empty_hand(self):
        self.assertEqual(_bj_value([]), 0)

    def test_number_cards_add_face_values(self):
        self.assertEqual(_bj_value(["2H", "10C", "7S"]), 19)

    def test_face_cards_each_count_as_ten(self):
        for card in ("JS", "QH", "KD"):
            with self.subTest(card=card):
                self.assertEqual(_bj_value([card, "2C"]), 12)

    def test_ace_counts_as_eleven_below_limit(self):
        self.assertEqual(_bj_value(["AS", "9H"]), 20)

    def test_ace_keeps_eleven_at_exactly_twenty_one(self):
        self.assertEqual(_bj_value(["AS", "10H"]), 21)

    def test_ace_drops_to_one_to_avoid_bust(self):
        self.assertEqual(_bj_value(["AS", "9H", "5D"]), 15)

    def test_two_aces_can_both_drop_to_one(self):
        self.assertEqual(_bj_value(["AS", "AH", "9D", "8C"]), 19)

    def test_hand_can_still_bust_after_ace_drops_to_one(self):
        self.assertEqual(_bj_value(["AS", "KH", "QD", "2C"]), 23)

    def test_bust_without_aces(self):
        self.assertEqual(_bj_value(["KS", "QH", "2D"]), 22)

    def test_two_card_twenty_one_is_blackjack(self):
        self.assertTrue(_bj_is_blackjack(["AS", "KH"]))

    def test_two_card_twenty_is_not_blackjack(self):
        self.assertFalse(_bj_is_blackjack(["10S", "KH"]))

    def test_three_card_twenty_one_is_not_blackjack(self):
        hand = ["7S", "7H", "7D"]
        self.assertEqual(_bj_value(hand), 21)
        self.assertFalse(_bj_is_blackjack(hand))


if __name__ == "__main__":
    unittest.main()
