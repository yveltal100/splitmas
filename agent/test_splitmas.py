import unittest
from splitmas import parse_expenses, split_expenses
class T(unittest.TestCase):
    def test_parse(self):
        self.assertEqual(len(parse_expenses("Ana paid 300k IDR, Budi paid 150k IDR, Citra paid 0 IDR")),3)
    def test_split(self):
        out=split_expenses("Ana paid 300k IDR, Budi paid 150k IDR, Citra paid 0 IDR")
        self.assertIn("Citra → Ana: IDR 150,000",out)
    def test_help(self):
        self.assertIn("Example",split_expenses("hello"))
if __name__=="__main__": unittest.main()
