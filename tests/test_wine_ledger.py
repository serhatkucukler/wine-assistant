"""Tests run on the invented templates inside a temporary folder. No network, no mocks."""
import contextlib
import io
import json
import os
import re
import sys
import tempfile
import unittest
from datetime import datetime
from pathlib import Path

SKILL = Path(__file__).resolve().parent.parent / "skills" / "wine-assistant"
sys.path.insert(0, str(SKILL / "scripts"))
import wine_ledger as W  # noqa: E402

NOW = datetime(2024, 7, 1, 12, 0, 0)
TODAY = "2024-07-01"
TASTE = (SKILL / "templates" / W.TASTE).read_text(encoding="utf-8")
CELLAR = (SKILL / "templates" / W.CELLAR).read_text(encoding="utf-8")


def run(action, taste=TASTE, cellar=CELLAR, **a):
    return W.apply(taste, cellar, action, a, TODAY)


class Base(unittest.TestCase):
    def fails(self, code, call, *args, **kw):
        with self.assertRaises(W.LedgerError) as c:
            call(*args, **kw)
        self.assertEqual(c.exception.code, code)
        return str(c.exception)


class Values(Base):
    def test_label_thresholds(self):
        for rating, expected in {"1.0": "Disliked", "3.0": "Disliked", "3.1": "Liked", "3.5": "Liked",
                                 "3.6": "Loved", "5": "Loved", "3,5": "Liked"}.items():
            self.assertEqual(W.label(W.parse_rating(rating)), expected, rating)

    def test_bad_ratings(self):
        for bad in ("0.9", "5.1", "3.55", "NaN", "inf", "abc", "", "-3"):
            self.fails(2, W.parse_rating, bad)

    def test_bad_and_future_dates(self):
        for bad in ("2024-7-1", "01.07.2024", "2024-02-30", "2024-07-02"):
            self.fails(2, run, "add", wine="New", colour="Red", rating="3.5", date=bad)
        run("add", wine="New", colour="Red", rating="3.5", date="unknown")

    def test_cells_survive_a_round_trip(self):
        cells = ["a | b", "back \\ slash", "", "plain"]
        self.assertEqual(W.split_row(W.write_row(cells)), cells)


def table(text, first, second):
    """Rows of the table whose header starts with these two column names, as dictionaries."""
    lines = text.split("\n")
    i = next(i for i, s in enumerate(lines) if s.startswith(f"| {first} | {second} |"))
    head, rows = W.split_row(lines[i]), []
    for s in lines[i + 2:]:
        if not s.startswith("|"):
            break
        rows.append(dict(zip(head, W.split_row(s))))
    return rows


def without_rows(text, heading):
    """The text with the data rows of every table under one heading removed; column names and dashes stay."""
    out, inside, n = [], False, 0
    for s in text.split("\n"):
        if s.startswith("## "):
            inside = s == heading
        n = n + 1 if s.startswith("|") else 0
        if not (inside and n > 2):
            out.append(s)
    return "\n".join(out)


class Templates(Base):
    def cards(self):
        """[(number, name, section, bottles)] in file order."""
        out, section = [], None
        for s in CELLAR.split("\n"):
            if s.startswith("## "):
                section = s[3:]
            m = re.match(r"### #(\d+) (.+?)(?: \(x(\d+)\))?$", s)
            if m:
                out.append((m.group(1), m.group(2), section, int(m.group(3) or 1)))
        return out

    def ledger_rows(self):
        return [r for rows in W.read_ledger(TASTE).values() for r in rows]

    def test_templates_are_clean_and_marked_as_invented(self):
        self.assertEqual(W.check(TASTE, CELLAR), [])
        for text in (TASTE, CELLAR):
            self.assertIn("invented sample value", text)

    def test_cellar_counts_agree(self):
        cards = self.cards()
        self.assertEqual([int(c[0]) for c in cards], list(range(1, len(cards) + 1)))
        self.assertEqual([(r["#"], r["Wine"], r["Section"], int(r["Bottles"])) for r in table(CELLAR, "#", "Wine")], cards)
        drink = re.findall(r"^- \*\*Drink:\*\* (.+)$", CELLAR, re.M)
        self.assertEqual([r["Drink"] for r in table(CELLAR, "#", "Wine")], drink)
        summary = {r["Section"].strip("*"): int(r["Bottles"].strip("*")) for r in table(CELLAR, "Section", "Bottles")}
        expected = {c: sum(n for *_, section, n in cards if section == c) for c in W.COLOURS}
        self.assertEqual(summary, dict(expected, Total=sum(expected.values())))

    def test_cellar_tables_agree_with_the_ledger(self):
        known = {(r["date"], f"{r['producer']} {r['wine']}"): (r["grape"], r["rating"], r["label"]) for r in self.ledger_rows()}
        log, opened = table(CELLAR, "Date", "Technique"), table(CELLAR, "Date", "Wine")
        for r in log:
            self.assertEqual(known.get((r["Date"], r["Wine"])), (r["Grape"], r["Rating"], r["Label"]), r)
        for r in opened:
            grape, rating, label = known[r["Date"], r["Wine"]]
            self.assertEqual(r["Grape"], grape)
            self.assertTrue(r["Rating and note"].startswith(f"{rating} · {label}. "), r)
        for rows in (log, opened):
            self.assertEqual([r["Date"] for r in rows], sorted(r["Date"] for r in rows))
        cards = dict(re.findall(r"^### #\d+ (.+?)(?: \(x\d+\))?\n\n- \*\*Grape:\*\* (.+)$", CELLAR, re.M))
        for (_, name), (grape, *_rest) in known.items():
            self.assertEqual(cards.get(name, grape), grape)

    def test_style_signals_match_the_technique_log(self):
        ratings = {}
        for r in table(CELLAR, "Date", "Technique"):
            ratings.setdefault(r["Technique"], []).append(r["Rating"])
        expected = [(t, str(len(v)), min(v), max(v)) for t, v in ratings.items() if len(v) >= 3]
        found = re.findall(r"^- \*\*(.+?):\*\* (\d+) tastings, (\S+) to (\d\.\d)\.", CELLAR.split("### Style signals")[1], re.M)
        self.assertEqual(found, expected)

    def test_grapes_in_the_lists_appear_once(self):
        grapes = [g.strip() for s in re.findall(r"^- \*\*(?:Loved|Want to try|Neutral|Disliked):\*\* (.+)$", TASTE, re.M)
                  for g in s.split(",")]
        self.assertEqual(len(grapes), len(set(grapes)))

    def test_ledger_samples_are_what_the_script_writes(self):
        """Replaying the samples through the script from an empty ledger gives the template back, letter for letter."""
        text, seen = without_rows(TASTE, W.LEDGER_HEADING), set()  # the corrected sample was first typed as 1.3
        rows = sorted(self.ledger_rows(), key=lambda r: r["date"])
        colour = {(r["wine"], r["date"]): c for c, rs in W.read_ledger(TASTE).items() for r in rs}
        for r in rows:
            fixed = re.search(r"corrected (\S+)$", r["source"])
            note, later = (re.split(r" · (?=\d{4}-\d\d-\d\d: )", r["note"]) + [""])[:2]
            a = dict(wine=r["wine"], producer=r["producer"], grape=r["grape"], note=note, colour=colour[r["wine"], r["date"]],
                     rating="1.3" if fixed else r["rating"])
            text = W.apply(text, CELLAR, "retaste" if r["wine"] in seen else "add", a, r["date"])[0]
            if fixed:
                text = W.apply(text, CELLAR, "correct", dict(wine=r["wine"], rating=r["rating"]), fixed.group(1))[0]
            if later:
                day, added = later.split(": ", 1)
                text = W.apply(text, CELLAR, "note", dict(wine=r["wine"], note=added), day)[0]
            seen.add(r["wine"])
        self.assertEqual(text, TASTE)

    def test_removing_the_samples_in_the_written_order_stays_clean(self):
        cellar = without_rows(without_rows(CELLAR, "## Technique log"), "## Opened bottles")
        self.assertEqual(W.check(TASTE, cellar), [])
        taste = without_rows(TASTE, W.LEDGER_HEADING)
        self.assertEqual(W.check(taste, cellar), [])
        self.assertTrue(W.check(taste, CELLAR))  # the other way round reports the copies
        taste, _, _ = run("add", taste=taste, cellar=cellar, wine="First Real One", colour="Rose", rating="3.5")
        self.assertEqual(W.check(taste, cellar), [])


class Actions(Base):
    def test_add_keeps_order_and_surrounding_text(self):
        taste, cellar, _ = run("add", wine="Stone Bridge", producer="Example Cellars", colour="Red", rating="3.4")
        before, after = ([r["wine"] for r in W.read_ledger(t)["Red"]] for t in (TASTE, taste))
        before.insert(before.index("Plain Label 2019") + 1, "Stone Bridge")  # same rating: the older row stays above
        self.assertEqual(after, before)
        self.assertEqual(taste.split(W.LEDGER_HEADING)[0], TASTE.split(W.LEDGER_HEADING)[0])
        self.assertEqual(cellar, CELLAR)

    def test_add_refuses_duplicate(self):
        self.fails(3, run, "add", wine="PLAIN LABEL 2019", colour="Red", rating="3")

    def test_retaste_keeps_old_rating(self):
        taste, _, _ = run("retaste", wine="Plain Label 2019", rating="4.1")
        rows = [r["rating"] for r in W.read_ledger(taste)["Red"] if r["wine"] == "Plain Label 2019"]
        self.assertEqual(rows, ["4.1", "3.4"])
        said = self.fails(3, run, "retaste", taste=taste, wine="Plain Label 2019", rating="4")
        self.assertIn("use note to keep its rating", said)
        self.fails(3, run, "correct", taste=taste, wine="Plain Label 2019", rating="4")

    def test_retaste_refuses_two_producers(self):
        taste = TASTE.replace("| Placeholder Farm | Test Barrel 2021 |", "| Placeholder Farm | Plain Label 2019 |")
        self.fails(3, run, "retaste", taste=taste, wine="Plain Label 2019", rating="4")

    def test_correct_updates_cellar_copies_and_keeps_note(self):
        taste, cellar, _ = run("correct", wine="Harbour Red 2020", rating="2.9")
        row = next(r for r in W.read_ledger(taste)["Red"] if r["wine"] == "Harbour Red 2020")
        self.assertEqual((row["rating"], row["label"], row["source"]),
                         ("2.9", "Disliked", f"manual → corrected {TODAY}"))
        self.assertIn("dries the mouth", row["note"])
        self.assertIn("| Cabernet Franc | 2.9 | Disliked |", cellar)
        self.assertIn("| 2.9 · Disliked. with soup |", cellar)
        self.assertEqual(W.check(taste, cellar), [])

    def test_note_is_appended(self):
        taste, _, _ = run("note", wine="Harbour Red 2020", note="good with soup")
        row = next(r for r in W.read_ledger(taste)["Red"] if r["wine"] == "Harbour Red 2020")
        self.assertEqual((row["note"], row["rating"]),
                         (f"fresh, dries the mouth a little · {TODAY}: good with soup", "4.0"))
        self.fails(3, run, "note", taste=taste, wine="Harbour Red 2020", note="Good with soup")

    def test_first_note_added_later_has_its_date(self):
        taste, _, _ = run("note", wine="Plain Label 2019", note="good with soup")
        row = next(r for r in W.read_ledger(taste)["Red"] if r["wine"] == "Plain Label 2019")
        self.assertEqual(row["note"], f"{TODAY}: good with soup")

    def test_correct_leaves_a_longer_name_with_another_date_alone(self):
        taste = TASTE.replace("| Sample Hill | Harbour Red 2020 | 4.0 | Loved | 2024-03-02 |",
                              "| Sample Hill | Harbour Red | 4.0 | Loved | 2024-03-09 |")
        self.assertNotEqual(taste, TASTE)
        _, cellar, _ = run("correct", taste=taste, wine="Harbour Red", rating="1.5")
        self.assertEqual(cellar, CELLAR)

    def test_unknown_wine(self):
        self.fails(5, run, "correct", wine="Nowhere", rating="3")
        self.fails(5, run, "retaste", wine="Nowhere", rating="3")


class Spelling(Base):
    def test_same_wine_other_spelling(self):
        said = self.fails(3, run, "add", wine="Hárbour Red 2020", producer="Domaine Sample Hill", colour="Red", rating="3")
        self.assertIn("same wine", said)
        said = self.fails(3, run, "add", wine="Harbor Red 2020", producer="Sample Hill", colour="Red", rating="3")
        self.assertIn("same wine", said)

    def test_same_wine_is_recognised_after_two_tastings(self):
        taste, _, _ = run("retaste", wine="Harbour Red 2020", rating="4.4")
        said = self.fails(3, run, "add", taste=taste, wine="Harbor Red 2020", producer="Sample Hill", colour="Red", rating="3")
        self.assertIn("same wine", said)

    def test_similar_needs_a_flag(self):
        a = dict(wine="Harbour Red", producer="Sample Hill", colour="Red", rating="3")
        self.assertIn("not certain", self.fails(3, run, "add", **a))
        run("add", allow_similar=True, **a)

    def test_other_year_is_another_wine(self):
        run("add", wine="Harbour Red 2021", producer="Sample Hill", colour="Red", rating="3")

    def test_longest_name_wins(self):
        rows = [dict(producer="P", wine="Blue"), dict(producer="P", wine="Blue Door")]
        self.assertEqual(W.best_match("P Blue Door 2021", rows), rows[1:])


    def test_missing_producer_does_not_hide_a_duplicate(self):
        for producer in (None, "unknown"):
            self.fails(3, run, "add", wine="Harbour Red 2020", producer=producer, colour="Red", rating="3")
        nameless = TASTE.replace("| Sample Hill | Harbour Red 2020 |", "| unknown | Harbour Red 2020 |")
        self.fails(3, run, "add", taste=nameless, wine="Harbour Red 2020", producer="Sample Hill", colour="Red", rating="3")


class Check(Base):
    def test_row_after_an_empty_line_is_reported(self):
        broken = TASTE.replace("| Merlot | Example", "\n| Merlot | Example")
        self.assertIn("outside its table", " ".join(W.check(broken, CELLAR)))
        self.fails(6, run, "add", taste=broken, wine="Plain Label 2019", colour="Red", rating="3")

    def test_copy_of_one_tasting_among_several(self):
        taste, cellar, _ = run("retaste", wine="Harbour Red 2020", rating="4.4")
        taste, cellar, _ = run("correct", taste=taste, wine="Harbour Red 2020", rating="2.9", date="2024-03-02")
        self.assertIn("| Cabernet Franc | 2.9 | Disliked |", cellar)
        self.assertEqual(W.check(taste, cellar), [])

    def test_cellar_copy_with_another_date_is_found(self):
        for old, new in (("| 2024-03-02 | steel tank |", "| 2024-03-09 | steel tank |"),
                         ("| 2024-03-02 | Sample Hill Harbour Red 2020 |", "| unknown | Sample Hill Harbour Red 2020 |")):
            self.assertIn(old, CELLAR)
            self.assertIn("cellar copy date: Sample Hill Harbour Red 2020", " ".join(W.check(TASTE, CELLAR.replace(old, new))))

    def test_compact_table_separator_is_read(self):
        compact = CELLAR.replace("| --- | --- | --- | --- | --- | --- | --- |", "|---|---|---|---|---|---|---|")
        self.assertIn("differs", " ".join(W.check(TASTE, compact.replace("| 4.0 | Loved |", "| 4.2 | Loved |"))))


class CheckFindings(Base):
    def test_finds_problems(self):
        for old, new, word in (("| 3.4 | Liked |", "| 3.4 | Loved |", "label"),
                               ("| 2.5 | Disliked |", "| 4.5 | Loved |", "order"),
                               ("| Plain Label 2019 | 3.4 | Liked | 2024-04-06 |",
                                "| Plain Label 2019 | 3.4 | Liked | |", "empty date"),
                               ("| Harbour Red 2020 | 4.0 |", "| Harbour Red 2020 | 4.1 |", "differs"),
                               ("| Harbour Red 2020 |", "| Other |", "not in the ledger"),
                               (W.LEDGER_HEADING, "## Something", "structure"),
                               ("| 2024-04-06 | manual |  |", "| 2024-04-06 | manual |", "structure")):
            self.assertIn(old, TASTE)
            self.assertIn(word, " ".join(W.check(TASTE.replace(old, new), CELLAR)), word)
        twice = TASTE.replace("| Merlot | Example Cellars | Plain Label 2019 | 3.4 | Liked | 2024-04-06 |",
                              "| Merlot | Sample Hill | Harbour Red 2020 | 3.4 | Liked | 2024-03-02 |")
        self.assertIn("duplicate", " ".join(W.check(twice, "")))


    def test_wrong_label_in_a_cellar_copy_is_found(self):
        for old, new in (("| Cabernet Franc | 4.0 | Loved | fresh |", "| Cabernet Franc | 4.0 | Liked | fresh |"),
                         ("| 4.0 · Loved. with soup |", "| 4.0 · Disliked. with soup |")):
            self.assertIn(old, CELLAR)
            self.assertIn("cellar copy label: Sample Hill Harbour Red 2020", " ".join(W.check(TASTE, CELLAR.replace(old, new))))
        bad = [t.replace("| Harbour Red 2020 | 4.0 |", "| Harbour Red 2020 | 9.9 |")
               .replace("| Cabernet Franc | 4.0 |", "| Cabernet Franc | 9.9 |") for t in (TASTE, CELLAR)]
        self.assertIn("between 1.0 and 5.0", " ".join(W.check(*bad)))  # an impossible rating in both files is a finding


class Files(Base):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.dir = Path(tmp.name) / "notes"
        W.init(self.dir)

    def snapshot(self):
        return {str(p): p.read_bytes() for p in self.dir.rglob("*") if p.is_file()}

    def cli(self, *args):
        out, before = io.StringIO(), os.environ.get("WINE_NOTES_DIR")
        os.environ["WINE_NOTES_DIR"] = str(self.dir)
        self.addCleanup(lambda: os.environ.pop("WINE_NOTES_DIR") if before is None else os.environ.update(WINE_NOTES_DIR=before))
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(out):
            try:
                code = W.main(list(args))
            except SystemExit as e:
                code = e.code
        return code, out.getvalue()

    def test_init_never_overwrites(self):
        (self.dir / W.TASTE).write_text("mine", encoding="utf-8")
        self.assertIn("kept", W.init(self.dir))
        self.assertEqual((self.dir / W.TASTE).read_text(encoding="utf-8"), "mine")

    def test_dry_run_and_errors_write_nothing(self):
        before = self.snapshot()
        a = dict(wine="New", colour="Red", rating="3.5")
        self.assertIn("DRY RUN", W.record(self.dir, "add", a, NOW, dry_run=True))
        self.fails(2, W.record, self.dir, "add", dict(a, rating="9"), NOW)
        self.assertEqual(self.snapshot(), before)

    def test_write_makes_a_backup_first(self):
        W.record(self.dir, "add", dict(wine="New", colour="Red", rating="3.5"), NOW)
        saved = self.dir / "backups" / "20240701-120000" / W.TASTE
        self.assertEqual(saved.read_text(encoding="utf-8"), TASTE)
        self.assertIn("| New | 3.5 | Liked |", (self.dir / W.TASTE).read_text(encoding="utf-8"))

    @unittest.skipIf(os.name == "nt", "file modes are a POSIX feature")
    def test_new_files_are_private(self):
        before = os.umask(0o022)
        self.addCleanup(os.umask, before)
        fresh = self.dir.parent / "fresh"
        W.init(fresh)
        W.record(fresh, "correct", dict(wine="Harbour Red 2020", rating="2.9"), NOW)
        W.suggest_save(fresh, '{"suggestions": [{"wine": "Paper Boat 2022"}]}', TODAY)
        found = {str(p.relative_to(fresh)): p.stat().st_mode & 0o777 for p in [fresh, *fresh.rglob("*")]}
        self.assertEqual(len(found), 8)
        for name, mode in found.items():
            self.assertEqual(mode, 0o700 if (fresh / name).is_dir() else 0o600, name)

    def half_write(self, failing):
        """Run a correction that touches both files while the given writes fail."""
        real, calls = W.atomic_write, []

        def write(path, text):
            calls.append(path.name)
            if len(calls) in failing:
                raise OSError("disk full")
            real(path, text)
        W.atomic_write = write
        try:
            return self.fails(4, W.record, self.dir, "correct", dict(wine="Harbour Red 2020", rating="2.9"), NOW)
        finally:
            W.atomic_write = real

    def test_failed_second_write_restores_the_first(self):
        said = self.half_write({2})
        self.assertIn("as before", said)
        self.assertEqual((self.dir / W.TASTE).read_text(encoding="utf-8"), TASTE)
        self.assertEqual((self.dir / W.CELLAR).read_text(encoding="utf-8"), CELLAR)

    def test_failed_restore_names_the_backup(self):
        said = self.half_write({2, 3})
        self.assertIn("20240701-120000", said)
        self.assertIn(W.TASTE, said)

    def test_symbolic_link_is_refused(self):
        outside = self.dir.parent / "outside.md"
        outside.write_text(TASTE, encoding="utf-8")
        (self.dir / W.TASTE).unlink()
        os.symlink(outside, self.dir / W.TASTE)
        self.fails(4, W.record, self.dir, "add", dict(wine="New", colour="Red", rating="3.5"), NOW)
        self.assertEqual(outside.read_text(encoding="utf-8"), TASTE)

    def test_command_line(self):
        self.assertEqual(self.cli("check"), (0, "check: clean\n"))
        code, out = self.cli("add", "--wine", "New", "--colour", "White", "--rating", "3,5")
        self.assertEqual(code, 0)
        self.assertIn("check: clean", out)
        code, out = self.cli("correct", "--wine", "New", "--rating", "3", "--grape", "Riesling")
        self.assertEqual(code, 2)
        self.assertIn("--grape", out)

    def test_no_option_changes_the_folder(self):
        other = self.dir.parent / "other"
        self.assertEqual(self.cli("--dir", str(other), "init")[0], 2)
        self.assertFalse(other.exists())

    def test_line_separators_do_not_break_the_history(self):
        data = json.dumps({"menu": "a\u2028b\u2029c\x85d", "suggestions": [{"wine": "Paper Boat 2022"}]})
        self.assertEqual(self.cli("suggest-save", "--json", data)[0], 0)
        self.assertEqual(self.cli("suggest-rate", "4", "--comment", "x\u2028y")[0], 0)
        self.assertEqual(json.loads((self.dir / W.HISTORY).read_text(encoding="utf-8"))["menu"], "a\u2028b\u2029c\x85d")

    def test_show_names_the_file_first(self):
        code, out = self.cli("show", "cellar")
        self.assertEqual((code, out), (0, f"file: {self.dir / W.CELLAR}\n\n{CELLAR}\n"))

    def test_suggestions_are_saved_and_rated_once(self):
        data = json.dumps({"menu": "sample menu", "suggestions": [{"wine": "Paper Boat 2022"}]})
        self.assertEqual(self.cli("suggest-save", "--json", data)[0], 0)
        self.assertEqual(self.cli("suggest-rate", "2", "--comment", "too sweet")[0], 0)
        self.assertEqual(self.cli("suggest-rate", "4")[0], 5)
        entry = json.loads(self.cli("suggest-recent")[1])
        self.assertEqual((entry["rating"], entry["comment"]), (2, "too sweet"))
        for line in ("[]", "{"):
            (self.dir / W.HISTORY).write_text(line + "\n", encoding="utf-8")
            self.assertEqual(self.cli("suggest-rate", "4")[0], 6)
        for bad in ("[]", "{", '{"suggestions": []}', json.dumps({"suggestions": [{"wine": "x"}] * 4})):
            self.assertEqual(self.cli("suggest-save", "--json", bad)[0], 2)


if __name__ == "__main__":
    unittest.main()
