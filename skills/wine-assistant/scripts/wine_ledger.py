#!/usr/bin/env python3
"""Wine notes kept in plain Markdown: tasting ledger, home cellar, suggestion history.

    wine_ledger.py init
    wine_ledger.py show taste|cellar
    wine_ledger.py add --wine W --colour Red|White|Rose --rating N
                   [--producer P] [--grape G] [--note T] [--date YYYY-MM-DD] [--allow-similar] [--dry-run]
    wine_ledger.py retaste --wine W --rating N [--producer P] [--grape G] [--note T] [--date D] [--dry-run]
    wine_ledger.py correct --wine W --rating N [--producer P] [--note T] [--date D] [--dry-run]
    wine_ledger.py note --wine W --note T [--producer P] [--date D] [--dry-run]
    wine_ledger.py check
    wine_ledger.py suggest-save --json '{"menu": "...", "suggestions": [{"wine": "..."}]}'
    wine_ledger.py suggest-rate N [--comment T]
    wine_ledger.py suggest-recent

The folder is $WINE_NOTES_DIR, else ~/wine-notes; no option changes it. Only taste-profile.md, home-cellar.md,
suggestions.jsonl and backups/ inside that folder are written. No network access.

Exit codes: 0 ok, also when a write was saved and the check after it found problems ·
1 the command check found problems · 2 invalid value · 3 duplicate or ambiguous ·
4 file refused · 5 not found · 6 unexpected file structure
"""

import argparse
import difflib
import json
import os
import re
import sys
import tempfile
import unicodedata
from collections import Counter
from datetime import datetime
from decimal import Decimal, InvalidOperation
from pathlib import Path

TASTE, CELLAR, HISTORY = "taste-profile.md", "home-cellar.md", "suggestions.jsonl"
TEMPLATES = Path(__file__).resolve().parent.parent / "templates"

LEDGER_HEADING = "## Tasting ledger"
COLOURS = ("Red", "White", "Rose")
COLUMNS = ("grape", "producer", "wine", "rating", "label", "date", "source", "note")


class LedgerError(Exception):
    def __init__(self, code, message):
        super().__init__(message)
        self.code = code


# ---------------------------------------------------------------- ratings and dates

def parse_rating(text) -> Decimal:
    try:
        d = Decimal(str(text).strip().replace(",", "."))
    except InvalidOperation:
        raise LedgerError(2, f"rating is not a number: {text!r}")
    if not d.is_finite() or not Decimal("1.0") <= d <= Decimal("5.0"):
        raise LedgerError(2, f"rating must be between 1.0 and 5.0: {text!r}")
    if d != d.quantize(Decimal("0.1")):
        raise LedgerError(2, f"rating takes at most one decimal: {text!r}")
    return d.quantize(Decimal("0.1"))


def label(d: Decimal) -> str:
    if d >= Decimal("3.6"):
        return "Loved"
    if d >= Decimal("3.1"):
        return "Liked"
    return "Disliked"


def check_date(text, today: str):
    """Empty and 'unknown' pass; anything else must be a real YYYY-MM-DD that is not in the future."""
    if not text or text == "unknown":
        return
    try:
        valid = datetime.strptime(text, "%Y-%m-%d").strftime("%Y-%m-%d") == text
    except ValueError:
        valid = False
    if not valid or text > today:
        raise LedgerError(2, f"date must be YYYY-MM-DD and not in the future: {text!r}")


# ---------------------------------------------------------------- table cells and names

def write_row(cells) -> str:
    def cell(x):
        x = str(x).replace("\r\n", "\n").replace("\r", "\n")
        return x.replace("\\", "\\\\").replace("|", "\\|").replace("\n", "<br>").strip()
    return "| " + " | ".join(cell(c) for c in cells) + " |"


def split_row(line: str) -> list:
    """Split a table row; understands escaped pipes and backslashes."""
    s = line.strip()
    if s.startswith("|"):
        s = s[1:]
    if s.endswith("|") and not s.endswith("\\|"):
        s = s[:-1]
    cells, cur, i = [], [], 0
    while i < len(s):
        if s[i] == "\\" and i + 1 < len(s):
            cur.append(s[i + 1])
            i += 2
            continue
        if s[i] == "|":
            cells.append("".join(cur).strip())
            cur = []
        else:
            cur.append(s[i])
        i += 1
    cells.append("".join(cur).strip())
    return cells


def key(text) -> str:
    """Same name regardless of case, dash style, apostrophe style and spacing."""
    s = unicodedata.normalize("NFC", str(text)).casefold()
    s = re.sub("[\u2010-\u2015\u2212-]", "-", s)
    s = re.sub("[\u2018\u2019\u02bc`\u00b4']", "'", s)
    s = re.sub(r"\s*-\s*", "-", s)
    return re.sub(r"\s+", " ", s).strip()


# Words that do not tell two wines apart. Colour words are left out on purpose.
GENERIC = {"domaine", "chateau", "maison", "weingut", "winzer", "tenuta", "cantina", "bodega", "bodegas", "azienda",
           "agricola", "estate", "winery", "wine", "vin", "vino", "wein", "de", "du", "des", "la", "le", "les", "di",
           "del", "della", "der", "die", "das", "the", "et", "and", "und", "e", "y", "unknown"}


def words(text) -> set:
    s = str(text).casefold().replace("ı", "i").replace("ß", "ss").replace("ø", "o").replace("æ", "ae")
    s = "".join(c for c in unicodedata.normalize("NFKD", s) if not unicodedata.combining(c))
    found = set(re.findall(r"[a-z0-9]+", s))
    return (found - GENERIC) or found


def one_letter_apart(a, b) -> bool:
    if a == b:
        return True
    if min(len(a), len(b)) < 5 or abs(len(a) - len(b)) > 1 or a.isdigit() or b.isdigit():
        return False
    if len(a) > len(b):
        a, b = b, a
    i = 0
    while i < len(a) and a[i] == b[i]:
        i += 1
    return a[i + 1:] == b[i + 1:] if len(a) == len(b) else a[i:] == b[i + 1:]


def years(ws) -> set:
    return {w for w in ws if re.fullmatch(r"(19|20)\d\d", w)}


def no_producer(name) -> bool:
    return not name or key(name) == "unknown"


def similar_rows(ledger, colour, producer, wine) -> list:
    """Rows of one colour that may be the same wine under another spelling or without its producer."""
    out = []
    for r in ledger[colour]:
        bare = no_producer(producer) or no_producer(r["producer"])
        new = words(wine if bare else f"{producer} {wine}")
        old = words(r["wine"] if bare else f"{r['producer']} {r['wine']}")
        if years(new) and years(old) and years(new) != years(old):
            continue
        n, o = new - years(new), old - years(old)
        common = sum(1 for w in n if any(one_letter_apart(w, x) for x in o))
        if n and o and common / (len(n) + len(o) - common) >= 0.75:
            out.append(r)
    return out


def same_spelling(r, producer, wine) -> bool:
    """True when only accents, one letter or generic words differ; the year must match."""
    n, o = words(f"{producer or ''} {wine}"), words(f"{r['producer']} {r['wine']}")
    return (years(n) == years(o) and len(n) == len(o)
            and all(any(one_letter_apart(w, x) for x in o) for w in n)
            and all(any(one_letter_apart(w, x) for x in n) for w in o))


# ---------------------------------------------------------------- ledger tables

def _blocks(lines):
    """colour -> (first, last) line range of its data rows."""
    try:
        start = next(i for i, s in enumerate(lines) if s.strip() == LEDGER_HEADING)
    except StopIteration:
        raise LedgerError(6, f"heading not found: {LEDGER_HEADING}")
    end = next((i for i in range(start + 1, len(lines)) if lines[i].startswith("## ")), len(lines))
    blocks, i = {}, start + 1
    while i < end:
        if lines[i].startswith("|"):
            raise LedgerError(6, f"table row outside its table, remove the empty line above it: {lines[i]!r}")
        if not lines[i].startswith("### "):
            i += 1
            continue
        colour = next((c for c in COLOURS if key(lines[i].lstrip("#")) == key(c)), None)
        j = i + 1
        while j < end and not lines[j].startswith(("|", "#")):
            j += 1
        if colour is None or j >= end or not lines[j].startswith("|"):
            raise LedgerError(6, f"unexpected ledger section: {lines[i]!r}")
        k = j + 2
        while k < end and lines[k].startswith("|"):
            k += 1
        for row in [lines[j]] + lines[j + 2:k]:
            if len(split_row(row)) != len(COLUMNS):
                raise LedgerError(6, f"{colour} table row does not have {len(COLUMNS)} columns: {row!r}")
        blocks[colour] = (j + 2, k)
        i = k
    missing = [c for c in COLOURS if c not in blocks]
    if missing:
        raise LedgerError(6, f"ledger table missing for: {', '.join(missing)}")
    return blocks


def read_ledger(text: str) -> dict:
    lines = text.split("\n")
    return {c: [dict(zip(COLUMNS, split_row(x))) for x in lines[b:e]] for c, (b, e) in _blocks(lines).items()}


def write_ledger(text: str, ledger: dict) -> str:
    lines = text.split("\n")
    for c, (b, e) in sorted(_blocks(lines).items(), key=lambda kv: -kv[1][0]):
        lines[b:e] = [write_row([r[k] for k in COLUMNS]) for r in ledger[c]]
    return "\n".join(lines)


def _sorted(rows):
    return sorted(rows, key=lambda r: -parse_rating(r["rating"]))  # stable: older row stays first on a tie


def _describe(rows) -> str:
    return "; ".join(f"{r['wine']} ({r['producer']}, {r['date']})" for r in rows)


def _find(ledger, a):
    return [(c, r) for c in COLOURS for r in ledger[c]
            if key(r["wine"]) == key(a["wine"]) and (no_producer(a.get("producer")) or key(r["producer"]) == key(a["producer"]))]


def _hint(ledger, a) -> str:
    near = [r for c in COLOURS for r in similar_rows(ledger, c, a.get("producer"), a["wine"])]
    return f" · similar: {_describe(near)}" if near else ""


def _one(ledger, a):
    """The single row that correct and note act on."""
    hits = [(c, r) for c, r in _find(ledger, a) if not a.get("date") or r["date"] == a["date"]]
    if not hits:
        raise LedgerError(5, f"not in the ledger: {a['wine']}{_hint(ledger, a)}")
    if len(hits) > 1:
        raise LedgerError(3, f"several tastings match, give --producer or --date: {_describe(r for _, r in hits)}")
    return hits[0]


def apply(taste: str, cellar: str, action: str, a: dict, today: str):
    """Pure text engine: returns (new taste text, new cellar text, message)."""
    if not str(a.get("wine") or "").strip():
        raise LedgerError(2, "wine name is empty")
    ledger = read_ledger(taste)

    if action == "note":
        new = str(a.get("note") or "").strip()
        if not new:
            raise LedgerError(2, "note is empty")
        _, r = _one(ledger, a)
        if key(new) in key(r["note"]):
            raise LedgerError(3, "this note is already there")
        r["note"] = f"{r['note']} · {today}: {new}" if r["note"] else f"{today}: {new}"
        return write_ledger(taste, ledger), cellar, f"note added: {r['wine']} (rating unchanged)"

    d = parse_rating(a.get("rating"))
    shown = f"{d} · {label(d)}"

    if action == "correct":
        colour, r = _one(ledger, a)
        r["source"] = f"{r['source']} → corrected {today}".lstrip(" →")
        r["rating"], r["label"] = str(d), label(d)
        if a.get("note"):
            r["note"] = a["note"]
        ledger[colour] = _sorted(ledger[colour])
        everything = [x for c in COLOURS for x in ledger[c]]
        cellar, n = update_copies(cellar, r, d, everything)
        return write_ledger(taste, ledger), cellar, f"corrected: {r['wine']} · {shown} · {n} cellar copies updated"

    check_date(a.get("date"), today)
    date, hits = a.get("date") or today, _find(ledger, a)
    row = dict(rating=str(d), label=label(d), date=date, source="manual", note=a.get("note") or "")

    if action == "add":
        colour = a.get("colour")
        if colour not in COLOURS:
            raise LedgerError(2, f"colour must be one of {', '.join(COLOURS)}: {colour!r}")
        if hits:
            raise LedgerError(3, f"already in the ledger, use retaste, correct or note: {_describe(r for _, r in hits)}")
        near = [] if a.get("allow_similar") else similar_rows(ledger, colour, a.get("producer"), a["wine"])
        same = [r for r in near if same_spelling(r, a.get("producer"), a["wine"])]
        if len({_wine_id(r) for r in same}) == 1:
            raise LedgerError(3, f"same wine, different spelling, use retaste with: {_describe(same)}")
        if near:
            raise LedgerError(3, f"similar wine, not certain, use --allow-similar for a separate row: {_describe(near)}")
        row.update(grape=a.get("grape") or "unknown", producer=a.get("producer") or "unknown", wine=a["wine"])
        message = f"added: {a['wine']} · {shown} ({colour})"
    elif action == "retaste":
        if not hits:
            hint = _hint(ledger, a)
            raise LedgerError(3 if hint else 5, f"not in the ledger: {a['wine']}{hint or ', use add'}")
        if len({_wine_id(r) for _, r in hits}) > 1:
            raise LedgerError(3, f"several wines match, give --producer: {_describe(r for _, r in hits)}")
        if any(r["date"] == date for _, r in hits):
            raise LedgerError(3, f"{a['wine']} already has a row dated {date}: use note to keep its rating, "
                                 "or correct if that rating was wrong")
        colour, first = hits[0]
        row.update(grape=a.get("grape") or first["grape"], producer=first["producer"], wine=first["wine"])
        message = f"tasted again: {first['wine']} · {shown} ({colour}, {date})"
    else:
        raise LedgerError(2, f"unknown action: {action}")
    ledger[colour] = _sorted(ledger[colour] + [row])
    return write_ledger(taste, ledger), cellar, message


# ---------------------------------------------------------------- rating copies inside the cellar file

TECHNIQUE_HEAD = ("date", "technique", "wine")
OPENED_HEAD = ("date", "wine", "section")
OPENED_RATING = re.compile(r"^(\d[.,]\d) · (Loved|Liked|Disliked)")


def _wine_id(r):
    return key(r["producer"]), key(r["wine"])


def best_match(name, rows) -> list:
    """Ledger rows whose wine (or producer + wine) is the longest whole-word prefix of name."""
    k, scored = key(name), []
    for r in rows:
        fits = [len(p) for p in (key(r["wine"]), key(f"{r['producer']} {r['wine']}"))
                if p and k.startswith(p) and (len(k) == len(p) or not k[len(p)].isalnum())]
        scored.append((max(fits or [0]), r))
    top = max([n for n, _ in scored] or [0])
    return [r for n, r in scored if top and n == top]


def _copies(lines):
    """Yield (line number, kind, cells) for every rated row in the two cellar tables."""
    i = 0
    while i < len(lines):
        if lines[i].startswith("|") and i + 1 < len(lines) and re.match(r"\|\s*:?-", lines[i + 1]):
            head = tuple(key(h) for h in split_row(lines[i])[:3])
            kind = {TECHNIQUE_HEAD: "technique", OPENED_HEAD: "opened"}.get(head)
            i += 2
            while i < len(lines) and lines[i].startswith("|"):
                cells = split_row(lines[i])
                if kind == "technique" and len(cells) >= 6 and cells[2]:
                    yield i, kind, cells
                elif kind == "opened" and len(cells) >= 5 and cells[1]:
                    yield i, kind, cells
                i += 1
        else:
            i += 1


def update_copies(cellar, target, d, rows):
    """Only the copies dated like the corrected tasting change: a longer name can be another wine."""
    lines, n = cellar.split("\n"), 0
    for i, kind, cells in list(_copies(lines)):
        if {_wine_id(r) for r in best_match(cells[2 if kind == "technique" else 1], rows)} != {_wine_id(target)}:
            continue
        if cells[0] != target["date"]:
            continue
        if kind == "technique":
            cells[4], cells[5] = str(d), label(d)
        elif OPENED_RATING.match(cells[4]):
            cells[4] = OPENED_RATING.sub(f"{d} · {label(d)}", cells[4])
        else:
            continue
        lines[i] = write_row(cells)
        n += 1
    return "\n".join(lines), n


def check(taste: str, cellar: str) -> list:
    """Read-only. Returns a list of problems; empty means clean."""
    try:
        ledger = read_ledger(taste)
    except LedgerError as e:
        return [f"structure: {e}"]
    problems, seen = [], Counter()
    for c in COLOURS:
        previous = None
        for r in ledger[c]:
            name = f"{c}/{r['wine']}"
            try:
                d = parse_rating(r["rating"])
            except LedgerError as e:
                problems.append(f"rating: {name}: {e}")
                continue
            if r["rating"] != str(d):
                problems.append(f"rating format: {name}: {r['rating']!r}")
            if r["label"] != label(d):
                problems.append(f"label: {name}: {d} is {label(d)!r}, found {r['label']!r}")
            if previous is not None and d > previous:
                problems.append(f"order: {name}: {d} is higher than the row above")
            previous = d
            if not r["date"] or not r["source"]:
                problems.append(f"empty date or source: {name}")
            seen[_wine_id(r) + (r["date"],)] += 1
    problems += [f"duplicate: {k[1]} ({k[0]}, {k[2]})" for k, n in seen.items() if n > 1]
    rows = [r for c in COLOURS for r in ledger[c]]
    for _, kind, cells in _copies(cellar.split("\n")):
        name = cells[2 if kind == "technique" else 1]
        m = OPENED_RATING.match(cells[4])
        rating = cells[4] if kind == "technique" else m.group(1).replace(",", ".") if m else ""
        found = cells[5] if kind == "technique" else m.group(2) if m else ""
        hits = best_match(name, rows)
        same_day = [r for r in hits if r["date"] == cells[0]]
        if not hits:
            problems.append(f"cellar copy not in the ledger: {name}")
        elif len({_wine_id(r) for r in hits}) > 1:
            problems.append(f"cellar copy is ambiguous: {name}")
        elif not same_day:
            problems.append(f"cellar copy date: {name}: no tasting dated {cells[0] or 'empty'} in the ledger")
        elif rating not in {r["rating"] for r in same_day}:
            problems.append(f"cellar copy differs: {name}: {rating or 'no rating'}, ledger {same_day[0]['rating']}")
        elif found not in {r["label"] for r in same_day if r["rating"] == rating}:
            problems.append(f"cellar copy label: {name}: {rating} with {found!r} does not match the ledger")
    return problems


# ---------------------------------------------------------------- files

def regular_file(path: Path) -> Path:
    if path.is_symlink():
        raise LedgerError(4, f"symbolic links are refused: {path}")
    if not path.is_file():
        raise LedgerError(4, f"file not found, run init first: {path}")
    return path


def private(path, flags):
    return os.open(path, flags, 0o600)


def atomic_write(path: Path, text: str):
    fd, tmp = tempfile.mkstemp(prefix=".wine-", suffix=".tmp", dir=str(path.parent))
    try:
        with os.fdopen(fd, "w", encoding="utf-8", newline="") as f:
            f.write(text if text.endswith("\n") else text + "\n")
        os.replace(tmp, path)
    except BaseException:
        if os.path.exists(tmp):
            os.unlink(tmp)
        raise


def backup(paths, folder: Path, stamp: str) -> Path:
    """Notes are private: the copies can be read by the user's own account only."""
    root = folder / "backups"
    if root.is_symlink():
        raise LedgerError(4, f"symbolic links are refused: {root}")
    root.mkdir(mode=0o700, exist_ok=True)
    target, n = root / stamp, 1
    while target.exists() or target.is_symlink():
        n += 1
        target = root / f"{stamp}-{n}"
    target.mkdir(mode=0o700)
    for p in paths:
        with open(target / p.name, "xb", opener=private) as f:
            f.write(p.read_bytes())
    return target


def write_all(changed, saved: Path):
    """Write every file or none: when one fails, those already written get their old text back."""
    done = []
    try:
        for p, old, new in changed:
            atomic_write(p, new)
            done.append((p, old))
    except OSError as e:
        left = []
        for p, old in done:
            try:
                atomic_write(p, old)
            except OSError:
                left.append(p.name)
        state = f"copy back by hand from {saved}: {', '.join(left)}" if left else "the notes are as before"
        raise LedgerError(4, f"could not write: {e} · {state}")


def record(folder: Path, action, a, now: datetime, dry_run=False) -> str:
    """An error leaves both files as they were; if even that fails, the message names the backup."""
    paths = [regular_file(folder / TASTE), regular_file(folder / CELLAR)]
    old = [p.read_text(encoding="utf-8") for p in paths]
    *new, message = apply(*old, action, a, now.strftime("%Y-%m-%d"))
    changed = [(p, o, n) for p, o, n in zip(paths, old, new) if o != n]
    if dry_run:
        diff = "".join("".join(difflib.unified_diff(o.splitlines(True), n.splitlines(True), p.name, p.name + " (new)", n=0))
                       for p, o, n in changed)
        return f"DRY RUN, nothing written\n{message}\n{diff}"
    if changed:
        saved = backup([p for p, _, _ in changed], folder, now.strftime("%Y%m%d-%H%M%S"))
        write_all(changed, saved)
        message += f"\nbackup: {saved}"
    return message


def init(folder: Path) -> str:
    folder.mkdir(mode=0o700, parents=True, exist_ok=True)
    out = []
    for name in (TASTE, CELLAR):
        try:
            with open(folder / name, "x", encoding="utf-8", opener=private) as f:
                f.write((TEMPLATES / name).read_text(encoding="utf-8"))
            out.append(f"created: {folder / name}")
        except FileExistsError:
            out.append(f"kept, already there: {folder / name}")
    return "\n".join(out)


# ---------------------------------------------------------------- suggestion history

def read_history(folder: Path) -> list:
    path = folder / HISTORY
    if not path.exists() and not path.is_symlink():
        return []
    try:
        entries = [json.loads(x) for x in regular_file(path).read_text(encoding="utf-8").split("\n") if x.strip()]
    except json.JSONDecodeError as e:
        raise LedgerError(6, f"{HISTORY} is not valid JSON lines: {e}")
    if not all(isinstance(e, dict) and "rating" in e for e in entries):
        raise LedgerError(6, f"{HISTORY} holds a line that is not a suggestion")
    return entries


def write_history(folder: Path, entries):
    atomic_write(folder / HISTORY, "\n".join(json.dumps(e, ensure_ascii=False) for e in entries))


def suggest_save(folder: Path, text: str, today: str) -> str:
    try:
        data = json.loads(text)
    except json.JSONDecodeError as e:
        raise LedgerError(2, f"not valid JSON: {e}")
    wines = data.get("suggestions") if isinstance(data, dict) else None
    if not isinstance(wines, list) or not 1 <= len(wines) <= 3 \
            or not all(isinstance(w, dict) and w.get("wine") for w in wines):
        raise LedgerError(2, "expected one to three suggestions, each with a wine name")
    if not folder.is_dir():
        raise LedgerError(4, f"folder not found, run init first: {folder}")
    entry = dict(date=today, menu=str(data.get("menu") or ""), suggestions=wines, rating=None, comment="")
    write_history(folder, read_history(folder) + [entry])
    return f"saved {len(wines)} suggestions"


def suggest_rate(folder: Path, rating: int, comment: str) -> str:
    entries = read_history(folder)
    if not entries or entries[-1]["rating"] is not None:
        raise LedgerError(5, "the latest suggestion is already rated or there is none")
    entries[-1].update(rating=rating, comment=comment)
    write_history(folder, entries)
    return f"suggestion rated {rating}/5"


# ---------------------------------------------------------------- command line

def build_parser():
    ap = argparse.ArgumentParser(prog="wine_ledger.py", allow_abbrev=False, description="Wine notes in plain Markdown")
    sub = ap.add_subparsers(dest="command", required=True)

    def command(name, *options):
        p = sub.add_parser(name, allow_abbrev=False)
        for o in options:
            p.add_argument(f"--{o}", required=o in ("wine", "rating", "colour") or (name, o) == ("note", "note"),
                           choices=COLOURS if o == "colour" else None)
        if options:
            p.add_argument("--dry-run", action="store_true")
        return p

    command("init")
    command("show").add_argument("file", choices=["taste", "cellar"])
    command("add", "wine", "colour", "rating", "producer", "grape", "note", "date") \
        .add_argument("--allow-similar", action="store_true")
    command("retaste", "wine", "rating", "producer", "grape", "note", "date")
    command("correct", "wine", "rating", "producer", "note", "date")
    command("note", "wine", "note", "producer", "date")
    command("check")
    command("suggest-save").add_argument("--json", required=True)
    p = command("suggest-rate")
    p.add_argument("rating", type=int, choices=range(6))
    p.add_argument("--comment", default="")
    command("suggest-recent")
    return ap


def main(argv=None) -> int:
    a = build_parser().parse_args(argv)
    folder, now = Path(os.environ.get("WINE_NOTES_DIR") or "~/wine-notes").expanduser(), datetime.now()
    try:
        if a.command == "init":
            print(init(folder))
        elif a.command == "show":
            path = folder / (TASTE if a.file == "taste" else CELLAR)
            print(f"file: {path}\n\n{regular_file(path).read_text(encoding='utf-8')}")
        elif a.command == "suggest-save":
            print(suggest_save(folder, a.json, now.strftime("%Y-%m-%d")))
        elif a.command == "suggest-rate":
            print(suggest_rate(folder, a.rating, a.comment))
        elif a.command == "suggest-recent":
            for entry in read_history(folder)[-5:]:
                print(json.dumps(entry, ensure_ascii=False))
        else:
            if a.command != "check":
                print(record(folder, a.command, vars(a), now, a.dry_run))
                if a.dry_run:
                    return 0
            problems = check(*(regular_file(folder / n).read_text(encoding="utf-8") for n in (TASTE, CELLAR)))
            print("\n".join(["check: PROBLEMS"] + problems) if problems else "check: clean")
            return 1 if problems and a.command == "check" else 0
    except LedgerError as e:
        print(f"ERROR ({e.code}): {e}")
        return e.code
    return 0


if __name__ == "__main__":
    sys.exit(main())
