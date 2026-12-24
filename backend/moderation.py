import re

BANNED_PATTERNS = [
    r"\b(violence extrême|deepfake non consenti|explosif)\b",
]

COST_PER_SECOND = {
    "mock": 0.0,
    "veo": 0.35,
    "runway": 0.25,
    "kling": 0.15,
}

def check_prompt(prompt: str) -> tuple[bool, str]:
    text = prompt.strip()
    if len(text) < 5:
        return False, "Le prompt est trop court (minimum 5 caractères)."
    if len(text) > 1000:
        return False, "Le prompt est trop long (maximum 1000 caractères)."
    for pattern in BANNED_PATTERNS:
        if re.search(pattern, text, re.IGNORECASE):
            return False, "Le prompt enfreint les règles de modération."
    return True, ""

def estimate_cost(provider: str, duration: int) -> float:
    return round(COST_PER_SECOND.get(provider, 0.25) * duration, 2)
