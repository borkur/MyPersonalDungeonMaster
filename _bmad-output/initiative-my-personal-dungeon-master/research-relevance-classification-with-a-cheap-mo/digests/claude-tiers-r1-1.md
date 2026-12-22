# Digest: Claude tier price, latency, features and cost estimate (round 1)

Researcher: web assistant, accessed 2026-12-22. No page showed a publication or last-updated date, so every price is "as fetched" and may be stale; confirm before committing.

1. Price per million tokens (input / 5 min cache write / 1 h cache write / cache read / output), official pricing page (platform.claude.com/docs/en/about-claude/pricing), confidence high: Haiku 5.5, prompts up to 100k: 0.10 / 0.125 / 0.20 / 0.01 / 0.50. Sonnet 5.6: 2 / 2.50 / 4 / 0.10 / 10. Opus 5.6: 4 / 5 / 8 / 0.20 / 20. Fable 5.2: 8 / 10 / 16 / 0.20 / 40. Batch API is 50 percent off input and output and cache multipliers stack with it.
2. Model ids: claude-haiku-5-5 (released 2026-10-07; retirement not before 2027-10-07), claude-sonnet-5-6, claude-opus-5-6, claude-fable-5-2 (listed retirement not before 2027-12-21). Ids are pinned snapshots with no date suffix. No release dates found for Sonnet 5.6 or Opus 5.6. Source: platform.claude.com/docs/en/models/overview. Confidence high.
3. Latency: Anthropic gives only relative labels. Haiku 5.5 "Fastest", Sonnet 5.6 "Fast", Opus 5.6 and Fable 5.2 "Moderate". Haiku 5.5 is described as built for "classification, extraction, and routing". No absolute latency figures found.
4. Prompt caching minimum is 512 tokens for the current models; a shorter prefix is silently uncached. Default lifetime 5 minutes, refreshed free on each hit. Source: platform.claude.com/docs/en/build-with-claude/prompt-caching (first 100k of 168k characters read). Confidence high.
5. Structured outputs: `output_config.format` with a JSON schema is supported on the current models including claude-haiku-5-5; guaranteed to match the schema on Claude 5.5 and earlier, but on later models (implied Sonnet and Opus 5.6) output "might never match", so parse only when stop_reason is end_turn and validate. Changing the schema invalidates the prompt cache. Tool use adds about 286 tokens of system prompt per request. Confidence high.
6. Thinking: Haiku 5.5 has adaptive thinking (not always on) with default effort medium; Sonnet 5.6, Opus 5.6 and Fable have it always on. Output tokens can include thinking tokens unless effort is set low. Docs say to omit temperature, top_p and top_k. Confidence medium to high. max_tokens guidance not retrieved.
7. Logprobs: none found in the native Claude docs; the OpenAI-compatibility page says they are ignored. Confidence medium (absence of evidence).
8. Newer Claude models (4.7 and later) produce about 30 percent more tokens for the same text; estimates below use plain counts and may be low.
9. Alternatives, official pricing pages, undated, medium confidence: Google gemini-2.5-flash-lite 0.10 in / 0.40 out (the unread part of the page may list newer ones); OpenAI gpt-4o-mini 0.15 / 0.60, gpt-5.4-nano 0.20 / 1.25, gpt-6-luna 0.10 / 0.50 (which are current is unclear).

Worked estimate (500 messages per session, 300 token system prompt plus 30 token message plus 10 token output, so 170,000 input and 5,000 output tokens; thinking tokens and the 30 percent inflation ignored):
- No caching: Haiku 5.5 about $0.0195 per session (batch $0.00975); Sonnet 5.6 about $0.39 (batch $0.195); Opus 5.6 about $0.78 (batch $0.39).
- A 300-token system prompt is under the 512-token cache minimum, so caching does nothing as the prompt stands.
- If the prefix were padded to 512 tokens and cached: Haiku about $0.0066, Sonnet about $0.107, Opus about $0.214.
- So Haiku 5.5 costs about two cents per 500-message session; caching and batch change that by fractions of a cent.

Not found: dates on pricing pages; absolute latency; max_tokens guidance for classification; whether Haiku 5.5 can fully disable thinking and what the thinking overhead is on classification; a definitive native logprobs statement.
Leads: Haiku 5.5 prompting guide, structured-outputs classify-content page, effort docs, and the later-models structured-outputs caveat (all under platform.claude.com/docs/en/build-with-claude/).
