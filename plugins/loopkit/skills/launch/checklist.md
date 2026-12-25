# Launch order

Read by `launch`, step 4. In order. Skip what the product does not have, with one line saying why. Read each provider's current page before its item; screens and rules move.

## 1. Address
- [ ] Domain owned by the owner (registrar, card and renewal are theirs).
- [ ] DNS points at the host; HTTPS answers. The host's own protection stays on until the owner's yes.
- [ ] Mail: sending records for the domain, and a forwarding address the owner reads.

## 2. Sign-in
- [ ] Site address setting and sign-in return addresses use the real domain (and the old ones are removed after).
- [ ] The sign-in app is published, not left in testing: in testing only listed accounts can sign in.

## 3. Money
- [ ] Payment account verified (identity, bank) and the tax decision made.
- [ ] Live payment key and webhook set through the profile's "Secret script"; the webhook delivery seen.
- [ ] Tax settings as decided. The selling gate is still closed.

## 4. Legal and support
- [ ] Terms, privacy and refund pages. A draft is labelled as a draft; a lawyer's read is the owner's step.
- [ ] A support page and address that reaches a person, in plain ASCII.

## 5. The user's data
- [ ] Delete account, cancel and export work. Delete removes all their data (files and outside copies too) and closes their payments.
- [ ] Admin pages are open only to an allow-list; a normal account is refused.

## 6. Alerts
- [ ] Failed paid work (charged, nothing delivered).
- [ ] Spend thresholds at each paid service.
- [ ] Refunds and disputes.
- [ ] Errors.
Fire each once and see it arrive: an alert never fired may not work.

## 7. Search
- [ ] Sitemap and crawler files list the public pages only, on the real domain.
- [ ] Search consoles verified for the domain (submit after opening).
- [ ] Generated pages in bulk go out in waves; stop when indexing of a wave is poor, because thin pages lower the whole site.

## 8. Mail to users
- [ ] One per (kind, thing): a repeated event sends nothing twice.
- [ ] Full links with the real domain; unsubscribe on anything that is not a needed account message.

## 9. Record
- [ ] A launch record: `kit record add decision --title "Launch: <what is open, what is held, what waits>"`.
