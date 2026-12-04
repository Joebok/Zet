# 0066: Inventory HTTP requests require an explicit universe

Accepted: 2026-12-03.

## Context

The Narrative backdrop picker omitted its workspace universe and searched the
server default. Other picker/file readers and Narrative/Minor Character imports
had the same omission. HTTP fallback allowed caller mistakes to appear successful.

## Decision

Inventory and its consuming workflow HTTP families require a valid universe header
or query before route execution. Missing, blank, unknown, or conflicting context
returns JSON HTTP 400. Equal header/query values are accepted. The guarded families
are owned by [`inventory_context.py`](../../zet/web/inventory_context.py).

The browser's [`inventory_client.js`](../../zet/web/static/inventory_client.js)
captures a workspace owner for common image reads/conversion, asset lookup and
uploads. Shared pickers require that context. Callers retain workspace lifetime
checks. Submitted writes keep their original owner; subsequent confirmations and
responses cannot retarget another universe.

Domain services retain eligibility, image protection, publication transactions and
job ownership. The two catalogs and derived index remain separate. Permitted
Shared_Library reads retain path containment and require explicit HTTP context.
Background/offline work uses its bound app or explicit root. The catalog migrator
now binds selected or explicit universe config before creating paths.

## Consequences and evidence

HTTP scripts and test API setup must supply a universe. The fixture API helper
binds setup calls; browser requests receive no test-wide default header.

Disposable checks verified 295 mounted guarded route/method combinations, repeated
asset IDs across catalogs, scoped browser upload/picking, foreign-file denial,
replacement isolation and pinned-source preservation. Existing fast workflows
remain the maintained regression baseline. No permanent scenario was added.
