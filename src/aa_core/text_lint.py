"""Structural review of Spanish and English prose.

Every finding is a place worth rereading, never a quality or authorship verdict.
Quoted text, code and URLs are not reviewed.
"""

from __future__ import annotations

import re
import statistics
from bisect import bisect_right
import sys
from pathlib import Path

from . import name_check
from .schema import EXIT_IO, EXIT_USAGE, AAError

MAX_CHARS = 1_000_000
NEAR_DUPLICATE_WINDOW = 200
DIALECTS = ("rioplatense", "neutral", "peninsular", "en-us", "en-gb")

AI_PHRASES = {
    "en": (r"delv(?:e|es|ing) into", r"(?:a )?testament to", r"rich tapestry", r"in today's (?:fast-paced|ever-evolving|rapidly evolving|digital)",
           r"game[- ]changer", r"unlock(?:s|ing)? the (?:full )?potential", r"it(?:'s| is) (?:important|worth) (?:to note|noting)",
           r"elevate your", r"i hope this helps", r"great question", r"in the ever-evolving", r"navigat(?:e|ing) the complexities",
           r"seamless(?:ly)? integrat\w+", r"let's dive (?:in|into)", r"look no further"),
    "es": (r"cabe (?:destacar|señalar|resaltar)", r"es importante (?:destacar|señalar|tener en cuenta)", r"en el mundo (?:actual|de hoy)",
           r"en la era digital", r"(?:sumérgete|sumergite) en", r"un testimonio de", r"al siguiente nivel", r"espero que (?:esto )?(?:te |le )?(?:ayude|sirva de ayuda)",
           r"excelente pregunta", r"un sinfín de", r"en constante evolución", r"desbloque(?:a|á|ar) (?:el|tu) potencial", r"juega un papel (?:crucial|fundamental)"),
}
PARALLELISMS = (
    r"\bnot only\b[^.!?\n]{1,80}?\bbut\b",
    r"\b(?:it|this|that)(?:'s| is| isn't)(?: not)? (?:just|only|merely|simply)\b[^.!?\n]{1,60}?[,;:—]\s*(?:it|this|that)(?:'s| is)\b",
    r"\bno s[oó]lo\b[^.!?\n]{1,80}?\bsino\b",
    r"\bno es (?:s[oó]lo|solamente|simplemente)\b[^.!?\n]{1,60}?[,;:—]\s*(?:es|sino)\b",
)
REDUNDANT_PAIRS = (
    r"past history", r"future plans", r"end result", r"free gift", r"advance planning", r"completely (?:unique|finished)",
    r"subir (?:para )?arriba", r"bajar (?:para )?abajo", r"salir (?:para )?afuera", r"entrar (?:para )?adentro", r"planes a futuro", r"prever de antemano", r"lapso de tiempo",
)

# Only unambiguous forms: nothing that is also a noun or a first-person preterite.
VOSEO = frozenset("""vos sos tenés podés querés sabés hacés ponés decís venís salís preferís sentís necesitás pensás mirás hablás
llamás usás mandás avisás contás buscás mirá andá fijate avisame mandame contame decime pasame llamame escribime dejá contá probá
entrá usá hacé tené poné vení sumate animate acordate enterate actuás debés escribís utilizá buscá leé verificá inspeccioná confirmá generá documentá implementá desarrollá comprobá revisá""".split())
TUTEO = frozenset("""tú contigo eres tienes puedes quieres sabes haces pones dices vienes prefieres sientes necesitas piensas
avísame mándame cuéntame dime pásame llámame escríbeme fíjate súmate anímate acuérdate entérate haz""".split())
SLANG = frozenset("che boludo boluda quilombo laburo guita mina chabón pibe morfar posta mango fiaca bondi".split())

EN_US = frozenset("color colors favorite organize organization center analyze behavior neighbor gray theater catalog".split())
EN_GB = frozenset("colour colours favourite organise organisation centre analyse behaviour neighbour grey theatre catalogue harbour".split())

ES_WORDS = frozenset("el la los las de del que y en un una por para con no es se su lo pero como más vos tú si".split())
EN_WORDS = frozenset("the of and to in is it that for on with as was are be this you not but have at or we".split())
ABBREVIATIONS = ("e.g.", "i.e.", "etc.", "mr.", "mrs.", "ms.", "dr.", "vs.", "sr.", "sra.", "srta.", "dra.", "ej.", "p.", "ee.", "uu.", "st.", "no.")

MASKS = (
    re.compile(r"(?ms)^[ \t]*(`{3,}|~{3,}).*?(?:^[ \t]*\1[^\n]*$|\Z)"),
    re.compile(r"`[^`\n]*`"),
    re.compile(r"</?[A-Za-z!][^<>\n]*>"),
    re.compile(r"https?://\S+|www\.\S+"),
    re.compile(r"\"[^\"\n]*\"|“[^“”\n]*”|«[^«»\n]*»"),
    re.compile(r"(?m)^[ \t]*>.*$"),
)
TOKEN = re.compile(r"\S+")
EMAIL = re.compile(r"[^@\s]+@(?:[\w-]+\.)+\w+")
MAX_EMAIL = 254
WORD = re.compile(r"[^\W\d_]+(?:['’][^\W\d_]+)?")
SENTENCE = re.compile(r"[^.!?…\n]+(?:\n(?![^\S\n]*\n)[^.!?…\n]+)*[.!?…]*")
STRUCTURAL_LINE = re.compile(r"(?m)^[ \t]*(?:#{1,6}\s|[-*+]\s|\d+[.)]\s|\|).*$")
ITEM = r"(?:[^\W\d_]+ ){0,2}[^\W\d_]+"
TRIAD = re.compile(rf"\b{ITEM}, {ITEM},? (?:and|or|y|e|o|u) [^\W\d_]+\b")


def _blank(match: re.Match) -> str:
    return re.sub(r"[^\n]", " ", match.group())


def _blank_email(match: re.Match) -> str:
    token = match.group()
    if len(token) <= MAX_EMAIL and "@" in token and EMAIL.search(token):
        return " " * len(token)
    return token


def _mask(text: str) -> str:
    for pattern in MASKS:
        text = pattern.sub(_blank, text)
    text = TOKEN.sub(_blank_email, text)
    return text.replace("’", "'")


def detect_language(text: str) -> str:
    words = [w.casefold() for w in WORD.findall(text)]
    es = sum(w in ES_WORDS for w in words)
    en = sum(w in EN_WORDS for w in words)
    if es == en:
        return "unknown"
    return "es" if es > en else "en"


def _sentences(masked: str) -> list[tuple[int, str, list[str]]]:
    """(offset, sentence, words) for running prose; headings, lists and tables are skipped."""
    prose = STRUCTURAL_LINE.sub(_blank, masked)
    for abbreviation in ABBREVIATIONS:
        prose = re.sub(rf"(?i)\b{re.escape(abbreviation)}", lambda m: m.group().replace(".", " "), prose)
    prose = re.sub(r"(?<=\d)\.(?=\d)", " ", prose)
    result = []
    for match in SENTENCE.finditer(prose):
        chunk = match.group()
        words = [w.casefold() for w in WORD.findall(chunk)]
        if words:
            start = match.start() + len(chunk) - len(chunk.lstrip())
            result.append((start, chunk.strip(), words))
    return result


def lint(text: str, *, lang: str | None = None, dialect: str | None = None) -> dict:
    """Return review findings with 1-based line and column."""
    if dialect and dialect not in DIALECTS:
        raise AAError(f"unknown dialect {dialect!r}; choose from {', '.join(DIALECTS)}", EXIT_USAGE)
    if lang not in (None, "es", "en"):
        raise AAError("lang must be 'es' or 'en'", EXIT_USAGE)
    if len(text) > MAX_CHARS:
        raise AAError(f"text longer than {MAX_CHARS} characters", EXIT_USAGE)
    text = text.lstrip("\ufeff").replace("\r\n", "\n")
    masked = _mask(text)
    language = lang or detect_language(masked)
    findings: list[dict] = []

    line_starts = [0] + [m.end() for m in re.finditer("\n", text)]

    def add(rule: str, start: int, end: int, message: str) -> None:
        line = bisect_right(line_starts, start)
        findings.append({
            "rule": rule, "severity": "review", "line": line,
            "column": start - line_starts[line - 1] + 1, "excerpt": " ".join(text[start:end].split())[:120],
            "message": message,
        })

    languages = (language,) if language in AI_PHRASES else tuple(AI_PHRASES)
    for code in languages:
        for phrase in AI_PHRASES[code]:
            for m in re.finditer(rf"(?i)\b(?:{phrase})\b", masked):
                add("ai_phrase", m.start(), m.end(), "stock phrase common in generated prose; say the concrete thing")
    for pattern in PARALLELISMS:
        for m in re.finditer(pattern, masked, re.IGNORECASE):
            add("negative_parallelism", m.start(), m.end(), "'not only X but Y' frame; consider stating Y directly")
    for pattern in REDUNDANT_PAIRS:
        for m in re.finditer(rf"(?i)\b(?:{pattern})\b", masked):
            add("redundant_pair", m.start(), m.end(), "one word may already carry the meaning")

    sentences = _sentences(masked)
    lengths = [len(words) for _, _, words in sentences]

    triads = list(TRIAD.finditer(STRUCTURAL_LINE.sub(_blank, masked)))
    if len(triads) >= 3 and len(triads) >= 0.25 * len(sentences):
        for m in triads:
            add("triad_density", m.start(), m.end(), f"one of {len(triads)} three-item series in {len(sentences)} sentences")

    variation = None
    if len(lengths) >= 2:
        variation = round(statistics.pstdev(lengths) / statistics.fmean(lengths), 3)
    if len(lengths) >= 8 and variation < 0.2:
        start = sentences[0][0]
        add("low_cadence_variance", start, start + len(sentences[0][1]),
            f"{len(lengths)} sentences of very similar length (variation {variation})")

    for i in range(2, len(sentences)):
        openers = {sentences[j][2][0] for j in (i - 2, i - 1, i)}
        if len(openers) == 1 and (i == 2 or sentences[i - 3][2][0] not in openers):
            start = sentences[i - 2][0]
            add("repeated_opener", start, start + len(sentences[i - 2][1]), "three or more sentences in a row start with the same word")

    seen: list[set[str]] = []
    for start, sentence, words in sentences:
        current = set(words)
        if len(words) >= 6:
            if any(len(current & old) / len(current | old) >= 0.85 for old in seen[-NEAR_DUPLICATE_WINDOW:]):
                add("near_duplicate_sentence", start, start + len(sentence), "repeats an earlier sentence")
            seen.append(current)

    _dialect(masked, language, dialect, add)

    findings.sort(key=lambda f: (f["line"], f["column"], f["rule"]))
    return {
        "language": language,
        "dialect": dialect,
        "findings": findings,
        "stats": {"sentences": len(sentences), "words": sum(lengths), "length_variation": variation},
        "note": "Review signals only; they do not measure quality or authorship.",
    }


def _dialect(masked: str, language: str, dialect: str | None, add) -> None:
    # SOS in capitals is the distress signal, not the verb.
    tokens = [(m, m.group().casefold()) for m in WORD.finditer(masked) if m.group() != "SOS"]
    if language != "en" and not (dialect or "").startswith("en-"):
        voseo = [m for m, w in tokens if w in VOSEO]
        tuteo = [m for m, w in tokens if w in TUTEO]
        odd: list = []
        if dialect == "rioplatense":
            odd, message = tuteo, "tuteo form in rioplatense text; use the voseo form if addressing the same reader"
        elif dialect in ("neutral", "peninsular"):
            odd, message = voseo, f"voseo form in {dialect} text"
        elif voseo and tuteo:
            odd = tuteo if len(tuteo) <= len(voseo) else voseo
            message = "text mixes voseo and tuteo; this is the minority form"
        for m in odd:
            add("dialect_mixing", m.start(), m.end(), message)
        if dialect == "rioplatense":
            slang = [(m, w) for m, w in tokens if w in SLANG]
            if len({w for _, w in slang}) >= 3 and len(slang) * 25 >= len(tokens):
                add("slang_density", slang[0][0].start(), slang[0][0].end(),
                    "dense lunfardo can read as caricature; voseo alone already marks the dialect")
    if language != "es" and (dialect or "").startswith("en-") or language == "en":
        us = [m for m, w in tokens if w in EN_US]
        gb = [m for m, w in tokens if w in EN_GB]
        if dialect == "en-us":
            odd, message = gb, "British spelling in en-us text"
        elif dialect == "en-gb":
            odd, message = us, "American spelling in en-gb text"
        elif us and gb:
            odd, message = (us if len(us) <= len(gb) else gb), "text mixes American and British spelling"
        else:
            return
        for m in odd:
            add("dialect_mixing", m.start(), m.end(), message)


def _handle(args) -> dict:
    try:
        if args.file == "-":
            raw = sys.stdin.buffer.read()
        else:
            path = Path(args.file)
            if path.stat().st_size > 4 * MAX_CHARS:
                raise AAError("file too large", EXIT_USAGE)
            raw = path.read_bytes()
        text = raw.decode("utf-8-sig")
    except (OSError, UnicodeError) as exc:
        raise AAError(f"cannot read UTF-8 text: {exc}", EXIT_IO) from exc
    return lint(text, lang=args.lang, dialect=args.dialect)


def register(subparsers, common) -> None:
    parser = subparsers.add_parser("lint", help="review text or names")
    lint_subparsers = parser.add_subparsers(dest="lint_command", required=True)
    text = lint_subparsers.add_parser("text", parents=[common], help="review a UTF-8 document")
    text.add_argument("file", help="path, or - for stdin")
    text.add_argument("--lang", choices=("es", "en"))
    text.add_argument("--dialect", choices=DIALECTS)
    text.set_defaults(handler=_handle)
    name_check.register_lint(lint_subparsers, common)
