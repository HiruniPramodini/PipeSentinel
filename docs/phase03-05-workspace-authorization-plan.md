# Phase 03.05 workspace authorization — proposal for owner review

**LEARN FIRST — DO IT YOURSELF, 2026-12-28.** Proposal only. Phase 03.04.1–03.04.7 scoped acceptance was recorded on
2026-12-28. Separate explicit approval of the 03.05 authorization matrix and any
required database privilege changes is still required before implementation. No implementation
or new database privilege is authorized by this document.

Organization roles govern organization administration. A workspace grant separately
governs operational resource access. Every human, including an organization owner
or administrator, needs an explicit operator/viewer grant. This avoids treating
administrative authority as unrestricted access to pipeline/incident evidence.
Alternatives include implicit administrator access or a general policy engine;
the former conflicts with the accepted boundary, while the latter adds complexity
without a demonstrated need. Use the existing modular policy/service approach.

## Independent deliverable and acceptance criteria

Prepare a matrix covering workspace/pipeline/incident read and mutation assessment,
operator versus viewer, organization roles without grants, revoked/inactive grants,
inactive user/org/membership/workspace/resource, sibling workspaces and foreign
organizations. Separate resource selection from authority. Specify exact trusted
evidence and generic public-denial mapping for every action. Include self-grant,
grant administration and audit requirements without implying execution approval.

**DO IT YOURSELF:** submit a Markdown matrix with columns: action, resource,
organization role, required workspace grant, trusted evidence, ALLOW/DENY/DEFERRED,
denial mapping, required database columns and test scenario. Include an owner and
an administrator without grants, a viewer attempting an operator action, a revoked
grant, a sibling-workspace resource and a foreign-organization resource. Define
operator/viewer action differences explicitly; do not infer them from role names.
Mark unsupported resource lifecycle evidence as unavailable until its actual schema
and permitted projections have been reviewed. Missing or inconsistent evidence
must deny. All matrix actions remain proposals until owner approval.

Expected deliverables are the matrix, a bounded resolver/query sketch, a minimal
column-privilege proposal (or an explanation that current privileges suffice), and
positive/negative/concurrency test cases. The measurable design gate is complete
coverage of each action/role/resource combination, no implicit owner/admin bypass,
no client-supplied authority, and an identified trusted source for every allowed
assessment. Keep grant administration and operational writers deferred unless
separately approved; an action appearing in the matrix does not authorize its writer.

The current runtime cannot read workspace-grant evidence. First propose the minimum
explicit columns and resolver query, with justification and negative privilege
tests. Any migration/grant expansion requires separate exact owner approval and
isolated-target preflight; never resolve evidence through a privileged fallback.
Until then, fail closed as Phase 03.04 does.

## Proposed sequence and separate commits

1. Owner reviews action/role/resource matrix, trusted evidence, scope and any narrow
   read-grant proposal. Do not introduce writers implicitly.
2. Implement typed workspace assessment contracts and explicit pure policy;
   default deny unknown actions and unavailable/inconsistent evidence.
3. Resolve active account, org membership, workspace grant and resource ownership
   in a bounded trusted transaction snapshot. No implicit owner/admin bypass.
4. Test all matrix cells, foreign/sibling resource substitutions, revocations,
   pool/session reuse, evidence ambiguity and post-snapshot limitations.
5. After separately approved privilege activation, repeat read-only isolated
   preflight, live restricted-role tests, complete regression and static checks.
6. Document evidence and residual gates; stop for scoped acceptance before 03.06.

Suggested responsibility commits: contracts/policy; trusted resolver and service;
adversarial/live tests; reviewed privilege artifacts if separately authorized;
verification and architecture documentation. Keep producer scopes in 03.06,
RLS/trusted transaction context and pooling guarantees in 03.07, protected HTTP
adapters in 03.08 and audit/retention expansion in 03.09. Future writers must
re-evaluate evidence within their mutation transaction; assessments are not durable
capabilities. No last-owner or mutation concurrency guarantee follows from this plan.

**INTERVIEW READY:** explain a case where an owner must be denied, why a viewer
cannot inherit operator authority, which joins prevent sibling-workspace access,
and what evidence must be refreshed after revocation.
