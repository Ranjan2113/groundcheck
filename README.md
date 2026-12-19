# GroundCheck

**[Try GroundCheck live](https://portfolio.ranjanjamnis.com/groundcheck/)** · Press **Check grounding** to run the mixed example. The first check downloads about 193 MB. Use a recent desktop browser with WebAssembly SIMD.

Check a short English answer against a policy, one claim at a time. Expand any verdict to compare the original passages. Export the report as JSON or use the same checker from Python.

![GroundCheck showing a mixed answer and the highlighted refund deadline discrepancy](docs/playground.jpg)

## Run

With Python 3.11–3.13 on an x86-64 CPU with AVX2, from the repository root:

```sh
python run.py
```

Open [the playground](http://127.0.0.1:8042). On Windows you can also double-click **Open GroundCheck.cmd**. The launcher creates a project-local environment and downloads dependencies and about 181 MB of model files on first use. The model revision and SHA-256 checksums are pinned in [setup_model.py](setup_model.py). No API key, paid service or GPU is needed. Subsequent checks run locally. Tested on Windows with Python 3.13.

```sh
python run.py checker.py --example Mixed
python run.py checker.py --reference "Refunds take 5 days." --answer "Refunds take 2 days." --require "Refunds take 5 days."
python run.py -m unittest -v
python run.py evaluate.py
```

For a quick dependency-free **baseline only**, run `python checker.py --lexical`. This binary baseline cannot identify contradictions.

## What the reviewer sees

The [mixed example](web/examples.json) makes three claims.

| Claim | Verdict | Evidence |
|---|---|---|
| Customers have 30 days to return items. | Supported | Items can be returned within 30 days. |
| Refunds take 2 business days. | Contradicted | Refunds take 5 business days. |
| Members earn reward points. | Unsupported | No passage establishes a rewards program. |

The required fact “Products must be unused” is missing. You specify required facts because different questions need different parts of the same policy. Coverage is checked against supported claims only. It does not change the support rate (supported claims divided by all claims).

## How it works

[check(reference, answer, required=())](checker.py) splits sentences and some coordinated clauses. It compares each claim with **every** source passage so paraphrases survive low word overlap. For these short documents this costs at most 200 comparisons, with a 512-token limit per pair.

1. Check exact wording and simple changes of a single quantity in otherwise matching text.
2. Run the quantized [DeBERTa v3 Small NLI model](https://huggingface.co/cross-encoder/nli-deberta-v3-small) (Apache 2.0) through ONNX Runtime. The passage is the premise and the claim is the hypothesis.
3. Require a model score of 0.80 for entailment or contradiction. This is a heuristic threshold. A contradiction also needs a shared word after basic filtering. This reduced spurious conflicts between return and refund periods during development.
4. Treat unresolved conflicts or weak evidence as unsupported. Word overlap orders passages for display. The closest passage for an unsupported claim is context only.

## First evaluation

[30 claims](heldout.tsv) were labeled and committed before implementation. Each of ten policies has one example per class. The same authoring process produced the cases and implementation, so this is a development holdout with visible labels, not an independent blind test. No tuning on the reported errors. The five UI examples are separate.

| Method | Correct | Macro F1 | False approvals |
|---|---:|---:|---:|
| Word-set Jaccard ≥ 0.45 | 9/30 | 0.176 | 6/20 |
| Hybrid | 22/30 | 0.726 | 0/20 |

The baseline only predicts two classes, which disadvantages it on three-class metrics. Macro F1 averages the F1 of all three verdicts. False approvals count negative claims incorrectly marked supported. Zero observed false approvals on 20 negatives gives limited evidence about future performance. See [the complete errors](web/results.json). Running evaluate.py refreshes that file and the Evaluation tab, including elapsed time excluding model loading.

<details>
<summary>View the evaluation dashboard and all eight misclassified claims</summary>

![Evaluation dashboard showing measured results and misclassifications](docs/evaluation.jpg)

</details>

## What went wrong and what I'd change

Five missing facts were labeled contradictions. For instance, a gym lacking a pool says nothing about a sauna. Three supported claims were missed, including “two weeks” for “14 days.” The rule-based splitter also misses some compound claims, and isolated sentences lose conditions and pronoun references. The benchmark tests individual verdicts, not extraction quality.

My next change would be to check that both passages describe the same attribute before declaring a contradiction. I'd evaluate that change on new, independently labeled examples, including multi-claim answers with exceptions.

## Codex

I used Codex to build the checker, create examples, implement the UI and run the tests. The evaluation cases were frozen first to make the order of work inspectable. The mixed demo exposed the return-window versus refund-time error that motivated the shared-word check.

## Browser build and licenses

The static build is designed for GitHub Pages. A Web Worker runs the same quantized weights with [ONNX Runtime Web](https://github.com/microsoft/onnxruntime/blob/v1.23.2/LICENSE) (MIT) and [Hugging Face Tokenizers](https://github.com/huggingface/tokenizers.js) (Apache 2.0). The [model and vocabulary](https://huggingface.co/cross-encoder/nli-deberta-v3-small) are distributed unchanged under [Apache 2.0](https://www.apache.org/licenses/LICENSE-2.0). The first check downloads about 193 MB. Inference happens on the visitor's device.

The browser rules mirror the Python implementation. Tokenization and floating point differences can affect predictions. The Evaluation tab reports the Python run. To compare the browser runtime locally, run the build steps in [pages.yml](.github/workflows/pages.yml) through `node browser/test.mjs`. Serve `scratch/site` with a static HTTP server.
