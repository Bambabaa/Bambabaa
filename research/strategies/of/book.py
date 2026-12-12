"""Market-by-order book reconstruction (reference Python; production uses the TS OrderBook in orderflow-platform).
State per order id: side, price, size. Actions follow Databento MBO: A add, C cancel, M modify, F fill, T trade (no book effect), R clear."""
from collections import defaultdict

class OrderBook:
    def __init__(self):
        self.orders = {}                                  # id -> [side, price, size]
        self.levels = {"B": defaultdict(int), "A": defaultdict(int)}
        self.queue = {"B": defaultdict(list), "A": defaultdict(list)}   # FIFO order ids per price

    def _rm(self, oid, qty=None):
        side, px, sz = self.orders[oid]; q = sz if qty is None else min(qty, sz)
        self.levels[side][px] -= q
        if self.levels[side][px] <= 0: del self.levels[side][px]
        if q == sz:
            del self.orders[oid]; self.queue[side][px].remove(oid)
            if not self.queue[side][px]: del self.queue[side][px]
        else: self.orders[oid][2] -= q

    def apply(self, action, oid, side=None, price=None, size=0):
        if action == "R":
            self.__init__(); return
        if action == "A":
            if oid in self.orders: raise ValueError(f"duplicate add {oid}")
            self.orders[oid] = [side, price, size]; self.levels[side][price] += size; self.queue[side][price].append(oid)
        elif action == "C":
            if oid in self.orders: self._rm(oid, size or None)
        elif action == "F":
            if oid in self.orders: self._rm(oid, size)
        elif action == "M":
            if oid not in self.orders: return self.apply("A", oid, side, price, size)
            s0, p0, z0 = self.orders[oid]
            if price != p0 or size > z0:                      # price change or size up -> loses priority
                self._rm(oid); self.apply("A", oid, side, price, size)
            else:                                             # size down keeps priority
                self.levels[s0][p0] -= z0 - size; self.orders[oid][2] = size
        # "T" (trade print) changes nothing; fills arrive as F

    def best(self, side):
        lv = self.levels[side]
        if not lv: return None
        return max(lv) if side == "B" else min(lv)

    def depth(self, side, n=10):
        lv = self.levels[side]; ks = sorted(lv, reverse=(side == "B"))[:n]
        return [(k, lv[k]) for k in ks]

    def queue_ahead(self, oid):
        side, px, _ = self.orders[oid]; q = self.queue[side][px]
        return sum(self.orders[o][2] for o in q[: q.index(oid)])

    def check(self):
        b, a = self.best("B"), self.best("A")
        assert b is None or a is None or b < a, f"crossed book {b} >= {a}"
        for s in "BA":
            for px, v in self.levels[s].items():
                assert v > 0 and v == sum(self.orders[o][2] for o in self.queue[s][px])
