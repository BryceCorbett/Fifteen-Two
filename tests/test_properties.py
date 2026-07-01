"""Property-based invariants that must hold for any hand (needs hypothesis)."""

import os
import sys

import pytest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

hypothesis = pytest.importorskip("hypothesis")
from hypothesis import given  # noqa: E402
from hypothesis import strategies as st  # noqa: E402

from cribbage.cards import make_deck, parse_card  # noqa: E402
from cribbage.scoring import pegging_points, score_hand  # noqa: E402

DECK = make_deck()


def cards(k):
    """A strategy drawing k distinct cards from the deck."""
    return st.lists(st.sampled_from(DECK), min_size=k, max_size=k, unique=True)


@given(cards(5))
def test_show_score_nonnegative_and_crib_not_higher(c):
    hand, starter = c[:4], c[4]
    normal = score_hand(hand, starter, is_crib=False)
    crib = score_hand(hand, starter, is_crib=True)
    assert normal >= 0 and crib >= 0
    assert crib <= normal  # the crib only removes the 4-card-flush option


@given(cards(4))
def test_pegging_points_nonnegative(c):
    count = sum(x.value for x in c)
    assert pegging_points(c, count) >= 0


@given(st.sampled_from(DECK))
def test_parse_card_roundtrips(card):
    assert parse_card(str(card)) == card
