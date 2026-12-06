---
name: beets-reverse-lookup
description: Reverse-lookup a phone number against the DepotChaos CRM to identify a caller or lead by name/business/address (read-only). Use when enriching a lead, identifying an inbound caller, or verifying a contact before outreach.
---

# Beets Reverse Lookup

Beets-style: **read-only.** Look up, never write.

## Tool
`/root/.openclaw/workspace/scripts/customer_lookup.py`

```python
from customer_lookup import lookup_customer
lookup_customer(phone)   # phone = E.164 or 10-digit
```

## DB (read-only)
`/root/.openclaw/workspace/DepotChaos/depot_chaos.db`

## Use for
- Identify an inbound caller by number → name/business/address.
- Enrich a lead before Sales outreach.
- Verify a contact exists before logging a follow-up.

## Rules
- No mutation. Read-only lookup only.
- If not found, report "no record" — never fabricate a match.
