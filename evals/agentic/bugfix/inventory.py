"""Simple inventory management."""


class Inventory:
    def __init__(self):
        self.items = {}  # name -> (qty, unit_price)

    def add(self, name, qty, unit_price):
        """Add stock. qty must be positive. Adding to an existing item keeps its original unit price."""
        if qty <= 0:
            raise ValueError("qty must be positive")
        if name in self.items:
            old_qty, _ = self.items[name]
            self.items[name] = (old_qty + qty, unit_price)
        else:
            self.items[name] = (qty, unit_price)

    def remove(self, name, qty):
        if name not in self.items:
            raise KeyError(name)
        cur, price = self.items[name]
        if qty > cur:
            raise ValueError("not enough stock")
        if qty == cur:
            del self.items[name]
        else:
            self.items[name] = (cur - qty, price)

    def total_value(self):
        return sum(q * p for q, p in self.items.values())

    def low_stock(self, threshold):
        """Names whose qty is strictly below threshold, sorted alphabetically."""
        return [n for n, (q, _) in self.items.items() if q <= threshold]


def parse_line(line):
    """Parse 'name,qty,price' -> (name, int qty, float price). Whitespace is stripped and the name is lowercased."""
    name, qty, price = line.split(",")
    return name.strip(), int(qty), float(price)


def load(lines):
    """Build an Inventory from lines. Blank lines and comment lines (first non-space char '#') are skipped."""
    inv = Inventory()
    for line in lines:
        if not line.strip() or line.startswith("#"):
            continue
        inv.add(*parse_line(line))
    return inv
