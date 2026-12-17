import unittest
from decimal import Decimal
from unittest.mock import patch
import splitmas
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

class TestV4(unittest.TestCase):
    def test_tidak_bayar_counts_as_zero_payer(self):
        out = split_expenses("Ana bayar Rp300.000, Budi bayar Rp150.000, Citra tidak bayar")
        self.assertIn("across 3 people", out)
        self.assertIn("Citra → Ana: IDR 150,000", out)
    def test_tip_word_first(self):
        out = split_expenses("Ana paid 300k IDR, Budi paid 0 IDR, tip 10%")
        self.assertIn("330,000", out)
    def test_zero_without_currency_keeps_group_currency(self):
        out = split_expenses("Ana paid $40, Budi paid $20, Citra paid 0")
        self.assertIn("USD 60.00", out)
        self.assertNotIn("IDR", out)


class TestBreakdown(unittest.TestCase):
    def test_breakdown_shows_each_expense(self):
        out = split_expenses("Ana paid 300k IDR, Budi paid 150k IDR, Citra paid 0 IDR")
        self.assertIn("**Breakdown:**", out)
        self.assertIn("- Ana: IDR 300,000", out)
        self.assertIn("- Citra: IDR 0", out)


class TestSettleCurrency(unittest.TestCase):
    def test_settle_in_usd(self):
        out = split_expenses("Ana paid 300k IDR, Budi paid 0 IDR, settle in USD")
        self.assertIn("split USD", out)
        self.assertIn("Budi → Ana: USD", out)
    def test_copy_includes_breakdown(self):
        out = split_expenses("Ana paid 300k IDR, Budi paid 150k IDR, Citra paid 0 IDR")
        copy_block = out.split("**Copy for WhatsApp:**")[1]
        self.assertIn("Ana: IDR 300,000", copy_block)
        self.assertIn("Citra → Ana: IDR 150,000", copy_block)


class TestWeightedShares(unittest.TestCase):
    def test_two_shares(self):
        out = split_expenses("Ana (2 shares) paid 300k IDR, Budi paid 0 IDR, Citra paid 0 IDR")
        self.assertIn("per share, weighted", out)
        self.assertIn("Budi → Ana: IDR 75,000", out)
        self.assertIn("Citra → Ana: IDR 75,000", out)


class TestV8Hardening(unittest.TestCase):
    def test_same_person_two_currencies_both_counted(self):
        entries = parse_expenses("Ana paid $20, Ana paid 300k IDR, Budi paid 0 IDR")
        self.assertEqual(len(entries), 3)
        with patch.object(splitmas, "fx_rate", return_value=Decimal(16000)):
            out = split_expenses("Ana paid $20, Ana paid 300k IDR, Budi paid 0 IDR")
        # 20*16000 + 300k = 620k across 2 people; Budi owes half.
        self.assertIn("IDR 620,000 across 2 people", out)
        self.assertIn("Budi → Ana: IDR 310,000", out)
        self.assertIn("- Ana: USD 20.00 → IDR 320,000", out)
        self.assertIn("- Ana: IDR 300,000", out)

    def test_tip_line_in_breakdown_reconciles(self):
        out = split_expenses("Ana paid 300k IDR, Budi paid 0 IDR, plus 10% tip")
        self.assertIn("- Tip/tax (10%): IDR 30,000", out)
        copy_block = out.split("**Copy for WhatsApp:**")[1]
        self.assertIn("Tip/tax (10%): IDR 30,000", copy_block)

    def test_ten_shares_label_not_scientific(self):
        out = split_expenses("Ana (10 shares) paid 300k IDR, Budi paid 0 IDR")
        self.assertIn("(10 shares)", out)
        self.assertNotIn("1E+1", out)


class TestShareLink(unittest.TestCase):
    def test_share_link_roundtrip(self):
        from splitmas import share_link
        import urllib.parse
        text = "Ana paid 20 USD, Budi paid 300k IDR, Citra paid 0"
        link = share_link(text)
        self.assertTrue(link.startswith("https://yveltal100.github.io/splitmas/?s="))
        self.assertEqual(urllib.parse.unquote(link.split("?s=",1)[1]), text)

    def test_result_contains_share_link(self):
        out = split_expenses("Ana paid 300k IDR, Budi paid 150k IDR, Citra paid 0 IDR")
        self.assertIn("**Share this split:** https://yveltal100.github.io/splitmas/?s=", out)
        self.assertIn("Ana%20paid%20300k%20IDR", out)

    def test_among_contains_share_link(self):
        out = split_expenses("split 450k IDR among Ana, Budi, Citra")
        self.assertIn("**Share this split:**", out)
