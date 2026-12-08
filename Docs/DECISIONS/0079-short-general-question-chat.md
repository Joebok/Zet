# ADR 0079 - Short general question chat

Status: accepted for implementation with Zet #175.

## Decision

Keep one follow-up conversation per universe until Clear chat. Persist conversation
and image snapshots in that universe's library state. Use existing Codex file
jobs and the queued AI_Proxy HTTP chat endpoint for Ollama. Keep limits visible
and enforce six replies, 8,000 characters and two images; request an 8,192-token
Ollama context with a conservative estimate and fixed 1,024-token output budget.

## Reason

The feature serves quick questions while a user works. Follow-ups retain useful
image and reply context without provider-specific conversation state. Short fixed
limits bound retained input and prevent an expanding transcript from overwhelming
a local model.

## Consequences

The UI warns before a limit and directs the user to Clear chat. Token estimates
are heuristic, not exact model tokenization or VRAM prediction. AI_Proxy does not
retain complete Ollama chat answers for later harvesting; a host crash after
dispatch can lose an unsaved reply, so Zet does not automatically resubmit an
ambiguous request. Shared library sync supports sequential use across machines,
not distributed locking or failover.
