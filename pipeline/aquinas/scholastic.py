"""An article of the schools in its members: arguments, what is said on the other side, the answer and the replies."""
import difflib
import re

ORDINALS = ["prim", "secund", "terti", "quart", "quint", "sext", "septim", "octav", "non", "decim", "undecim", "duodecim"]


def ordinal(s):
    """2 for "secundum", 13 for "decimumtertium" or "decimum tertium"."""
    s = s.lower().replace(" ", "")
    if m := re.match(r"(\d+)", s):
        return int(m[1])
    for i, o in enumerate(ORDINALS, 1):
        if o != "decim" and re.fullmatch(o + "(um|o|a|us|am)", s):
            return i
    near = difflib.get_close_matches(s, [o + "um" for o in ORDINALS], 1, .72)
    if near:
        return ORDINALS.index(near[0][:-2]) + 1
    if m := re.match(r"(vigesim|vices+im|decim)(?:um|o|us|a)?(.*)", s):
        rest = ordinal(m[2]) if m[2] else 0
        return (10 if m[1] == "decim" else 20) + (rest or 0) if rest is not None else None
    return None


ORDINAL = r"((?:decim|vigesim|vices+im)\w{1,2} ?\w+um|\w+um)"


def members(article, paragraphs):
    """[(ref, text)] of an article: "2 arg. 1", "2 s. c.", "2 co.", "2 ad 1".

    Further questions raised within it ("Ulterius quæritur") and the answers to them ("Solutio II") are "2.2 arg. 1", "2.2 co.".
    """
    out, stage, n, asked, sub = [], "arg", 0, 1, 1
    for p in (x for p in paragraphs for x in re.split(r"(?<=[a-z.»?]) (?=(?:[\dSIl]{1,2}[.,] ?)?Præterea, [A-Z])", p)):
        p = re.sub(r"^[^\w«(]+", "", p)
        p = re.sub(r"^S\w{4,8}[oO]? ?([IVl1]{0,3})\W{1,3}[—–-]+ ?", lambda m: f"Solutio{' ' if m[1] else ''}{m[1].replace('l', 'I').replace('1', 'I')}. — ", p)
        if re.match(r"QU\S+ULA\b", p) or not re.search(r"[a-z]{2}", p):
            continue
        if stage in ("arg", "sc") and out and re.match(r"(?:[\dSIl]{1,2}[.,] ?)?Ulterius\b", p):
            asked += 1
            stage, sub, n = "arg", asked, 0
        elif stage in ("co", "ad") and asked > 1 and (m := re.match(r"S\w{4,7}[oO] ([IVl1]{1,4})\W{0,3} ?—", p)):
            sub, stage, n = min(asked, sub + 1), "sc", 0
        if stage == "arg" and n and (m := re.match(r"(Sed )?[Cc]ontra(rium)?\b|Sed in contrar", p)):
            stage, ref = "sc", "s. c."
        elif stage in ("arg", "sc") and re.match(r"S\w{4,8}[oO]? ?[IVl1]{0,3}\W{1,3}[—–-]|(Respond?eo|Responsio|Solutio)\b|\w{7,9}\W? dicen", p):
            if stage != "co" and asked > 1 and not any(".1 co." in r or r == "co." for r, _ in out):
                sub = 1
            stage, ref = "co", "co."
        elif stage == "arg" and n and re.match(r"[\dISl]{1,3}[.,]? ?[A-ZÆ«]|Pr[æe]\w?terea|Item, ", p):
            n += 1
            p = re.sub(r"^(?:\d{1,3}[.,]?|[ISl]{1,3}[.,]) ?", "", p)
            ref = f"arg. {n}"
        elif stage == "arg" and not n:
            n = 1
            p = re.sub(r"(?<=[a-z]\.) [\dIl]{1,3}[.,]? ?(?=V)", " ", p)
            ref = "arg. 1"
        elif stage in ("sc", "co", "ad") and (m := re.match(rf"(?:\w?d|A) {ORDINAL}\b.{{0,40}}?(?:dic|quod|patet|solut|respon|conced)|(?:Et )?(?:[Pp]er|[Ee]x) \w+ patet \w+ ad {ORDINAL}", p)) and (at := ordinal(m[1] or m[2])):
            if stage != "ad":
                stage, n = "ad", 0
            n = max(n + 1, at) if at <= n + 3 else n + 1
            ref = f"ad {n}"
        elif not out:
            ref = "arg. 1"
        else:
            ref = re.sub(r"^\.\d+ ", "", out[-1][0])
        out.append((ref if ref[0].isdigit() or sub == 1 else f".{sub} {ref}", p))
    return [(f"{article}{'' if ref[0] == '.' else ' '}{ref}", p) for ref, p in out]
