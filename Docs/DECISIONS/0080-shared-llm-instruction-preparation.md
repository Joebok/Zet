# ADR 0080: Shared LLM instruction preparation

Accepted: 2026-12-08.

Zet resolves reusable instruction resources through the existing role and skill
owners, then prepares provider requests before file publication or HTTP dispatch.
Role purpose, schemas, domain validation and editing authority remain with their
callers. Repository package manifests make resource selection and hashes
inspectable; bounded dependency resolution rejects invalid resources before a
request is sent.

The file adapter retains the established publication boundary and frozen request
guard. HTTP chat prepares its exact message list through the same composer and
saves attempt evidence within the universe's existing GeneralChat storage. The
AI_Proxy protocol is unchanged. Existing v1 guidance remains readable and is not
rewritten. Narrative selects its staging profile explicitly for new non-assembly
interviews; assembly and synthesis retain their domain contracts.

Validation: the 20 approved fast E2E scenarios passed on the implementation
revision. Disposable preparation probes verified the skill-free role, selected
Qwen resources, Narrative profile and invalid binding rejection. This does not
establish creative quality or real provider adherence. See the component docs
and issue #178 plan for contract and validation details.
