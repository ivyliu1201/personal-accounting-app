import re


# 須與 Worker 的 parseTransactionDateFromText 一致。
EXPLICIT_DATE_PATTERN = r"(?:[0-9]{4}[-/])?[0-9]{1,2}[-/][0-9]{1,2}"
DATE_OR_AMOUNT = re.compile(EXPLICIT_DATE_PATTERN + r"|(?P<amount>\d+(?:\.\d+)?)(?:\s*元)?")


def clean_transaction_text(text):
    return re.sub(r"^[\s,，、;；/]+|[\s,，、;；/]+$", "", text).strip()


def parse_amount(value):
    amount = float(value)

    if amount.is_integer():
        return int(amount)

    return amount


def parse_transaction_segments(text):
    normalized_text = re.sub(r"\s+", " ", str(text).strip())
    items = []
    segment_start = 0

    for match in DATE_OR_AMOUNT.finditer(normalized_text):
        if match.group("amount") is None:
            continue

        description = clean_transaction_text(normalized_text[segment_start:match.start()])
        segment_start = match.end()
        if not description:
            continue

        amount = parse_amount(match.group("amount"))
        item_text = re.sub(EXPLICIT_DATE_PATTERN, "", description)
        separator = " " if description[-1].isdigit() else ""
        items.append({
            "text": clean_transaction_text(re.sub(r"\s+", " ", item_text)),
            "sourceText": f"{description}{separator}{amount}",
            "amount": amount,
        })

    trailing_text = clean_transaction_text(normalized_text[segment_start:])
    unparsed_items = [trailing_text] if trailing_text else []

    return items, unparsed_items
