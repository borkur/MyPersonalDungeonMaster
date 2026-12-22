# Digest: Jev (TypeSafe AI) as a three-class message classifier (round 1)

Researcher: web assistant, accessed 2026-12-22. Docs pages are vendor documentation (undated). Independent items rest on search-tool summaries only; the underlying pages were not opened.

Documentation (vendor):
1. One call carries a `state` plus named typed `questions` (choice, score, noul true/false, box), answered in parallel and in isolation. docs.typesafe.ai
2. A Choice question takes `instructions` and `criteria` (option name to description), up to 255 options, and returns `choice`, `confidence` and `probabilities` for every option, summing to 1. docs.typesafe.ai/primitives/choice.md
3. `confidence` is derived from the spread of the probabilities; it is not a verified correctness rate, and the page gives no accuracy benchmark.
4. The docs advise against a "none of the above" label and suggest a companion yes/no question, or thresholds on probability, with low-confidence cases routed to a human. This maps onto game, off-topic and unsure (researcher's inference). Pages patterns/noul-screen and patterns/confidence-routing were not read.
5. API: POST https://api.typesafe.ai/v1/systemone, bearer key from the console, model id `jev-latest` (sample `jev-1.14.0`); docs say output values can change between releases. Python and JS SDKs; OpenAPI spec published.
6. The quickstart mentions no waitlist, only a console key; sign-up was not attempted, so access is unconfirmed.
7. The default endpoint routes by location with no residency guarantee; a US-only endpoint costs 1.1x. No rate limits documented on the pages read.
8. Privacy: Master Customer Agreement, Data Processing Agreement (covers retention, not read) and a stated commitment not to train on user data; zero data retention is enterprise-only on request. Default retention unknown.
9. The docs list failure modes: weak at counting, arithmetic, date ordering, multi-hop reasoning and free text; reads instructions literally; "score levels are weak numerically". Context limit not read.
10. The closest cookbook (Twitch chat filter, short noisy chat) reports a median latency of about 0.1 s, but its only evidence is a 29-message hand-written sample with no precision or recall, and it warns real chat may land in the ambiguous middle range and should be tested on your own chat.

Vendor blog (all vendor claims):
11. First "System One" model, early access, a new parallel-sampling architecture trained with a method called RLCD; no parameter count.
12. Latency 70 to 500 ms measured from West Coast laptops, versus 3 to 329 s for frontier LLMs.
13. $0.042 per million input tokens, output free; the post admits it cannot prove this is not subsidised. Benchmarks are TypeSafe's own, use the average of two frontier models as the reference and admit a bias toward OpenAI and Anthropic. No calibration metrics shown. The post says it cannot hallucinate; critics say it can still give a wrong valid value.
14. Publication date is inconsistent: header Sep 15, 2026; page metadata Dec 18, 2026. Sep 15 is likely, not proven.

Independent (from search summaries, low confidence):
15. Hosted only; no open weights mentioned. Vercel AI Gateway lists `typesafe-ai/jev` with a 32k context window (unfetched).
16. A $40M seed round led by DCVC; wide launch coverage that largely repeats the vendor.
17. A Hacker News launch thread is reported with a top critique that it cannot emit an invalid type but can emit a wrong valid value.
18. An informal test by a blogger ("a compliment, not a benchmark"); the vendor's own limitations page warns injected text arguing for a classification "can move the answer", which matters because players type the messages.

Not found: any independent benchmark of accuracy or calibration; any test on short noisy chat or game versus banter text; model size; rate limits, free tier or SLA; confirmed waitlist status.
Leads: docs pages classification_using_confidence, noul-screen, confidence-routing, models, errors, changelog and the DPA; and a test on about 200 of the owner's own labelled messages with a reliability curve.
