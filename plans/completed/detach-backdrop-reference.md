# Detach backdrop references
Status: complete
Related specification: https://chatgpt.com/space/page_27b922c1e5fc819197f55d35ad1894d0

## Goal and constraints
Detach a backdrop and reset its authoring while retaining generated images, frozen production records, selections, locks and publication bindings. Preserve target identity/title/dimensions and shared scene data. No source-file cleanup or live library changes.

## Current behavior and impact
NarrativeReferenceService.backdrop_action owns source mutations through the existing backdrop-source route. narrative.js owns the source panel and explicit saves. NarrativeGenerationService fences text application with active_llm_job and interview_history_cleared. Narrative.md owns workflow documentation. No schema change is needed.

## Luna sized work packets
### WP1 Service reset
- Dependencies: none. Files: narrative_reference_service.py.
- Add atomic detach/reset using new backdrop defaults; supersede interview proposals and fence late text results. Preserve candidate and render records.
- Acceptance: source and authoring state clear; images and locks survive.
- Validation: disposable service fixture including a locked candidate and pending text review.
- Status: complete.

### WP2 Dashboard action
- Dependencies: WP1. Files: narrative.js; existing router transport remains sufficient.
- Add Detach and start fresh with confirmation. Avoid saving unsaved target text after reset.
- Acceptance: cancel preserves state; confirm refreshes an independent backdrop.
- Validation: disposable transport/browser fixture and JavaScript syntax check.
- Status: complete; dedicated browser verification blocked by tool policy.

### WP3 Documentation and validation
- Dependencies: WP1/WP2. Files: Docs/COMPONENTS/NARRATIVE.md and this plan.
- Document preservation and reset semantics; inspect final diff.
- Validation: npm run test:e2e; git diff --check. No permanent tests or live AI calls.
- Status: complete.

## Results
Implemented the service reset and confirmed dashboard action, with documentation updated. Existing route and schema were sufficient. Submitted image jobs keep their frozen inputs; text jobs use existing active-job and cleared-history fences. Source files are retained for historical production records.

Validation: all 20 approved E2E scenarios passed (2.3 minutes); node --check zet/web/static/narrative.js and git diff --check passed. A disposable real-repository service fixture passed reset persistence, locked candidate and queued render preservation, scene isolation and delayed interview fencing. Its first run used an incorrect scene comparison against the pre-write record; comparing saved scene records resolved that fixture assertion.

The separate browser check for cancel/confirm, unsaved inputs and reload was rejected by automatic tool policy before execution. That interaction remains unverified directly. No permanent tests were added and no normal library or queue was modified.
