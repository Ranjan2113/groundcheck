import csv
import json
from time import perf_counter
from checker import ROOT, check, engine


def evaluate(mode):
    rows = []
    start = perf_counter()
    with (ROOT / "heldout.tsv").open(encoding="utf8") as file:
        for case in csv.DictReader(file, delimiter="\t"):
            source = case.pop("reference")
            for expected, claim in case.items():
                result = check(source, claim, mode=mode)["claims"]
                assert len(result) == 1
                rows.append(dict(expected=expected, reference=source, **result[0]))
    errors = [r for r in rows if r["expected"] != r["verdict"]]
    f1 = []
    for label in ("supported", "contradicted", "unsupported"):
        hits = sum(r["expected"] == r["verdict"] == label for r in rows)
        total = sum((r["expected"] == label) + (r["verdict"] == label) for r in rows)
        f1.append(2 * hits / total)
    return dict(total=len(rows), correct=len(rows)-len(errors), macro_f1=sum(f1)/3,
                false_support=sum(r["verdict"] == "supported" for r in errors) /
                              sum(r["expected"] != "supported" for r in rows),
                seconds=round(perf_counter()-start, 3), errors=errors)


if __name__ == "__main__":
    engine()
    report = {m: evaluate(m) for m in ("lexical", "hybrid")}
    (ROOT / "web/results.json").write_text(json.dumps(report, indent=2), encoding="utf8")
    print(report["hybrid"])
