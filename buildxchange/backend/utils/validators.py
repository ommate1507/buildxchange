import re


def validate_phone(phone: str) -> bool:
    """Accept +91XXXXXXXXXX or 10-digit Indian mobile."""
    cleaned = re.sub(r"[\s\-()]", "", phone)
    return bool(re.match(r"^(\+91)?[6-9]\d{9}$", cleaned))


def validate_gst(gst: str) -> bool:
    """Basic GST format: 2 digits + 10 chars PAN + 1 digit + Z + check digit."""
    return bool(re.match(r"^\d{2}[A-Z]{5}\d{4}[A-Z]{1}\d{1}Z\w{1}$", gst.upper()))


def validate_pincode(pin: str) -> bool:
    return bool(re.match(r"^[1-9]\d{5}$", pin))


def validate_vehicle_number(number: str) -> bool:
    """Indian vehicle registration format: MH12 AB 1234."""
    cleaned = number.upper().replace(" ", "")
    return bool(re.match(r"^[A-Z]{2}\d{1,2}[A-Z]{1,3}\d{4}$", cleaned))
