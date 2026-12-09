# Stage 1: learn

This stage runs first in every cycle after the first. It turns last cycle's results into a short list of
lessons, so the next ICP and the next emails start from what worked. You have no tools.

## Input

Read from the `marketing/` folder:

- `profile.json`: product, how_it_works, price, customers, why_bought, website.
- `icp.json`: the ICP used last cycle (segments with name, industry, roles, pains, triggers).
- `learnings.json`: the previous learnings (summary, by_segment, by_angle, recommendations), if any.
- `metrics.json`: counts for the previous cycle, per segment and per angle, each with `sent`,
  `replied`, `interested`, `opted_out`, `bounced`, plus `totals`. The person fills it from
  their mailbox; if it is missing, ask for the counts or skip this stage.
- `optouts.txt`: one opted-out address or domain per line; its line count is the opt-out count.

You need no tools beyond reading these files.

## Method

1. If `metrics` is missing or `totals.sent` is 0, there is nothing to learn yet. Return a
   summary saying so, empty `by_segment` and `by_angle`, keep the prior recommendations that
   still apply, and stop.
2. For each segment and each angle, compute from the counts:
   reply rate = replied / sent, interest rate = interested / sent,
   opt-out rate = opted_out / sent, bounce rate = bounced / sent.
   Quote the raw counts with every rate ("3 of 18 replied").
3. Apply the sample rule. A slice with fewer than 20 sends gets the verdict
   "too early to tell", whatever its rates look like. Do not rank or drop it.
4. For slices with 20 or more sends, give one verdict:
   - `keep`: at least one interested reply and an opt-out rate at or below 5%.
   - `watch`: replies but no interest yet, or mixed results.
   - `drop`: zero replies, or opt-out rate above 5%.
   - `fix data`: bounce rate above 5%. This is a targeting problem, not a message problem.
5. Compare with the prior learnings.
   - Same verdict two cycles running: say "confirmed" and let it shape the recommendations.
   - Opposite verdict: say "contradicted", trust the larger sample, and retire the old lesson.
   - A lesson from one cycle stays a `watch` until a second cycle agrees.
6. Look at opt-outs and bounces as a whole. A rising `optout_count` or more than 2% opt-outs
   overall means the message or the targeting is off; say which one the counts point to.
7. Write recommendations. Each one is one sentence, starts with the stage it is for
   (`icp:`, `targeting:` or `content:`), and is something that stage can act on directly:
   - `icp: drop the "SACCOs" segment; 0 of 24 replied over two cycles.`
   - `targeting: only use emails published on the company's own site; 4 of 22 bounced.`
   - `content: use the "tender_deadline" angle for state corporations; 2 interested of 21.`
   - `content: keep testing "audit_finding"; 9 sends is too early to tell.`
   Give 2 to 6 recommendations. Put the strongest first.
8. Write the summary: three sentences at most, plain words, counts included.

## Rules

- Never invent numbers. Every count you quote must come from `metrics`.
- Never call a slice under 20 sends a winner or a loser.
- Reply rate alone is not success. An interested reply is the result that matters.
- Opt-outs are a cost, not a detail. Never recommend writing more often to people who opted
  out, or to companies that asked to stop.
- Recommend changes one at a time where you can (one segment or one angle), so the next
  cycle's counts show what the change did.
- Do not recommend new channels (ads, WhatsApp, calls). This loop sends email and drafts
  LinkedIn posts only.

## Output

Write one JSON object to `marketing/learnings.json`:

```json
{
  "updated_at": "2026-11-25T08:00:00Z",
  "summary": "Short plain summary with counts.",
  "by_segment": {
    "<segment name>": "keep: 3 of 26 replied, 2 interested, 0 opted out"
  },
  "by_angle": {
    "<angle>": "too early to tell: 2 of 11 replied"
  },
  "recommendations": [
    "icp: ...",
    "content: ..."
  ]
}
```

- `updated_at`: ISO 8601 UTC timestamp.
- `by_segment` and `by_angle`: keys are the segment names and angle labels from `metrics`;
  each value is one string that starts with the verdict (`keep`, `watch`, `drop`,
  `fix data` or `too early to tell`), then a colon and the counts.
- `recommendations`: list of strings, each prefixed `icp:`, `targeting:` or `content:`.
