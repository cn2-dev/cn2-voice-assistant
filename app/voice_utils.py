import re


def normalize_phone(phone: str | None) -> str:
    """Normalize a phone number by stripping spaces, dashes, and parentheses."""
    if not phone:
        return ""
    return re.sub(r"[\s\-\(\)]", "", phone.strip())


def is_admin_caller(caller_number: str | None, admin_number: str | None) -> bool:
    """Return True only if both numbers are non-empty and match after normalization."""
    norm_caller = normalize_phone(caller_number)
    norm_admin = normalize_phone(admin_number)
    if not norm_caller or not norm_admin:
        return False
    return norm_caller == norm_admin


def sanitize_for_voice(text: str) -> str:
    """Strip markdown, bullets, and symbols so output sounds natural when spoken."""
    if not text:
        return ""
    cleaned = text
    # Remove markdown links [label](url) -> label
    cleaned = re.sub(r"\[([^\]]+)\]\([^)]+\)", r"\1", cleaned)
    # Remove bold/italic/code markers
    cleaned = re.sub(r"[*_`~#]+", "", cleaned)
    # Remove leading bullet points on lines
    cleaned = re.sub(r"(?m)^\s*[-•+]\s+", "", cleaned)
    # Collapse multiple whitespace/newlines into single spaces
    cleaned = re.sub(r"\s+", " ", cleaned).strip()
    return cleaned
