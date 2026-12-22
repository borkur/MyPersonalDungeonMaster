---
title: 'Technical research: relevance classification of table messages with a cheap model, and Jev'
type: 'technical'
topic: 'Can a cheap model (Haiku class, or Jev) sort table messages into game, off-topic or unsure?'
decision: 'Keep the Haiku-class judge, switch model, or change the unsure threshold'
source: 'repository at e8cce5e plus web research, accessed 2026-12-22'
status: complete
preset: 'standard'
validation: 'normal'
created: '2026-12-22'
updated: '2026-12-22'
---

# Technical research: relevance classification with a cheap model, and Jev

**Decision this research serves:** keep the Haiku-class judge, switch model, or change the unsure threshold.

## Summary

- **Keep the current judge for now.** Haiku 5.5 costs about two cents per 500-message session [3], so price is not the problem. Nothing here shows a better model, and nothing shows the current one is bad. Nobody has measured it.
- **The real gap is measurement.** The only quality evidence is 17 hand-written examples with an all-or-nothing assertion, and the judge's verdict, model and prompt version are not stored [A].
- **Jev is promising for the "unsure" part but unproven.** It returns a probability per custom label [5], which fits an unsure threshold better than asking an LLM to say "unsure". All its numbers are the vendor's own [6, 7], it is hosted only and early access, and it adds a second vendor. I would test it, not adopt it.
- **The unsure threshold is not a threshold.** Today "unsure" is the model's own word, or any failure [A]. Research finds verbalized confidence overconfident [2] and no standalone abstain signal reliable [B2].
- **Next step is a small labelled set from real play.** About 150 messages per class would give roughly plus or minus 5 points [B2], then compare options on it.

## A. How it works today (repository)

Source: code, tests and decision records at commit e8cce5e, read 2026-12-22 (`digests/codebase-r1-1.md`).

- One model call per shared message, in the background. The model sees only that one message: no speaker, no recent messages [A]. It answers `relevant`, `not_relevant` or `unsure` as JSON. No examples in the prompt.
- Unsure, or any failure (timeout, bad or fenced JSON, outage), makes the DM ask the speaker in the side chat. An outage would therefore ask the table a question for every message.
- Verdicts become `kept`, `dropped` or `asked`; the model's own verdict is not stored, only the outcome. The human answers exist only for the messages the judge was unsure about, which are the hard ones.
- Tests prove the plumbing with a fake model. `test_relevance_live.py` has 17 labelled examples (7 game, 7 off-topic, 3 ambiguous) and 2 injection strings, expects zero mistakes, reports no accuracy and runs once.
- Terse replies such as "I'll take it" or "ok that was brutal" depend on the previous message, which the judge never sees. Expect these to be the main errors.

## B. Cost and speed

Prices as fetched on 2026-12-22 from Anthropic's pricing page, which shows no date, so confirm before relying on them [3].

| Tier | Input / output per million tokens | Cost per 500-message session, uncached |
| --- | --- | --- |
| Haiku 5.5 | $0.10 / $0.50 | about $0.02 |
| Sonnet 5.6 | $2 / $10 | about $0.39 |
| Opus 5.6 | $4 / $20 | about $0.78 |

- Estimate: 340 input and 10 output tokens per message. It ignores thinking tokens and a possible 30 percent token-count increase on newer models.
- Caching does nothing at the current prompt size: the minimum is 512 tokens and the prompt is about 150 [4]. The batch discount does not matter at these sums.
- Anthropic gives latency only as labels (Haiku "Fastest"). No absolute figure found.
- Separate from model price: the existing decision record says Cloud Run's always-on CPU bills the instance for its whole lifetime. I did not compare that cost with the model calls.

## C. Is a cheap model good enough?

- **No head-to-head figure exists** for Haiku-class models on chat relevance. This is a gap, not a result [B2].
- **Small fine-tuned encoders** often match prompted LLMs on standard text classification at far lower cost [B2], but need thousands of labels. A later option, not a first move.
- **Context:** evidence on adding previous messages is mixed [B2]. Test with and without the last few messages on your own set.
- **Unsure signal:** Anthropic's request has no logprobs parameter (response not checked) [1]. Verbalized confidence is overconfident [2]. Combining it with a few repeated samples worked best on QA tasks, not on chat [B2]. Cheap to try: sample three times and treat disagreement as unsure.

## D. Jev

All of this is vendor material unless marked otherwise (`digests/jev-r1-1.md`).

- **What it is:** a hosted model from TypeSafe AI that returns typed answers with a probability per option, in one call, with a stated latency of 70 to 500 ms and input at $0.042 per million tokens [5, 6].
- **Fit:** a three-label choice with probabilities, or a yes/no "is this about the game" question with a confidence threshold. The docs suggest this pattern, with low-confidence cases going to a human.
- **Caveats the vendor states:** the confidence is derived from the probability spread and is not a verified correctness rate. Output values can change between releases. It reads instructions literally. The post admits pricing may be subsidised and that its benchmarks lean toward the big labs' models.
- **Evidence:** no independent accuracy or calibration test found. The only short-chat example is a 29-message hand-written sample with no precision or recall [7]. The independent items rest on search summaries I could not open.
- **Injection:** TypeSafe's own limitations page reportedly warns that text arguing for a label can move the answer. Players type these messages.
- **Access and privacy:** the docs show a console key, but waitlist status is unconfirmed. Default data retention was not read. Publication date shows both Sep 15 and Dec 18, 2026.

## E. The unsure threshold

Today's rule is reasonable as a first cut: when the model says unsure, ask. Its weaknesses:
- It cannot be tuned, because there is no score.
- Every failure also asks the table, so an outage looks like lots of unsure messages.
- Unsure is asked of the speaker, not the table, so the cost of a wrong "unsure" is a nuisance, while a wrong "dropped" is only an italic marker today (decision record). That makes unsure cheap to over-use for now. This changes when epic-campaign-memory starts reading the marker.

## F. Proposed test (next step, no code changed)

1. **Store what the judge decided.** Keep the model's verdict, model id and prompt version with each message. That is a small change and the prerequisite for any comparison.
2. **Build a labelled set from your own play.** Collect messages from real sessions, about 150 per class (game, off-topic, unsure). The unsure class is rare, so oversample it. Have two people label a subset and report agreement.
3. **Run the options on the same set:** the current prompt; the same with the last three messages added; three samples with disagreement as unsure; Jev if access works; a larger tier as a ceiling.
4. **Measure:** per-class precision and recall with intervals, how many messages each option asks about, and a cost for each kind of error. Count a false "dropped" as worse than a false "kept", and a false "unsure" as a nuisance.
5. **Decide:** switch only if another option is clearly better on error or asking volume at acceptable cost.

## Open questions

- Is Jev's access open to a new account, and what is its default data retention? Needs a sign-up and the data agreement.
- Does Anthropic's response carry logprobs for Haiku 5.5? The request side shows none; the response was not checked.
- How well does the judge do on real table talk? Only the labelled set can answer this.

## Sources

| Ref | Source | Publisher | Date | Class |
| --- | --- | --- | --- | --- |
| A | Repository code, tests and decision records at e8cce5e | this project | read 2026-12-22 | project evidence about the code |
| B2 | arXiv papers on LLM confidence, abstention, encoders vs LLMs and test-set sizing (see `digests/small-models-r1-1.md`) | arXiv | 2024 to 2026 | preprints, from snippets |
| 1 | Anthropic Messages API reference | Anthropic | undated | documentation |
| 2 | arXiv 2412.14737 and related | arXiv | Dec 2024 | preprint |
| 3, 4 | Anthropic pricing, models and prompt caching pages | Anthropic | undated, read 2026-12-22 | documentation |
| 5, 6, 7 | TypeSafe docs and the Jev launch post | TypeSafe AI | Sep 15 or Dec 18, 2026 | vendor claims |

Digests: `digests/codebase-r1-1.md`, `small-models-r1-1.md`, `claude-tiers-r1-1.md`, `jev-r1-1.md`. Ledger: `claims.md`.
