# Which relevance judge the DM service runs (epic 18, story 18.2)

**Status: undecided.** Nothing below changes the DM service. It runs the current judge until the owner fills in the choice and a later change makes it.

## Candidates

All run offline in `python -m dm.judge_eval`, on the same labelled messages in the same order, with the measures of story 18.1.

1. `current`: the judge the DM service runs (extractor model, one message, one call).
2. `context`: the current prompt, given the previous three messages as quoted data (items without `context` get none).
3. `samples`: three samples of the current judge; any disagreement counts as unsure.
4. `larger`: the current prompt on the larger tier (the narrator model, narrator prices).
5. `jev`: Jev, only when `JEV_API_KEY` is set and the owner has read its terms. Its request shape is unverified against the real service.

## Error-cost weights

Set in `ERROR_WEIGHTS` in `services/dm/src/dm/judge_eval.py`.

| Error | Meaning | Weight |
|-------|---------|--------|
| wrong "dropped" | a game message called off-topic | 3 |
| wrong "kept" | an off-topic message called game | 1 |
| wrong "unsure" | a game or off-topic message called unsure | 0.5 |

A message labelled unsure costs nothing whatever the judge says. A failed call counts as unsure.

## Numbers

Run the harness on a labelled file of real talk (`services/dm/labelled/`, never committed) and paste the comparison table here. Do not paste message text.

- Date run, number of messages, labelled by: _to fill in_
- Jev terms read: yes / no (_to fill in_; a Jev row is meaningless unless yes)
- Whether the Haiku response carries log probabilities (the harness prints this): _to fill in_

```
(paste the comparison table here)
```

## Choice

**Undecided.** Fill in: the chosen judge, the reason from the numbers (error cost, share asked, cost, latency), and what must change in the DM service.

## Consequences

_To fill in once chosen._
