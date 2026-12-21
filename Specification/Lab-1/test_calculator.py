import unittest
from calculator import add, subtract, multiply, divide, classify_number


class TestCalculator(unittest.TestCase):
    def test_add(self):
        self.assertEqual(add(2, 3), 5)
        self.assertEqual(add(-1, 4), 3)

    def test_subtract(self):
        self.assertEqual(subtract(10, 4), 6)

    def test_multiply(self):
        self.assertEqual(multiply(3, 5), 15)

    def test_divide(self):
        self.assertEqual(divide(10, 2), 5)
        with self.assertRaises(ValueError):
            divide(10, 0)

    def test_classify_number(self):
        self.assertEqual(classify_number(5), "Positive")
        self.assertEqual(classify_number(0), "Zero")
        self.assertEqual(classify_number(-2), "Negative")


if __name__ == "__main__":
    unittest.main()