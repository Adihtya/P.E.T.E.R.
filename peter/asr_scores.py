"""Word edits retain script differences, accents and Hindi vowel marks."""
from unicodedata import category, normalize


def words(text: str) -> list[str]:
    clean = normalize("NFC", text.casefold())
    return "".join(" " if category(c).startswith("P") else c for c in clean).split()


def score(reference: str, transcript: str) -> tuple[int, int]:
    expected, actual = words(reference), words(transcript)
    if not expected:
        raise ValueError("Reference needs words")
    row = list(range(len(actual) + 1))
    for i, word in enumerate(expected, 1):
        previous, row = row, [i]
        for j, token in enumerate(actual, 1):
            row.append(min(previous[j] + 1, row[-1] + 1,
                           previous[j-1] + (word != token)))
    return row[-1], len(expected)
