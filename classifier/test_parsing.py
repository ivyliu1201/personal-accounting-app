import unittest

from parsing import parse_transaction_segments


class ParsingTests(unittest.TestCase):
    def test_split_multiple_amount_items(self):
        items, unparsed = parse_transaction_segments("早餐吃100 搭高鐵1200 跟朋友聚會花1000")

        self.assertEqual(len(items), 3)
        self.assertEqual(items[0], {"text": "早餐吃", "sourceText": "早餐吃100", "amount": 100})
        self.assertEqual(items[1], {"text": "搭高鐵", "sourceText": "搭高鐵1200", "amount": 1200})
        self.assertEqual(items[2], {"text": "跟朋友聚會花", "sourceText": "跟朋友聚會花1000", "amount": 1000})
        self.assertEqual(unparsed, [])

    def test_decimal_amounts_separators_and_trailing_text(self):
        items, unparsed = parse_transaction_segments(" 咖啡 45.50 元，\n公車20.0；沒有  金額 ")

        self.assertEqual(items, [
            {"text": "咖啡", "sourceText": "咖啡45.5", "amount": 45.5},
            {"text": "公車", "sourceText": "公車20", "amount": 20},
        ])
        self.assertIsInstance(items[1]["amount"], int)
        self.assertEqual(unparsed, ["沒有 金額"])

    def test_text_without_amount(self):
        self.assertEqual(parse_transaction_segments("午餐"), ([], ["午餐"]))
