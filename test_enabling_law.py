import collections
import csv
import datetime
import json
import unittest
from pathlib import Path

import audit
import enabling_law as module


def law(code, name, nature, records, **overrides):
    item = dict(code=code, name=name, nature=nature, status="", changed="20261001",
                effective="", effective_text="", url="https://example.invalid/" + code,
                articles=[dict(key=n, label="第 " + n + " 條", text=text,
                               deleted=bool(audit.DELETED.fullmatch(audit.norm(text))))
                          for n, text in records])
    item.update(overrides)
    return item


class Rules(unittest.TestCase):
    def scan(self, text, targets=None, **order_fields):
        order = law("R", "測試辦法", "命令", [("1", text)], **order_fields)
        if targets is None:
            targets = [law("L", "測試法", "法律", [("8", "（刪除）"), ("9", "辦法由主管機關定之。")])]
        return module.scan({x["code"]: x for x in [order, *targets]}, datetime.date(2026, 11, 27))

    def test_two_articles_with_multiple_paragraphs(self):
        rows, gaps, _ = self.scan("本辦法依測試法第八條第二項、第三項及第九條第一項規定訂定之。")
        self.assertFalse(gaps)
        self.assertEqual([(r["target_article"], r["qualifier"], r["review_reason"]) for r in rows],
                         [("8", "第二項、第三項", "deleted_article"), ("9", "第一項", "")])

    def test_ordinary_and_application_references_are_not_enabling(self):
        rows, gaps, counts = self.scan("申請人依測試法第八條辦理。費用準用測試法第九條。")
        self.assertEqual((rows, gaps), ([], []))
        self.assertEqual((counts["other_reference"], counts["application_by_reference"]), (1, 1))

    def test_partial_mixed_basis_and_range_abstain(self):
        for body in ["測試法第八條準用測試法第九條", "測試法第八條至第九條", "測試法第八條及未知法第一條"]:
            with self.subTest(body=body):
                rows, gaps, _ = self.scan("本辦法依" + body + "規定訂定之。")
                self.assertFalse(rows)
                self.assertEqual(len(gaps), 1)

    def test_similar_sentence_and_secondary_order(self):
        secondary = law("T", "測試規則", "命令", [("2", "適用。")])
        rows, _, counts = self.scan("本辦法所稱機關依測試規則第二條訂定之。本辦法依測試規則第二條訂定之。", [secondary])
        self.assertFalse(rows)
        self.assertEqual(counts["declaration_sentences"], 1)
        self.assertEqual(counts["non_statute_basis_edges"], 1)

    def test_repeal_future_effect_and_transition_evidence(self):
        target = law("L", "測試法", "法律", [("9", "舊規定。")], status="廢", effective="20270101",
                     effective_text="部分條文另定施行日")
        rows, _, _ = self.scan("本辦法依測試法第九條訂定之。修正前仍適用舊規定。", [target])
        row = rows[0]
        self.assertEqual(row["review_reason"], "repealed_statute")
        self.assertEqual(set(row["time_flags"].split("|")), {"target_future_effect", "target_effect_note",
                                                              "source_time_clause", "target_repeal_timing"})
        self.assertIn("修正前", row["source_time_evidence"])

    def test_alias_multiple_statutes_and_subarticle(self):
        targets = [law("A", "甲種法", "法律", []), law("B", "乙種法", "法律", [])]
        rows, gaps, _ = self.scan("本辦法依甲種法（以下簡稱甲法）第二條之一及依乙種法第三條訂定之。", targets)
        self.assertFalse(gaps)
        self.assertEqual([(r["target_code"], r["target_article"]) for r in rows], [("A", "2-1"), ("B", "3")])
        self.assertTrue(all(r["review_reason"] == "missing_article" for r in rows))

    def test_ambiguous_title_or_article(self):
        targets = [law(code, "測試法", "法律", []) for code in ["A", "B"]]
        rows, gaps, _ = self.scan("本辦法依測試法第二條訂定之。", targets)
        self.assertFalse(rows)
        self.assertEqual(gaps[0]["reason"], "ambiguous_title")
        targets = [law("A", "測試法", "法律", [("2", "條文甲"), ("2", "條文乙")])]
        rows, _, _ = self.scan("本辦法依測試法第二條訂定之。", targets)
        self.assertEqual(rows[0]["review_reason"], "ambiguous_article")

    def test_repealed_source_is_out_of_scope(self):
        rows, _, counts = self.scan("本辦法依測試法第八條訂定之。", status="廢")
        self.assertFalse(rows)
        self.assertEqual(counts["source_orders"], 0)


class PublishedSnapshot(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        output = Path(__file__).resolve().parent / "results" / "enabling-law"
        def read(name):
            with (output / name).open(encoding="utf-8-sig", newline="") as stream:
                return list(csv.DictReader(stream))
        cls.edges = read("edges.csv")
        cls.review = read("candidates.csv")
        cls.gaps = read("unparsed.csv")
        cls.summary = json.loads((output / "summary.json").read_text(encoding="utf-8"))

    def test_totals_and_review_projection(self):
        summary = self.summary
        self.assertEqual((len(self.edges), len(self.review), len(self.gaps)),
                         (summary["basis_edges"], summary["review_edges"], summary["unparsed_declarations"]))
        def key(r):
            return tuple(r[k] for k in module.EDGE_FIELDS)
        self.assertEqual(collections.Counter(key(r) for r in self.edges if r["review_reason"]),
                         collections.Counter(key(r) for r in self.review))
        self.assertEqual(summary["review_orders"], len({r["source_code"] for r in self.review}))

    def test_official_deleted_articles_and_present_control(self):
        deleted = {r["target_article"] for r in self.review if r["source_code"] == "A0020099"
                   and r["target_code"] == "A0010055" and r["article_status"] == "deleted_article"
                   and "刪除" in r["target_text"]}
        self.assertEqual(deleted, {"17", "18"})
        controls = [r for r in self.edges if r["source_code"] == "K0040013"
                    and r["source_article"] == "第 1 條" and r["target_article"] == "92"]
        self.assertEqual(len(controls), 1)
        self.assertEqual((controls[0]["article_status"], controls[0]["review_reason"]), ("present", ""))

    def test_pending_effect_for_personal_data_protection_act(self):
        rows = [r for r in self.review if r["target_code"] == "I0050021" and r["target_article"] == "27"]
        self.assertTrue(rows)
        self.assertTrue(all(r["review_track"] == "check_effective_provisions" and
                            "target_effect_date_unspecified" in r["time_flags"] and
                            "行政院" in r["target_effective_text"] for r in rows))

    def test_repeal_with_surviving_text_is_separate(self):
        row, = [r for r in self.review if r["source_code"] == "D0050211"]
        self.assertEqual((row["article_status"], row["review_reason"]), ("present", "repealed_statute"))
        self.assertTrue(row["target_text"])
        self.assertIn("target_repeal_timing", row["time_flags"])
