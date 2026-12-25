---
name: launch
description: Opens a finished product to the public. Audits plan against what is built, checks every public claim, clears the owner's remaining steps, moves to the real domain and live payments, opens only on the owner's yes, then proves it at the public address. Use for "launch", "go live", "open it to the public", "let people sign up", and when go has shipped the last batch.
---

# launch: open to the public

`kit` means `python3 "${CLAUDE_PLUGIN_ROOT}/scripts/kit.py"`.

Use it when every batch is shipped to the closed address (`hosting.preview_url`) and the owner wants strangers in. A batch not shipped yet goes to `loopkit:ship` first. An ordinary release of a product already open is `loopkit:ship`, not this.

**Reads:** the `launch` state file (`kit state path launch`; none: `kit state new launch --title T`), `.loopkit/notes/owner-said.md`, the notes, and `checklist.md` beside this file.
**Writes:** state file sections `## Done means`, `## Owner list`, `## Position`, `## Open questions`, `## Review later`; config `production.public`, `hosting.production_url`; records.

No clock times for anything that waits on another party. Money, sign-in and deletion findings are fixed before opening.

## Steps

After each step write `Launch: step N done` and its results under `## Position`, so a resumed run goes on from there. After any ship, run `kit stage set launch` again.

1. **Audit plan against built.** `kit stage set launch`. Mark every planned line and every line of the owner's words log BUILT, PARTLY, STUB or MISSING, judged from the code and the closed address, never from documents or state files, which say what was meant. A replaced line of the log does not count; the newest wins. Fix what is not BUILT (`loopkit:build`, `loopkit:check`, `loopkit:ship`), or name it to the owner with what opening without it means.
2. **Claims against code.** For every public page, list each claim with the code that makes it true (`path:line`). Remove or rewrite a claim with none: a stranger will rely on it.
3. **Owner list.** Read `## Owner list` and `${CLAUDE_PLUGIN_ROOT}/skills/go/owner-list.md`. What is still open goes to the owner in one message, outside delays first. Do every non-secret step yourself; leave only what is theirs. A secret goes through the stack profile's "Secret script", never through chat. Check each "done" at its source before relying on it.
4. **Launch order.** Follow `checklist.md` top to bottom, because later items depend on earlier ones (mail and sign-in addresses need the domain). Record each item as done, not needed (why) or waiting (on whom). Until step 6 the site stays closed. Ship any code change and run `loopkit:check` with its attack review on the areas it touches.
5. **Money** (a product that takes or spends it). Read `${CLAUDE_PLUGIN_ROOT}/skills/plan/money.md`. The selling gate (the stack profile's "Selling gate") refuses everyone but the allow-listed accounts until payment is verified. Once the live key and the webhook answer, the one real order in `money.md` is made by the allow-listed account (the owner's or the test account's) while the gate is still shut for everyone else. It passes: the gate may open on the owner's yes in step 6. It fails: fix it, the gate stays shut. The owner declines the order: record it, the gate opens on the step 6 yes, the report says "payment: not proven with a real order", and you watch the first real order.
6. **Ask to open.** Always ask the owner for a yes, even after a go: the first opening reaches strangers. Show in a few lines what is BUILT, what is not, what waits, and what it can cost. No yes: stay closed and stop here. On yes: open as the profile's "Closed address" says, open the selling gate unless the real order failed, deploy, then `kit config set hosting.production_url <public address>` and `kit config set production.public true`.
7. **After opening.** Request the public address as a stranger and as a crawler: pages answer, no leftover no-index, sitemap and crawler files correct. Submit the sitemap to the search consoles. Turn alerts on and fire each once. Write the first-week reads as dated lines under `## Review later` ("<date>: read errors, sign-ups, failed paid work"), which `loopkit:health` picks up; set no timer unless the owner wants one.
8. **Marketing kit**, in a parallel helper (brief it with `${CLAUDE_PLUGIN_ROOT}/skills/build/brief.md`) so it blocks nothing: accounts created up to the password step, posts written and held for the owner's yes, every claim proven as in step 2.
9. **Proof.** Give the `loopkit:checker` helper only the product's numbered Done means, the public address with the check marker and a test account. Lines that were **Tests only** on the closed address are proved here. A FAIL is yours: fix, ship, check again. A line that only a real payment or a real person can show is reported as Not checked.

## Finish

All lines pass:
- `kit stage set live`.
- `kit record add release --title "<product> open to the public; live check: passed" --src <commit SHA that is live>`.
- Copy what still waits on the owner from `## Open questions` and `## Owner list` into `.loopkit/notes/context.md` under "Waiting on the owner", then `kit state close launch`.

A line that does not pass leaves the stage at `launch` and the state file open.

Report: the public address; each Done means line as **Seen working**, **Tests only** or **Not checked**; what is held for the owner; and what `loopkit:health`, `loopkit:support` and `loopkit:analytics` can see and cannot see (how long logs are kept, what is not counted, where nobody is alerted).
