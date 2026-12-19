"""Local inference for short English policies. No network calls."""
import argparse
import json
import re
from functools import lru_cache

from setup_model import ROOT

EXAMPLES = json.loads((ROOT / "web/examples.json").read_text(encoding="utf8"))
BOUNDARY = r"(?<=[.!?])\s+|[\n;]+|,\s+(?:and |but )?(?=\w+ (?:is|are|can|must|will|takes?|costs?)\b)|\s+(?:and|but) (?=\w+ (?:is|are|can|must|will|takes?|costs?)\b)"


def split(text):
    return [p.strip() for p in re.split(BOUNDARY, text, flags=re.I) if p.strip()]


def words(text):
    return set(re.findall(r"\w+", text.lower()))


def overlap(a, b):
    left, right = words(a), words(b)
    return len(left & right) / max(1, len(left | right))


@lru_cache(maxsize=1)
def engine():
    import onnxruntime as ort
    from tokenizers import Tokenizer
    options = ort.SessionOptions()
    options.intra_op_num_threads = 4
    model = ROOT / "model"
    return (Tokenizer.from_file(str(model / "tokenizer.json")),
            ort.InferenceSession(str(model / "model_quint8_avx2.onnx"), options,
                                 providers=["CPUExecutionProvider"]))


def infer(source, claim):
    import numpy as np
    tokenizer, session = engine()
    pair = tokenizer.encode(source, claim)
    if len(pair.ids) > 512:
        raise ValueError("Split long sentences into shorter passages (512 tokens per pair).")
    logits = session.run(None, {"input_ids": np.array([pair.ids], dtype=np.int64),
                                "attention_mask": np.array([pair.attention_mask], dtype=np.int64)})[0][0]
    scores = np.exp(logits - logits.max())
    return scores / scores.sum()  # contradiction, entailment, neutral


QUANTITY = re.compile(r"[$€£₹]?\d+(?:,\d{3})*(?:\.\d+)?(?:%|\s+(?:business |calendar )?(?:days?|hours?|weeks?|months?|years?))?", re.I)


def compare(source, claim):
    a, b = source.lower(), claim.lower()
    if a.strip(".") == b.strip("."):
        return "supported", "Direct match in the reference."
    x, y = QUANTITY.findall(a), QUANTITY.findall(b)
    if len(x) == len(y) == 1 and x != y:
        frames = [QUANTITY.sub("#", t).strip(".") for t in (a, b)]
        units = [re.sub(r"[\d.,]", "", v).rstrip("s") for v in (x[0], y[0])]
        if frames[0] == frames[1] and units[0] == units[1] and not re.search(
                r"\b(within|up to|at least|at most|over|under|more|less|about|before|after)\b", a):
            if float(re.search(r"[\d.]+", x[0].replace(",", ""))[0]) != float(re.search(r"[\d.]+", y[0].replace(",", ""))[0]):
                return "contradicted", f"Same wording, different value ({x[0]} vs {y[0]})."
    conflict, support, _ = infer(source, claim)
    if support >= .80:
        if y and x and x != y:
            return "unsupported", "The quantities differ. Check units and scope manually."
        return "supported", "The local inference model finds that this passage implies the claim."
    # A different number in an unrelated policy clause can fool NLI.
    stop = set("the is are a an within for of in to and or may must can be have has days day hours weeks business calendar customers".split())
    shared = {w.rstrip("s") for w in words(a) if w.isalpha()} & {w.rstrip("s") for w in words(b) if w.isalpha()}
    if conflict >= .80 and shared - stop:
        return "contradicted", "The local inference model finds a conflict with this passage."
    return "unsupported", "No passage clearly establishes or contradicts this claim."


def verify(sources, claim, mode):
    closest = max(sources, key=lambda s: overlap(s, claim), default="")
    if mode == "lexical":
        label = "supported" if overlap(closest, claim) >= .45 else "unsupported"
        return dict(claim=claim, verdict=label, evidence=closest, reason="Word overlap baseline.")
    decisions = {}
    for passage in sorted(sources, key=lambda s: overlap(s, claim), reverse=True):
        label, reason = compare(passage, claim)
        decisions.setdefault(label, (passage, reason))
    if "supported" in decisions and "contradicted" in decisions:
        return dict(claim=claim, verdict="unsupported", evidence=decisions["supported"][0],
                    reason="Conflicting evidence. Review also: " + decisions["contradicted"][0])
    for label in ("supported", "contradicted"):
        if label in decisions:
            passage, reason = decisions[label]
            return dict(claim=claim, verdict=label, evidence=passage, reason=reason)
    return dict(claim=claim, verdict="unsupported", evidence=closest,
                reason=decisions.get("unsupported", ("", "No evidence."))[1])


def check(reference, answer, required=(), mode="hybrid"):
    sources, claims = split(reference), split(answer)
    if not sources:
        raise ValueError("Provide a reference document.")
    if len(claims) * (len(sources) + len(required)) > 200:
        raise ValueError("Use shorter inputs (maximum 200 comparisons).")
    rows = [verify(sources, c, mode) for c in claims]
    grounded = [r["claim"] for r in rows if r["verdict"] == "supported"]
    missing = [f for f in required if verify(grounded, f, mode)["verdict"] != "supported"]
    return dict(mode=mode, claims=rows, missing=missing,
                support_rate=sum(r["verdict"] == "supported" for r in rows) / len(rows) if rows else None)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--example", choices=EXAMPLES, default="Mixed")
    parser.add_argument("--reference")
    parser.add_argument("--answer")
    parser.add_argument("--require", action="append", default=[])
    parser.add_argument("--lexical", action="store_true")
    args = parser.parse_args()
    if (args.reference is None) != (args.answer is None):
        parser.error("Supply both --reference and --answer.")
    data = EXAMPLES[args.example] if args.reference is None else dict(
        reference=args.reference, answer=args.answer, required=args.require)
    print(json.dumps(check(**data, mode="lexical" if args.lexical else "hybrid"), indent=2))
