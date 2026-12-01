"""Phone number formatting helper (no Django imports so it is easy to test)."""
import re


def format_phone(raw_phone, country_code="+263"):
    """Return an international number such as +263771234567, or None.

    Accepts local numbers (0771234567, 771234567), numbers already in
    international form (+263 77 123 4567, 00263771234567) and numbers typed
    with the country code but no '+' (263771234567).
    """
    if not raw_phone:
        return None
    country_code = (country_code or "+263").strip()
    if not country_code.startswith("+"):
        country_code = "+" + country_code
    cc_digits = country_code[1:]

    text = str(raw_phone).strip()
    digits = re.sub(r"\D", "", text)
    if not digits:
        return None

    if text.startswith("+"):
        return "+" + digits
    if digits.startswith("00"):
        return "+" + digits[2:]
    if digits.startswith("0"):
        return country_code + digits[1:]
    if digits.startswith(cc_digits) and len(digits) >= len(cc_digits) + 9:
        return "+" + digits
    return country_code + digits
