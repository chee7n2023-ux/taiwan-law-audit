"""Screen explicit enabling citations in a matched pair of official Taiwan XML snapshots."""
import argparse
import collections
import json
import re
from pathlib import Path

import audit
import audit_v02 as refs


DECLARATION = re.compile(
    r"^本(?:辦法|(?:收費|認定)?標準|(?:施行)?細則|規則|準則|規程|綱要|要點|規定)"
    r"(?:\((?:以下|下)稱本[^()]{1,12}\))?(?:係)?依(?:據|照)?(?P<body>.+?)"
    r"(?:之規定|規定)?[,]?(?:特)?(?:訂定|制定)(?:之)?$"
)
ALIAS = re.compile(r"\((?:以下|下)(?:簡稱|稱)[^()]{1,20}\)")
JOIN = re.compile(r"(?:並依|及依|、|,|及|與|暨|或)")
TIME = re.compile(r"修正前|廢止前|施行前|仍適用|繼續適用|過渡|施行期間|施行期限|施行至|適用至|有效期間|溯及")
FIELDS = ("source_code", "source_article", "source_name", "source_url", "source_text",
          "target_code", "target_article", "qualifier", "target_name", "target_url",
          "target_text", "article_status", "time_flags", "source_time_evidence", "source_changed", "target_changed",
          "source_effective", "target_effective", "source_effective_text", "target_effective_text",
          "review_reason", "review_track")
EDGE_FIELDS = ("source_code", "source_article", "target_code", "target_article",
               "qualifier", "article_status", "time_flags", "review_reason", "review_track")


def parse_body(body, matcher, names):
    """Consume the entire basis list or abstain. One edge per explicit article."""
    titles = {start: (end, name) for start, end, name in matcher.matches(body)}
    edges = []
    pos = 0
    target = None
    while pos < len(body):
        if pos in titles:
            pos, name = titles[pos]
            if len(names[name]) != 1:
                return [], "ambiguous_title"
            target = next(iter(names[name]))
            alias = ALIAS.match(body, pos)
            if alias:
                pos = alias.end()
        if target is None:
            return [], "unresolved_title"
        article = refs.TOKEN.match(body, pos)
        if not article:
            return [], "unsupported_citation"
        if any(ch in article[1] for ch in "至~～"):
            return [], "range"
        numbers = re.split(r"[、,及與或]", article[1])
        pos = article.end()
        start = pos
        while True:
            qual = refs.QUAL.match(body, pos)
            if not qual:
                break
            pos = qual.end()
            join = JOIN.match(body, pos)
            if join and refs.QUAL.match(body, join.end()):
                pos = join.end()
        qualifier = body[start:pos]
        for i, number in enumerate(numbers):
            last = i == len(numbers) - 1
            if last and article[2]:
                number += "之" + article[2]
            edges.append((target, audit.key(number), qualifier if last else ""))
        if pos == len(body):
            return edges, ""
        join = JOIN.match(body, pos)
        if not join or join.end() == len(body):
            return [], "range" if body[pos] in "至~～" else "unsupported_citation"
        pos = join.end()
    return [], "unsupported_citation"


def time_flags(source, target, date, text, time_context):
    flags = []
    for who, law in (("source", source), ("target", target)):
        if law["effective"] == "99991231":
            flags.append(who + "_effect_date_unspecified")
        elif audit.uncertain(law, date):
            flags.append(who + "_future_effect")
        if law["effective_text"]:
            flags.append(who + "_effect_note")
    if target["status"]:
        flags.append("target_repeal_timing")
    if TIME.search(text) or time_context:
        flags.append("source_time_clause")
    return "|".join(flags)


def review_track(reasons, flags):
    if not reasons:
        return ""
    if any("effect" in flag for flag in flags.split("|")):
        return "check_effective_provisions"
    if "repealed_statute" in reasons:
        return "check_repeal_and_transition"
    if "source_time_clause" in flags:
        return "check_source_time_clause"
    return "check_article_history"


def classify_nonbasis(text, start):
    if re.search(r"準用$", text[:start]):
        return "application_by_reference"
    return "other_reference"


def scan(laws, date):
    names = audit.names_index(laws)
    matcher = audit.Matcher(names)
    # Multiple records under one number must not select an arbitrary target.
    articles = collections.defaultdict(list)
    for law in laws.values():
        if law["nature"] == "法律":
            for article in law["articles"]:
                articles[law["code"], article["key"]].append(article)
    rows, gaps = [], []
    counts = collections.Counter()
    for code, source in sorted(laws.items()):
        if source["nature"] != "命令" or source["status"]:
            continue
        counts["source_orders"] += 1
        time_context = next((a["label"] + " " + clause.strip()
                             for a in source["articles"] if not a["deleted"]
                             for clause in re.split(r"[。；;]", a["text"])
                             if TIME.search(audit.norm(clause))), "")
        for article in source["articles"]:
            if article["deleted"]:
                continue
            for raw in re.split(r"[。；;]", article["text"]):
                text = audit.norm(raw)
                if not text:
                    continue
                declaration = DECLARATION.fullmatch(text)
                if not declaration:
                    # These are occurrence counts for named article citations, never basis edges.
                    if "第" in text:
                        for start, end, name in matcher.matches(text):
                            if (refs.TOKEN.match(text, end) and len(names[name]) == 1
                                    and laws[next(iter(names[name]))]["nature"] == "法律"):
                                counts[classify_nonbasis(text, start)] += 1
                    continue
                counts["declaration_sentences"] += 1
                edges, gap = parse_body(declaration["body"], matcher, names)
                if gap:
                    gaps.append(dict(source_code=code, source_article=article["label"], reason=gap,
                                     source_text=raw.strip(), source_url=source["url"]))
                    continue
                for target_code, number, qualifier in dict.fromkeys(edges):
                    target = laws[target_code]
                    if target["nature"] != "法律":
                        counts["non_statute_basis_edges"] += 1
                        continue
                    matches = articles[target_code, number]
                    if len(matches) > 1:
                        status = "ambiguous_article"
                    elif not matches:
                        status = "missing_article"
                    elif matches[0]["deleted"]:
                        status = "deleted_article"
                    else:
                        status = "present"
                    reasons = []
                    if target["status"]:
                        reasons.append("repealed_statute")
                    if status != "present":
                        reasons.append(status)
                    flags = time_flags(source, target, date, text, time_context)
                    row = dict(source_code=code, source_article=article["label"], source_name=source["name"],
                               source_url=source["url"], source_text=raw.strip(), target_code=target_code,
                               target_article=number, qualifier=qualifier, target_name=target["name"],
                               target_url=target["url"], target_text="\n".join(a["text"] for a in matches),
                               article_status=status, time_flags=flags,
                               source_time_evidence=time_context, source_changed=source["changed"], target_changed=target["changed"],
                               source_effective=source["effective"], target_effective=target["effective"],
                               source_effective_text=source["effective_text"], target_effective_text=target["effective_text"],
                               review_reason="|".join(reasons), review_track=review_track(reasons, flags))
                    rows.append(row)
    return rows, gaps, counts


def run(paths, out):
    laws, date, _, hashes = audit.load(paths)
    rows, gaps, counts = scan(laws, date)
    candidates = [row for row in rows if row["review_reason"]]
    summary = dict(rule_version="explicit-basis-v1", snapshot=date.isoformat(), input_sha256=hashes,
                   counts=dict(sorted(counts.items())), basis_edges=len(rows),
                   orders_with_edges=len({r["source_code"] for r in rows}), review_edges=len(candidates),
                   review_orders=len({r["source_code"] for r in candidates}),
                   review_reason_combinations=dict(sorted(collections.Counter(r["review_reason"] for r in candidates).items())),
                   review_tracks=dict(sorted(collections.Counter(r["review_track"] for r in candidates).items())),
                   unparsed_declarations=len(gaps))
    out.mkdir(parents=True, exist_ok=True)
    audit.write_csv(out / "edges.csv", ({k: r[k] for k in EDGE_FIELDS} for r in rows), EDGE_FIELDS)
    audit.write_csv(out / "candidates.csv", candidates, FIELDS)
    audit.write_csv(out / "unparsed.csv", gaps, ("source_code", "source_article", "reason", "source_text", "source_url"))
    (out / "summary.json").write_text(json.dumps(summary, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return summary


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("laws_zip", type=Path)
    parser.add_argument("orders_zip", type=Path)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    print(json.dumps(run([args.laws_zip, args.orders_zip], args.out), ensure_ascii=False, indent=2))
