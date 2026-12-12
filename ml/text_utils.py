"""Text cleaning shared by training and inference (they MUST use the same function)."""
import re


def clean_text(text: str) -> str:
    """Lower-case, drop URLs, keep letters/digits and the symbols that matter for scams (₹ @ .)."""
    text = (text or "").lower()
    text = re.sub(r"http\S+|www\S+", " ", text)
    # normalise phone numbers so they become a single token the model can learn from
    text = re.sub(r"\+?\d[\d\-\s]{8,}\d", " phonenumber ", text)
    text = re.sub(r"rs\.?\s?(?=\d)|inr\s?(?=\d)", "₹", text)
    text = re.sub(r"[^a-z0-9\s₹@.]", " ", text)
    return re.sub(r"\s+", " ", text).strip()
