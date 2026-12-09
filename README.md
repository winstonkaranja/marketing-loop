# marketing-loop

A Claude Code skill that runs a B2B outbound marketing cycle with you in control. Claude does
the research and the writing; you approve every stage before the next one starts, and you send
from your own mailbox.

```
learn  ->  ideal customer profile  ->  targeting  ->  content  ->  reply triage
           (you approve)              (you approve)  (you approve)  (you approve each answer)
```

- **Learn**: reads last cycle's numbers and says what to keep, watch or drop. It never calls a
  winner on fewer than 20 sends.
- **Ideal customer profile**: 1 to 5 segments, each with roles to contact, their pains and the
  trigger that makes them buy now, built from your real customers.
- **Targeting**: real companies and named decision makers, using only work emails published on
  a public page. It never guesses `firstname.lastname@`, and every prospect carries the URL
  where the email was read.
- **Content**: a three-email sequence per prospect, each opening with one sourced fact about
  their organisation, plus two LinkedIn posts. A lint script rejects links, phone numbers,
  placeholders, wrong currencies, invented quotes, AI tells and named greetings to shared
  inboxes before you see anything.
- **Reply triage**: classifies replies (interested, not now, wrong person, opt out, out of
  office, bounce, suspicious, other), drafts answers for the first three, and records opt-outs.
  Swahili opt-outs are recognised too.

The defaults suit B2B selling in Kenya and East Africa: prices in your currency, Nairobi
business hours, tenders and regulator circulars as buying triggers, and Kenya Data Protection
Act care. Set a different `market` in your profile to sell elsewhere.

## Install

In Claude Code:

```
/plugin marketplace add winstonkaranja/marketing-loop
/plugin install marketing-loop@marketing-loop
```

Or copy `skills/marketing-loop` into `~/.claude/skills/`.

## Use

Open Claude Code in any folder and say something like *"run a marketing cycle"* or *"help me
find customers for my product"*. The first time, Claude asks six questions about what you sell
and writes `marketing/profile.json`. Everything else is saved in that `marketing/` folder, so
you can stop at any stage and pick up later.

When the emails are approved, Claude writes `marketing/outbox.md`: each prospect's address and
three emails with the day to send each one. At the end of a cycle, give Claude your sent,
reply and opt-out counts so the next cycle learns from them.

`skills/marketing-loop/examples/marketing/` shows a filled-in profile, prospect and draft set
for a fictional company.

## What it will not do

- Send email or post anything. You send.
- Invent customers, figures, quotes or email addresses.
- Contact anyone who opted out.
- Collect anything beyond work contact details.

## Lint

```
python3 skills/marketing-loop/scripts/lint.py marketing
python3 -m unittest tests/test_lint.py
```

Python 3.9 or later, standard library only.

## Licence

MIT. Copyright (c) 2026 Winston Ngige. The stage prompts adapt Corey Haines' MIT-licensed
[marketingskills](https://github.com/coreyhaines31/marketingskills); see `NOTICE.md`.
