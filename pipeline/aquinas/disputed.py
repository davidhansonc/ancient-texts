"""The disputed questions, volumes 13-15, article by article; the number of articles in each question is known beforehand."""
from summa import books, read

ARTICLES = {
    "de-potentia": [7, 6, 19, 2, 10, 10, 11, 4, 9, 5],
    "de-malo": [5, 12, 15, 8, 5, 1, 12, 4, 3, 3, 4, 5, 4, 4, 4, 12],
    "spiritual-creatures": [11],
    "question-on-the-soul": [21],
    "union-of-the-word": [5],
    "virtues-in-general": [13],
    "charity": [13],
    "fraternal-correction": [2],
    "hope": [4],
    "cardinal-virtues": [4],
    "de-veritate": [12, 15, 8, 8, 10, 6, 8, 17, 7, 13, 4, 14, 5, 12, 5, 3, 5, 8, 2, 6, 6, 15, 8, 15, 7, 10, 7, 9, 8],
}


def works(volumes, log=print):
    """{key: [Book]} from the paths of volumes 13-15."""
    want = []
    for key, counts in ARTICLES.items():
        for q, n in enumerate(counts, 1):
            want.append(("q", q, key, q))
            want += [("a", a, key, q) for a in range(1, n + 1)]
    found = {}
    truth = [w for w in want if w[2] == "de-veritate" and w[3] >= 11]
    for path, wanted in zip(volumes, (want, want, truth)):
        for k, v in read(path, wanted, log).items():
            if k not in found or len("".join(v[1])) > len("".join(found[k][1])):
                found[k] = v
    out = {}
    for b in books(found, want, dict.fromkeys(ARTICLES, "")):
        key, q = b.ref.rsplit(".", 1)
        b.ref = q
        out.setdefault(key, []).append(b)
    return out
