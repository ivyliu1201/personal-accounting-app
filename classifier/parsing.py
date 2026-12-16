import re


def clean_transaction_text(text):
    return re.sub(r"^[\s,，、;；/]+|[\s,，、;；/]+$", "", text).strip()


def parse_amount(value):
    amount = float(value)

    if amount.is_integer():
        return int(amount)

    return amount


def parse_transaction_segments(text):
    normalized_text = re.sub(r"\s+", " ", str(text).strip())
    matches = list(re.finditer(r"(?P<description>.*?)(?P<amount>\d+(?:\.\d+)?)(?:\s*元)?", normalized_text))
    items = []
    last_match_end = 0

    for match in matches:
        description = clean_transaction_text(match.group("description"))
        last_match_end = match.end()

        if not description:
            continue

        amount = parse_amount(match.group("amount"))
        items.append({
            "text": description,
            "sourceText": f"{description}{amount}",
            "amount": amount,
        })

    trailing_text = clean_transaction_text(normalized_text[last_match_end:])
    unparsed_items = [trailing_text] if trailing_text else []

    return items, unparsed_items
