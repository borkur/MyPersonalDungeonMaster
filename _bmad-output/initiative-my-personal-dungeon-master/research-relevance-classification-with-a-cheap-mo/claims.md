---
topic: Relevance classification of table messages with a cheap model and Jev
type: technical
decision: Keep the Haiku-class judge, switch model, or change the unsure threshold
preset: standard
created: 2026-12-22T12:53
---

- (decision) Plan approved 2026-12-22: Part A codebase read; Part B web (Haiku/Sonnet/Opus tiers, Jev from TypeSafe AI vendor claims, calibration and unsure threshold, test set design); standard preset, normal validation, select shape
- (source) Part A digest: repo code, tests, ADRs read 2026-12-22 (digests/codebase-r1-1.md)
- (source) x
- (source) Part A: repository relevance judge, tests and ADRs at HEAD e8cce5e, read 2026-12-22 (digests/codebase-r1-1.md)
- (event) Correction: the source entry reading 'x' above is a mistaken entry from a malformed command, not a source; the two Part A source lines are duplicates of one source.
- (source) Part B2: arXiv papers and Anthropic docs on small-model classification, abstention, logprobs and test-set sizing, accessed 2026-12-22 (digests/small-models-r1-1.md)
- (source) Part B3: Anthropic pricing, models, caching and structured-output pages plus Google and OpenAI pricing, accessed 2026-12-22, undated (digests/claude-tiers-r1-1.md)
- (source) Part B2: arXiv papers and Anthropic docs on small-model classification, abstention, logprobs and test-set sizing, accessed 2026-12-22 (digests/small-models-r1-1.md)
- (source) Part B3: Anthropic pricing, models, caching and structured-output pages plus Google and OpenAI pricing, accessed 2026-12-22, undated (digests/claude-tiers-r1-1.md)
- (claim) ref=[1] status=unverified class=documentation pub=2026-12 — Anthropic Messages API request has no logprobs parameter; response schema unchecked
- (claim) ref=[2] status=unverified class=preprint pub=2024-12 — Verbalized LLM confidence is overconfident at every model size; untested on chat classification
- (claim) ref=[3] status=verified class=documentation pub=2026-12 — Haiku 5.5 costs 0.10 per MTok input and 0.50 output; about 2 cents per 500-message session without caching
- (claim) ref=[4] status=verified class=documentation pub=2026-12 — Prompt caching needs at least 512 tokens; a 300-token system prompt is silently uncached
- (source) Part B1: TypeSafe docs (docs.typesafe.ai), the Jev launch post and search summaries of independent coverage, accessed 2026-12-22 (digests/jev-r1-1.md)
- (claim) ref=[5] status=unverified class=vendor-claim pub=2026-09 — Jev returns a probability for each custom label via a Choice question; confidence is derived from the spread of the probabilities and is not a verified correctness rate
- (claim) ref=[6] status=unverified class=vendor-claim pub=2026-09 — Jev latency is 70 to 500 ms and input costs 0.042 dollars per MTok; vendor benchmarks, no independent reproduction found
- (claim) ref=[7] status=unverified class=vendor-claim pub=2026-09 — The only Jev short-chat evidence is a 29-message hand-written sample with no precision or recall
