# Money and paid flows

Read when the product takes money or spends it (a paid API counts). Each section becomes batch work with its own Done means lines.

## Price

- Measure unit cost with real calls under a hard cap, not by guessing.
- Set the price from the worst case: payment fee, fraud check, tax on supplies, retries. Then apply the owner's margin floor, `limits.margin_floor` (0 means not set: ask once, then `kit config set limits.margin_floor <share>`, where `kit` is `python3 "${CLAUDE_PLUGIN_ROOT}/scripts/kit.py"`).

## Caps and logs

- Caps per user, per app and per month, enforced on the server.
- Every paid call is logged, with who it was for and what it cost.
- Spend by free users counts against the caps too.

## The selling gate

One server-side switch refuses orders with a visible message until payments are verified. It stays shut to strangers until then; an allow-listed account (the owner's or the test account's) passes it, so checkout can be tried. The allow-list is config, never written in the code. The stack profile's "Selling gate" section names both env values.

## Failure paths, traced before money is taken

Supplier refusal, supplier credit ended, a shared cap reached, free users using up the budget. The answer is wait, retry and alert. Never deliver a fallback result as the paid one.

## Tests, on a real throwaway database

Repeat, out of order, at the same time, expiry, the limit, forged values from the browser, double press, dispute and refund, account deletion, the same delivery twice.

## Proof with a real order

- Once the live key and the webhook answer, propose one real order, once, as proof. The allow-listed account makes it while the gate is still shut for everyone else.
- It passes: the gate may open on the owner's yes to open (`launch` step 6). It fails: fix it, the gate stays shut.
- The owner declines: record it under Decided - no, keep the test-mode proof, open the gate on that same yes, report "payment: not proven with a real order" and watch the first real order.

## Owner page

Orders, income, costs (guesses labelled as guesses) and stuck work. Open only to an allow-list.
