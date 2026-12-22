import unittest

from inventory import Inventory, load, parse_line


class InventoryTest(unittest.TestCase):
    def test_add_and_total(self):
        inv = Inventory()
        inv.add("apple", 3, 0.5)
        inv.add("pear", 2, 1.25)
        self.assertAlmostEqual(inv.total_value(), 4.0)

    def test_add_existing_keeps_price(self):
        inv = Inventory()
        inv.add("apple", 3, 0.5)
        inv.add("apple", 2, 0.9)
        self.assertEqual(inv.items["apple"], (5, 0.5))

    def test_remove(self):
        inv = Inventory()
        inv.add("a", 5, 1.0)
        inv.remove("a", 2)
        self.assertEqual(inv.items["a"], (3, 1.0))
        inv.remove("a", 3)
        self.assertNotIn("a", inv.items)
        with self.assertRaises(ValueError):
            inv.add("b", 0, 1.0)

    def test_low_stock(self):
        inv = Inventory()
        for name, qty in [("zeta", 1), ("alpha", 2), ("mid", 5), ("beta", 3)]:
            inv.add(name, qty, 1.0)
        self.assertEqual(inv.low_stock(3), ["alpha", "zeta"])

    def test_parse_line(self):
        self.assertEqual(parse_line("  Apple , 3 , 0.5 "), ("apple", 3, 0.5))

    def test_load(self):
        inv = load(["# header", "Apple,3,0.5", "", "   # indented comment", "pear,2,1.25"])
        self.assertEqual(sorted(inv.items), ["apple", "pear"])

    def test_remove_missing(self):
        with self.assertRaises(KeyError):
            Inventory().remove("x", 1)


if __name__ == "__main__":
    unittest.main()
