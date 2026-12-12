import pytest
from of.book import OrderBook

def test_add_cancel_fill_levels():
    b = OrderBook()
    b.apply("A", 1, "B", 100, 5); b.apply("A", 2, "B", 100, 3); b.apply("A", 3, "A", 101, 4)
    assert b.best("B") == 100 and b.best("A") == 101 and b.levels["B"][100] == 8
    b.apply("F", 1, size=2); assert b.levels["B"][100] == 6 and b.orders[1][2] == 3
    b.apply("C", 2); assert b.levels["B"][100] == 3 and 2 not in b.orders
    b.apply("F", 1, size=3); assert 100 not in b.levels["B"] and b.best("B") is None
    b.check()

def test_modify_priority_rules():
    b = OrderBook()
    b.apply("A", 1, "A", 105, 2); b.apply("A", 2, "A", 105, 2)
    b.apply("M", 1, "A", 105, 1)           # size down keeps priority
    assert b.queue["A"][105] == [1, 2] and b.queue_ahead(2) == 1
    b.apply("M", 1, "A", 105, 5)           # size up loses priority
    assert b.queue["A"][105] == [2, 1] and b.queue_ahead(1) == 2
    b.apply("M", 2, "A", 104, 2)           # price change moves level
    assert b.best("A") == 104 and b.levels["A"][105] == 5
    b.check()

def test_trade_print_no_effect_and_clear():
    b = OrderBook(); b.apply("A", 1, "B", 99, 1); b.apply("T", 0, "A", 99, 1)
    assert b.levels["B"][99] == 1
    b.apply("R", 0); assert not b.orders and b.best("B") is None

def test_crossed_book_detected():
    b = OrderBook(); b.apply("A", 1, "B", 101, 1); b.apply("A", 2, "A", 100, 1)
    with pytest.raises(AssertionError): b.check()

def test_duplicate_add_rejected():
    b = OrderBook(); b.apply("A", 1, "B", 1, 1)
    with pytest.raises(ValueError): b.apply("A", 1, "B", 1, 1)
