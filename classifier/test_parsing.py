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

    def test_explicit_date_belongs_only_to_the_following_item(self):
        items, unparsed = parse_transaction_segments(
            "前天吃漢堡100,12/1跟朋友去唱歌花400，但拿到媽媽給的零用錢1000"
        )

        self.assertEqual(items, [
            {"text": "前天吃漢堡", "sourceText": "前天吃漢堡100", "amount": 100},
            {"text": "跟朋友去唱歌花", "sourceText": "12/1跟朋友去唱歌花400", "amount": 400},
            {"text": "但拿到媽媽給的零用錢", "sourceText": "但拿到媽媽給的零用錢1000", "amount": 1000},
        ])
        self.assertEqual(unparsed, [])

    def test_relative_and_explicit_dates(self):
        items, unparsed = parse_transaction_segments("昨天早餐100 6/18 捷運30")

        self.assertEqual(items, [
            {"text": "昨天早餐", "sourceText": "昨天早餐100", "amount": 100},
            {"text": "捷運", "sourceText": "6/18 捷運30", "amount": 30},
        ])
        self.assertEqual(unparsed, [])

    def test_date_with_year_after_amount(self):
        items, unparsed = parse_transaction_segments("午餐120 2026/12/1 晚餐200")

        self.assertEqual(items, [
            {"text": "午餐", "sourceText": "午餐120", "amount": 120},
            {"text": "晚餐", "sourceText": "2026/12/1 晚餐200", "amount": 200},
        ])
        self.assertEqual(unparsed, [])

    def test_hyphenated_date_is_not_an_amount(self):
        items, unparsed = parse_transaction_segments("12-1 唱歌 400")

        self.assertEqual(items, [{"text": "唱歌", "sourceText": "12-1 唱歌400", "amount": 400}])
        self.assertEqual(unparsed, [])

    def test_date_in_the_middle_of_description(self):
        items, unparsed = parse_transaction_segments("搭 2026-12-1 捷運30")

        self.assertEqual(items, [{"text": "搭 捷運", "sourceText": "搭 2026-12-1 捷運30", "amount": 30}])
        self.assertEqual(unparsed, [])

    def test_trailing_date_without_amount(self):
        items, unparsed = parse_transaction_segments("午餐100 12/1")

        self.assertEqual(items, [{"text": "午餐", "sourceText": "午餐100", "amount": 100}])
        self.assertEqual(unparsed, ["12/1"])

    def test_date_and_amount_without_item_text(self):
        items, unparsed = parse_transaction_segments("12/1 100")

        self.assertEqual(items, [{"text": "", "sourceText": "12/1 100", "amount": 100}])
        self.assertEqual(unparsed, [])

    def test_date_at_end_of_description_stays_separate_from_amount(self):
        items, unparsed = parse_transaction_segments("午餐 12/1 100")

        self.assertEqual(items, [{"text": "午餐", "sourceText": "午餐 12/1 100", "amount": 100}])
        self.assertEqual(unparsed, [])
