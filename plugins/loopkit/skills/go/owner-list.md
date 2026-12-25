# The owner list

Everything only the owner can do or decide, in one ordered list, asked before the build starts. Read this when writing the start list, and again before asking the owner for anything.

## Each item says

What, why, which batch needs it, the outside delay (if any), the page (opened for them) with numbered clicks, a recommended answer, and what happens if it is deferred.

Keep the list in the `launch` state file under `## Owner list`: item, needed by which batch, outside delay, status (asked / done / deferred with stand-in).

## The order (least total waiting)

1. **Outside reviews that take days**, started on day one: the name and the domain; the payment provider account with identity, bank and the tax decision; the sign-in provider's consent screen or app verification; store or directory listings. Show a name only after a company registry, trademark, domain and account handle check, and keep the name in one place in the code.
2. **Permission lines**: the exact words to type, a folder to trust or a click the harness needs before it can start sessions or helpers.
3. **Spend**: an API key with working credit, a monthly limit, a budget per batch. Before asking the owner to switch on billing or automatic top-up, read the provider's billing rules and say what is charged now, which credit is used first, and whether it can wait.
4. **Accounts and sign-ins**: code host, app host and its token, database, file storage, mail, DNS, error tracking, chat or bot. Each one is checked.
5. **Money rules**: prices or "as the earlier project", the margin floor, refunds, discounts.
6. **Facts**: legal name and address, support address, admin address, mail sender. Where users write is always asked; a placeholder or example address is no contact yet.
7. **Taste**: how bold, sites they like, languages and who reads each one.
8. **Policy**: may anything be sent or paid in the owner's name, one real test order included (a "no" is recorded under Decided - no and never asked again); social accounts and posting; may you create a private remote repository and a test account. The yes to open to the public is not on this list: `launch` asks it.

Include only the items this product needs. A rough monthly cost goes beside each paid one, marked approximate.

## Rules

- **Earlier project** (`project.prior` set): copy its answers, list each copied choice in one line, ask only the differences and anything where money recurs.
- **Do the work yourself**: with a signed-in browser or CLI, do every non-secret click and field. Leave the owner only the password, card, identity, tax, bank, terms and the click that creates a secret.
- **Verify at the source**: a key or a "done" is checked with a free call or a listing by name before work relies on it. A refusal goes in the first line of your reply.
- **Secrets**: set by one hidden-input script that checks the format, sets every place it belongs (the local env file, the host) and prints only "done". The stack profile's "Secret script" section has the shape. Dry-run it first with made-up values in the provider's current key formats.
- **An ask outside the chat** gives the opened page, numbered clicks, plain words and what happens if it is not done.
- **Deferred**: the item gets a stand-in and a line in `.loopkit/notes/context.md` under "Waiting on the owner".
- **Private papers** (contracts, identity documents): never open one to find a fact without asking.
