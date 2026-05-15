import re

from src.utils import normalize_spaces


DISCOURAGED_REPLACEMENTS = {
    r"\bproblem[aá]tic[oa]\b": "presentó una situación que requirió acompañamiento",
    r"\bagresiv[oa]\b": "presentó una conducta que requirió intervención adulta",
    r"\bmal[oa]\b": "requirió apoyo para regular su conducta",
    r"\bdesobediente\b": "presentó dificultad para seguir la indicación",
    r"\bno hizo caso\b": "presentó dificultad para seguir la indicación",
    r"\bberrinche\b": "manifestó malestar",
    r"\bpataleta\b": "manifestó malestar",
    r"\bse port[oó] mal\b": "requirió apoyo de la educadora durante la situación",
    r"\bterrible\b": "requirió acompañamiento durante la situación",
}

COLLOQUIAL_REPLACEMENTS = {
    r"\bcabro\b": "niño",
    r"\bcabra\b": "niña",
    r"\bprofe\b": "educadora",
    r"\bt[ií]a\b": "educadora",
    r"\bguagua\b": "niño/a",
    r"\bpega\b": "actividad",
}

FILLER_WORDS = [
    r"\bem+\b",
    r"\behh+\b",
    r"\beste+\b",
    r"\bo sea\b",
]


def _apply_replacements(text: str, replacements: dict[str, str]) -> str:
    result = text
    for pattern, replacement in replacements.items():
        result = re.sub(pattern, replacement, result, flags=re.IGNORECASE)
    return result


def _remove_fillers(text: str) -> str:
    result = text
    for pattern in FILLER_WORDS:
        result = re.sub(pattern, "", result, flags=re.IGNORECASE)
    return normalize_spaces(result)


def _capitalize_sentences(text: str) -> str:
    parts = re.split(r"([.!?]\s*)", text)
    rebuilt = []
    for index in range(0, len(parts), 2):
        sentence = parts[index].strip()
        punctuation = parts[index + 1] if index + 1 < len(parts) else ""
        if sentence:
            sentence = sentence[0].upper() + sentence[1:]
            rebuilt.append(sentence + punctuation)
    return normalize_spaces(" ".join(rebuilt))


def _ensure_final_period(text: str) -> str:
    if not text:
        return text
    return text if text.endswith((".", "!", "?")) else f"{text}."


def suggest_pedagogical_text(transcription: str) -> str:
    """Sugiere una redacción pedagógica sin inventar antecedentes ni diagnosticar."""
    text = normalize_spaces(transcription)
    if not text:
        return ""

    text = _remove_fillers(text)
    text = _apply_replacements(text, COLLOQUIAL_REPLACEMENTS)
    text = _apply_replacements(text, DISCOURAGED_REPLACEMENTS)
    text = _capitalize_sentences(text)

    if not re.match(r"^se observ[oó] que\b", text, flags=re.IGNORECASE):
        text = f"Se observó que {text[0].lower()}{text[1:]}"

    text = _ensure_final_period(text)
    text = normalize_spaces(text)

    return text

