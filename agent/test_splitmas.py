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

class TestTip(unittest.TestCase):
    def test_tip(self):
        out = split_expenses("Ana paid 300k IDR, Budi paid 0 IDR, plus 10% tip")
        self.assertIn("330,000", out)
        self.assertIn("Budi → Ana: IDR 165,000", out)

class TestAmong(unittest.TestCase):
    def test_among(self):
        out = split_expenses("split 450k IDR among Ana, Budi, Citra")
        self.assertIn("150,000 each", out)
