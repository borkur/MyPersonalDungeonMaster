# Digest: codebase, how the relevance judge works today (round 1)

Source: repository at HEAD e8cce5e, read 2026-12-22. Project evidence about the code only; not evidence of anything outside it.

- Judge: `services/dm/src/dm/relevance.py` (77 lines); wiring `main.py:152-170, 307-342`. Model id from env `EXTRACTOR_MODEL` (example `claude-haiku-5-5`); Claude is the only provider.
- Call: `llm.py:40-60`: max_tokens 512, timeout 20 s, max_retries 0, no temperature set, no tools, one system prompt plus one user message.
- Prompt (`relevance.py:17-22`): sorts one message as game-related or not; reply is one JSON object `{"verdict": "relevant" | "not_relevant" | "unsure"}`; "Use unsure whenever you cannot tell"; message sent as a JSON-quoted string and never as an instruction. No few-shot examples.
- Input: only the message body (up to 2000 chars). No speaker, no recent messages, no table context.
- Unsure rule: the model's own word "unsure", or any failure (exception, empty or invalid reply, fenced JSON). No confidence score, no threshold.
- Outcomes: relevant -> `kept`; not_relevant -> `dropped`; unsure -> side-chat question to the speaker ("<name> said: ... Was that about the game?"), whose yes or no sets kept or dropped.
- Cost shape: one call per shared (table-scope) message, about 150 tokens of system prompt plus the message in, about 10 tokens out. No batching, no prompt caching, no per-table cap. Whispers are never judged. Runs in a 4-worker background pool after the POST returns; Cloud Run runs with CPU always on (ADR).
- Lost judgments stay `pending` forever (no sweep).
- Tests: unit and integration tests use a scripted fake LLM and prove plumbing only. `tests/test_relevance_live.py` is the only quality evidence: 17 hand-written labelled examples (7 game, 7 off-topic, 3 ambiguous expected "unsure"; includes one Icelandic and one Spanish) plus 2 injection strings; it asserts zero mistakes, reports no accuracy figure, and is a self-described "starter draft". It is skipped without an API key and runs one model once.
- Data for a labelled sample: `message` (body, scope, relevance) and `side_chat_question` (answer boolean from the human speaker). The model's own verdict, model id and prompt version are not stored; verdict, tokens and latency appear only in a structured log with no message id. Human answers exist only for messages the judge was unsure about, which biases that set toward hard cases.
- Gaps: no measured accuracy; no context for terse replies ("I'll take it", "ok that was brutal"); any failure, including an outage, asks the table a question; no judge-versus-human audit possible today.
