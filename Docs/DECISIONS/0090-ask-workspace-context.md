# 0090 - Ask workspace context and conversation history

Status accepted for issue #271.

Ask keeps one stored transcript per universe. The dashboard shares its composer
between header Ask, Template Editor, Narrative and Narrative Studies. Header Ask
always sends a general question. A workspace gives Ask a specific selection and
shows its scope before sending. Closing a pane leaves the stored transcript
available when it is reopened.

Provider history follows the contiguous segment for that scope. General turns
receive general history. Template scope includes the source, originating board
and selected section. Story continuity and prompt diagnostics also require the
same evidence digest. Legacy unclassified turns are visible and form a context
boundary. Reply records identify their question so an out-of-order retry cannot
attach its answer to a different scope. Clear and the short conversation limits
apply to the universe transcript as before.

Template Editor offers the whole draft by default, with saved text and named
sections available in the context menu. The server checks source ownership and
computes the digest from the bounded projection. Fit renders are admitted
through that fit's private board. Master launches can supply a specific board
when the launcher has that identity. Ordered image IDs and checksums are checked
at Send and copied into the existing private chat attachment store for retry.

This supplements [ADR 0079](0079-short-general-question-chat.md). Existing chat
and queue storage, attempt fencing and provider routing carry forward.
