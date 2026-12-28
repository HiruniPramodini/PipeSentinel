# Phase 03.04.1 organization authorization matrix

**Formal Phase 03.04 scoped acceptance, 2026-12-28:** the owner accepted 03.04.1–03.04.7 within the approved assessment-only scope after review of the complete implementation record and checklist. Verification evidence: 530 tests passed, zero failures/skips; 106 PostgreSQL integration cases, including 28 new cases; 149 new unit tests. Ruff, formatting, mypy, dependency compatibility, lockfile and documentation checks passed. Isolated database preflight/post-test verification passed; approved migration hashes and exact runtime privileges were unchanged. One existing Starlette/HTTPX deprecation warning remains. See [implementation evidence](phase03-04-implementation-review.md). No new writers, directory listings, HTTP routes, migrations or grants. Only owners manage administrator roles/current administrator targets, explicitly superseding earlier broad non-owner wording. All humans require explicit workspace grants; ownership/lifecycle writers remain deferred.

Earlier preparation and authorization checkpoints below are historical where superseded by this entry.

**Accepted design — owner approval, 2026-12-28.** P1–P8 are approved exactly,
including the assessment-only execution boundary. Phase 03.04.1 is accepted within
its design scope; 03.04.2–03.04.7 implementation/testing/security review are authorized.
No writers, directory listings, routes, migrations or new grants are authorized.
The owner formally accepted the assessment-only implementation on 2026-12-28; this does not authorize later operations. The review baseline below is
historical where later implementation evidence supersedes it.

## 1. Repository review and current evidence

**Verified observations:** reviewed AGENTS.md; the current roadmap, architecture,
security, database, API and testing documents; the 03.04 plan; 03.03 acceptance and
residual gates; applicable synchronous/tenant/organization/admission/receipt/lock ADRs;
identity and organization models/services/repositories; executable revisions 0001/0002,
grant SQL, database harness and current Git history. Existing models have roles and
constraints, but no organization action evaluator or trusted membership/target
authorization resolver. Mounted application routes remain health, readiness and
external identity `/api/v1/auth/me`; no organization management route exists.

At the start of review, HEAD was **ff442d3** and uncommitted work comprised 23 acceptance/scope
documentation files, including an untracked commit plan, plus two unrelated untracked
files. The index is empty. No uncommitted backend/infra/template change was found.
Those owner changes were preserved; this task adds this matrix and a pointer in the
existing plan only. No implementation files, private configuration or credentials
were edited. No commit/push, Docker lifecycle action, migration or grant ran.

**Accepted decisions:** scoped 03.03 acceptance is recorded in AGENTS.md and its
acceptance report. Monorepo/modular monolith, synchronous SQLAlchemy/Psycopg,
organization tenancy, separate human/machine principals and explicit workspace grants
for **all humans** remain. HTTP adapters are deferred to 03.08; successful identity
linking/global user status management remain separately authorized v0.7 lifecycle
work. No production authentication/authorization or tenant-isolation acceptance.

**Historical accepted evidence, not newly reproduced today:** 78 PostgreSQL and
353 full-suite passes, zero skips, preserved existing cluster and volume after
55432-to-15432 recovery. **Fresh checks today:** 275 existing non-integration tests
passed, 78 deselected, one existing Starlette/HTTPX warning, 9.59 s; TCP
127.0.0.1:15432 succeeds, without SQL/login. This does not establish current live
database identity/ACLs or reproduce the 78-case database-inclusive result.

Current artifact bytes still match the approved 03.03 review:

| Artifact | SHA-256 |
|---|---|
| versions/0002_org_provisioning.py | `1E63C46EDF72A96A746F0ED7C01CDE9ECA1A38835F8ABFD98CF8B54998D609EE` |
| proposals/0002_org_provisioning.sql | `4042DB130FB10CFA65E998DF30651CEA41754B970A7B1EBF428ABFD40C7EFE0D` |
| proposals/0002_org_provisioning_grants.sql | `8C830C6C080B9A95AE8B414254E93FA3D9B0F4D485C62942E62813417AD5BA84` |

### Reconciliation with the roadmap

| Requested subphase | Deliverable and boundary |
|---|---|
| 03.04.1 | This matrix, trusted evidence/transaction rules and owner approval; current stop point |
| 03.04.2 | After approval, typed actions, immutable evidence/decision contracts and sanitized denial reasons; no API |
| 03.04.3 | Bounded server-side actor/organization/membership/target resolution using current permitted projections |
| 03.04.4 | Deterministic evaluator for approved policy rules, separate from operation availability and side effects |
| 03.04.5 | Evidence lifetime/revocation/target-substitution protections and relevant interleaving tests; no claim of implemented owner mutation continuity |
| 03.04.6 | Meaningful policy plus isolated PostgreSQL tests, full preflight before live writes/tests, full regression and quality checks |
| 03.04.7 | Security review, accurate evidence/doc reconciliation and final owner acceptance; then 03.05 readiness only |

These are subdivisions of organization action policy, not permission to implement
03.05 workspace authorization, 03.06 producers, 03.07 RLS, 03.08 routes or 03.09 audit.
**Owner-approved scope:** 03.04 implements policy assessments and
trusted resolution only. No metadata/member/owner writer, actual member-directory
listing, new projection privilege, provider flow or public route is included.

## 2. LEARN FIRST: permission, evidence and available operations

An actor is the verified caller; a role is its current organization membership role;
an action names the exact operation; a target identifies the object and its current
role/state. An admin managing a member is different from the same admin targeting
an owner. Role names alone cannot express that distinction safely.

Proposed authorization is role plus trusted attributes/relationships:
active actor AND active organization AND active matching actor membership AND
same-organization target AND explicit action/role/target rule. Missing facts never
make an action eligible. No ordering comparison such as owner > admin > member is
a substitute for these rules. Workspace access is a separate action/resource policy.

Matrix terms:

- **Allow:** business-policy eligibility under all stated gates. It does not perform
  an operation, promise availability, return data or authorize a later transaction.
- **Deny:** the actor/action/target/state violates a rule. No effects or sensitive data.
- **Deferred:** recognized workflow whose authority/proof/transaction/privacy design
  is not approved. It never falls through to Allow or a generic repository writer.
- **Unavailable operation:** even an Allow assessment cannot execute an absent or
  deferred command. This is a separate contract dimension, not an authorization bypass.

For this proposal, write permissions can be modeled/tested without implementing
writes. Mutating services must later enforce both policy **and** workflow availability
inside their own transaction. A boolean returned yesterday is not a reusable grant.

Federated SaaS authorization commonly needs role, tenant ownership and current state
together. **Alternative:** a general attribute/relationship policy engine can manage
larger rule sets, but adds dependencies and policy/runtime synchronization. Scattered
route-local role checks are simpler initially but risk inconsistent target handling.
An explicit deterministic table in the identity module fits the accepted small
monolith; keep the evaluator pure and the evidence boundary separate.

## 3. Approved P1–P8 and explicitly superseded wording

| Decision | Existing record / gap | Owner-approved requirement (2026-12-28) |
|---|---|---|
| P1 Administrator management | Database section 12 says owner/admin “Manage non-owner members”; that includes admins unless refined. Security/ADR only explicitly prohibit admins managing owners | Only owners may assign/remove the admin role **or mutate an existing admin membership**. Admins manage current ordinary members only |
| P2 Ordinary metadata | No accepted field/action whitelist. Organization also stores slug, contact_email, status, IDs/timestamps | Owner/admin may assess updates to **name only**. Exclude slug, contact_email, status, IDs, ownership and timestamps; no writer now. Contact data/slug changes need separate contract/privilege review |
| P3 Basic organization read | Exact ordinary-member projection not settled | Active owner/admin/member may assess basic id/name/slug reads for their active organization; no contact fields. Actual new data projection remains unavailable pending its later review |
| P4 Restricted directory | New business proposal; runtime cannot currently SELECT users.display_name | Active owner/admin/member may assess a directory restricted to active users with active memberships in that organization; projection/pagination defined below. No directory output/grant now |
| P5 Member addition | “Manage ordinary members” does not define account consent, invitation or reinstatement | Role eligibility owner/admin for adding an existing active user **as member only**; future admission/consent workflow required. No UUID-based silent enrollment or revoked-row resurrection |
| P6 Target lifecycle / self-actions | Global status mutation and self-removal deferred; exact inactive-target handling unspecified | Target must be active for ordinary membership rules. Self role changes/removal, inactive-target reinstatement and hard deletion remain Deferred. Other unauthorized actors still Deny |
| P7 Ownership / deletion | Only-owner direction does not define proof, recovery, deletion or safe owner counts | All owner-role mutation, ownership transfer and organization deletion stay Deferred, including owners; retain required future last-active-owner protocol |
| P8 Execution scope | Existing 03.04 plan is policy plus trusted resolution, with mutations separately gated | Implement assessments/resolution after approval, no writers/listings/routes/new grants. Approval of matrix is not approval of database privileges or unavailable workflows |

P1 now explicitly supersedes the earlier broader non-owner rule: administrator-role assignment/removal and mutations against existing administrators are owner-only. Its approval date is 2026-12-28; it was not an earlier accepted rule.
P2–P6 make business/privacy decisions explicit; alternatives include a broader metadata
whitelist, owner/admin-only directory or rejecting member-add eligibility until an
invitation design exists. Broader choices need their own concrete privacy/tests.
P7 follows the owner's dedicated-workflow proposal and preserves lifecycle deferrals.

## 4. Mandatory gates applied to every organization action

The following table is part of **every** matrix cell, including owners. A failed
gate overrides Allow. For Deferred actions, reject statically without disclosing
whether a supplied target exists; do not use a deferral to reveal unauthorized data.

| Gate | Required trusted evidence | Failure / test requirement |
|---|---|---|
| G1 Principal boundary | Exact issuer/subject from accepted verifier, structurally valid; human principal for organization-human actions | Invalid/unverified principal rejects before writes; forged client role never changes stored role. Python types alone do not prove verification |
| G2 Active actor | Exact identity maps unambiguously to the same internal user; user.status=active | Unknown, suspended/archived, broken mapping or unknown state Deny; no auto-provision/reactivation |
| G3 Active selected organization | Persisted organization exists, status=active | Missing, suspended/archived/unknown Deny; no privilege from a selector/header |
| G4 Active actor membership | Unique membership for resolved user and selected org, status=active, role in owner/admin/member | Missing, suspended/revoked/unknown/duplicate evidence Deny, regardless of workspace grant |
| G5 Target binding | Target organization equals selected org; membership ID and persisted organization/user FK pair agree | Missing/wrong-org/substituted IDs or broken relationships Deny without existence disclosure |
| G6 Target state | Target current role/status and target user status from the same trusted snapshot | Ordinary member/admin mutation assessment requires active membership and active target user; inactive/unknown Deny, dedicated reinstatement Deferred |
| G7 Action/payload | Exact supported action; field whitelist and expected target current/new role match | Unknown action/extra protected field/role change through metadata Deny; no generic update action |
| G8 Self restrictions | Compare resolved actor UUID with persisted target user UUID | No client-supplied self flag; self-promotion Deny; self-removal/demotion Deferred only via recognized lifecycle action |
| G9 Evidence lifetime | One service-owned bounded transaction/canonical evidence statement; no pending unrelated writes | Caller-supplied/stale/cached context is not authority. Re-resolve each assessment; no decision reuse as a later command grant |
| G10 Data minimization | Fixed projection for the action; no lazy ORM serialization or global directory | Unknown/extra fields and cross-org result rows rejected; no tokens/email/verifiers in result/errors |
| G11 Workspace separation | Any workspace/pipeline/incident evidence belongs to same org/workspace and explicit current human workspace grant | Owner/admin with absent/revoked grant Deny; viewer cannot mutate. Exact enforcement is future 03.05; no Allow from org policy alone |
| G12 Machine separation | Machine action goes only through its approved producer policy | Human roles do not ingest; producer cannot invoke human org administration; producer engine Deferred to 03.06 |

For G5–G8 “not applicable” must be explicit for organization-only/read-only actions;
it is not permission to omit actor/org/membership gates. Organization directory reads
filter **each** target row. Missing actor evidence is always Deny, not Deferred.

## 5. Complete organization action/role/target matrix

All actors in Allow cells satisfy G1–G12 as applicable: active human user, active
selected organization and active matching actor membership. Owner/Admin/Member are
the **stored organization roles**, not workspace operator/viewer roles. The machine
column covers any producer principal. Any unlisted role/action/state Denies.

Evidence codes: **E-O** actor + selected organization + actor membership; **E-T**
E-O plus target membership/user from selected org; **E-C** E-O plus existing active
candidate account and no existing org membership (future admission proof still needed);
**E-D** E-O plus directory row filter/projection; **E-W** separate trusted workspace
context, never synthesized by organization policy.

Transaction codes: **R** single-statement snapshot assessment, no effects; **M** R
for policy tests now, future writer must lock/recheck and apply effects in one reviewed
transaction; **L** dedicated lifecycle protocol, unavailable; **W** future workspace/
producer transaction design. Allow in M is never a claim that the writer exists.

| ID / exact proposed action | Target and current state | Owner | Admin | Member | Machine | Workspace grant / self rule | Reason, evidence, transaction | Positive / negative scenario |
|---|---|---|---|---|---|---|---|---|
| O1 organization.metadata.read | Selected active org; only id/name/slug | Allow | Allow | Allow | Deny | No workspace evidence; self N/A | Minimal org context, E-O/R; actual projection unavailable now | Active ordinary member assessment allows / foreign org selector denies |
| O2 organization.metadata.update | Same active org; changed field exactly name | Allow | Allow | Deny | Deny | No workspace data; self N/A | Ordinary name administration, E-O/M; writer unavailable | Admin name-only assessment allows / same patch carrying status/slug/contact_email denies |
| O3 organization.member_directory.read | Each same-org active membership whose user is active; approved projection below | Allow | Allow | Allow | Deny | No workspace data; own active row may appear | Team visibility, E-D/R; listing unavailable | Active member eligible / revoked actor or row from sibling org never returned |
| M1 membership.member.add | Existing active candidate, not actor, not already a member of selected org; intended role=member | Allow | Allow | Deny | Deny | No workspace grant created; self forbidden | Ordinary-member eligibility only, E-C/M; actual admission Deferred | Admin eligibility for distinct active candidate / owner/admin requested role or revoked membership reuse denies |
| M2 membership.member.remove | Other same-org active target membership currently member; active target user | Allow | Allow | Deny | Deny | No data grant; self forbidden | Manage ordinary target only, E-T/M; no removal writer | Admin vs member eligible / substituted admin or owner target denies |
| A1 membership.admin.promote | Other active ordinary member in same org; requested member->admin only | Allow | Deny | Deny | Deny | No workspace grant or self-promotion | New proposed owner-only administrator authority, E-T/M | Owner vs active member eligible / admin promotes itself or another member denied |
| A2 membership.admin.demote | Other active admin in same org; admin->member only | Allow | Deny | Deny | Deny | Self forbidden; never accepts current owner | Limit admin management to owner, E-T/M | Owner demotes admin eligible / admin demotes admin or owner denied |
| A3 membership.admin.remove | Other active admin in same org; active target user | Allow | Deny | Deny | Deny | Self forbidden | Target-sensitive revocation eligibility, E-T/M; writer unavailable | Owner removes admin eligible / ordinary-member action used against admin denies |
| L1 membership.self.leave | Actor's own membership, any role; active global gates required | Deferred | Deferred | Deferred | Deny | Self only; no implicit owner exception | Approved self-removal workflow absent, E-T/L | Recognized self-leave stays unavailable / another user's ID cannot use self path |
| L2 membership.self.role_change | Actor's own stored membership | Deferred | Deferred | Deferred | Deny | Requests increasing authority always Deny as self-promotion | No self-demotion/promotion shortcut; E-T/L | Owner voluntary demotion unavailable / member->admin or admin->owner denied |
| L3 membership.owner.add | Existing target member/admin -> owner, or new owner membership | Deferred | Deny | Deny | Deny | No workspace grant; never a generic member/admin assignment | Ownership workflow required, E-T/L | Even owner sees Deferred / admin claiming requested_role=owner denies |
| L4 membership.owner.demote_or_remove | Any owner target, including self/last owner | Deferred | Deny | Deny | Deny | Last-active-owner invariant mandatory; self no bypass | No approved owner mutation workflow, E-T/L | Two-owner proposed removal still Deferred / sole-owner change never executes |
| L5 organization.ownership.transfer | Same org, current owner and intended successor | Deferred | Deny | Deny | Deny | No self/grant shortcuts | Dedicated proof/continuity/audit protocol, E-T/L | Owner transfer unavailable / admin transfer denies |
| L6 organization.delete | Selected org plus dependent records/receipts | Deferred | Deny | Deny | Deny | Self N/A | Dedicated retention/recovery/deletion authority, E-O/L | Owner deletion unavailable / admin “metadata delete” denies |
| L7 membership.lifecycle.restore_or_suspend | Suspended/revoked target or intended lifecycle status transition | Deferred | Deferred | Deny | Deny | No self-reactivation, account resurrection or owner bypass | Separate future membership lifecycle design; role is not sufficient, E-T/L | Owner/admin restoration remains unavailable / inactive target through ordinary action denies |
| L8 account.status.manage / identity.link | Global user/identity, possibly multi-org | Deferred | Deferred | Deferred | Deny | Organization role is never global operator authority | Existing v0.7 proof/operator gates retained, L | Owner cannot suspend global user / email or token claim cannot link identity |
| X organization/action not listed, raw membership.role.set, hard membership/user DELETE | Any | Deny | Deny | Deny | Deny | No wildcard or superuser fallback | Default deny; specific workflows only | Unknown action denies even for owner / raw SQL-like action never dispatched |

All membership status/role values are from the model's explicit allowed sets. M2/A3
describe **logical revocation eligibility**, not physical deletion; actual status
mutation remains unavailable in this phase. A supplied desired role cannot disguise
the target's current persisted role. No target role can be inferred from which action
the client selected. Already-existing membership addition is not a new authorization
path or implicit reinstatement; future idempotency/conflict semantics need the writer
contract, not a broadened policy Allow.

**Operation availability for O1–A3:** 03.04 would provide typed policy assessment and
trusted context resolution only. No new metadata read API, directory list/data result,
metadata UPDATE, membership INSERT/UPDATE/DELETE or lifecycle operation is implemented.
R rows likewise grant no new SELECT projection. All HTTP adapters remain 03.08.
Membership execution needs a separately reviewed workflow/grant/audit scope; owner
and global status workflows retain their explicit future gates. Deferred actions
return no actionable authorization context or reusable permission result.

## 6. Workspace, producer and existing-provisioning boundaries

These rows complete the required action boundary without implementing later phases.
They use the same active actor/org/membership and target-ownership gates for humans.

| Action | Human owner/admin | Human member | Producer | Target / grant / self restriction | Decision in 03.04 and test |
|---|---|---|---|---|---|
| workspace.create | Role-eligible, operation Deferred | Deny | Deny | Same active org; creates no automatic creator grant | Deferred; owner creates workspace then reads pipelines without grant must not allow |
| workspace.grant.manage / self_grant | Deferred | Deny | Deny | Exact grant administration/self-grant audit rule still needs 03.05 design | Deferred even for owner; forged grant/role cannot bypass |
| pipeline/incident read | Explicit active viewer/operator grant needed; org role irrelevant | Same requirement | Deny as human action | Same active workspace/resource and active organization membership | Missing/revoked grant Deny; valid grant Deferred to 03.05 evaluator, never org-policy Allow |
| pipeline/incident mutation | Explicit active operator grant needed; org role irrelevant | Same requirement | Deny as human action | Viewer denied; same-org/workspace resources | Without operator grant Deny; eligible grant Deferred to 03.05; no implicit owner/admin data access |
| producer credential administration | Prior role eligibility retained, operation Deferred | Deny | Deny | Same-org/workspace; separate control-plane permission review in 03.06/03.08; never exposes verifier or evidence | Deferred; credential management cannot authorize observation submission or workspace evidence retrieval |
| observations.submit | Deny as human role | Deny as human role | Deferred to scoped producer policy | Exact org/workspace/pipeline scope, statuses, expiry/revocation | No human-role bypass; missing producer scope denies in future 03.06, no current producer allow |
| Existing account/org provision commands | Existing admission policies only, independent of new role matrix | Same | No new path | Exact verified principal and accepted account/org allowlists, transaction/receipt rules | Preserve 03.03 behavior; no role-based signup, automatic membership or workspace grant |

No organization policy method may return a wildcard permission for a Deferred
workspace or credential category. “Workspace grant requirements” here describe the
accepted separation; they do not assert that current application RLS or workspace
permission enforcement exists. Any broader interpretation of credential control-plane
versus workspace-data rights must be decided in its future policy review.

## 7. Proposed metadata and directory privacy contract

**Metadata:** only name is an ordinary update candidate under P2. Future validation
must retain the accepted strict bounded/control-character rules; slug/contact_email/
status/ID/timestamps are rejected as extra protected fields, not silently ignored.
Provisioning receipts remain immutable canonical records of the original creation
request; renaming an organization cannot rewrite a receipt or its retry comparison.

**Directory under P4:** future projection is exactly organization membership ID,
display_name and organization role, restricted to active membership AND active user
in the selected org. Never user UUID, email/contact fields, issuer/subject, other-org
memberships, credential/verification data, inactive status reasons or login metadata.
Return no global/all-org endpoint or unscoped count. Propose pagination default 50,
maximum 100; cursor/limit validation must remain bound to organization and fixed
ordering, never a scope selector. These are proposed limits, not measured capacity.
No lifecycle result is created by appearing in a directory; the listed role grants
no workspace rights.

No directory query or new column privilege is included now. Current runtime reads
users.id/status, **not users.display_name**, and organizations.id/status, **not name/
slug**. Membership's id/org/user/role/status projections already exist. Thus policy
resolution can remain narrow; actual O1/O3 result data or O2 writes require separately
reviewed projection/UPDATE capabilities before activation. Do not serialize ORM
relationships or grant whole-table reads to make the directory work.

## 8. Trusted resolution, errors and concurrency contract

**Trust boundary:** untrusted token bytes/request identifiers/payload -> accepted
token verifier -> exact principal -> identity-owned repository's persisted actor,
organization, actor membership and target projections -> deterministic policy ->
assessment valid only for that service transaction. Request roles, statuses, self
flags, target organization claims and alleged owner counts are never evidence.
Unknown/ambiguous/inconsistent rows fail closed. Types/immutability help correctness,
but do not make client-constructed contexts trustworthy or cryptographically verified.

**Proposed R behavior:** resolve evidence with one bounded canonical joined projection
that includes current actor status, org, actor membership and relevant target/user
in the same statement snapshot. The exact query shape belongs to implementation
review; limit duplicate-sensitive results to two rows and reject ambiguity. A bounded
separate identity lookup may be retained only if the final canonical projection
rechecks actor identity/status. No lazy loads, per-directory-row queries, global
membership scans, long network call in a transaction or caller pending writes.

The service owns one fresh transaction and sanitized failures, like current identity
services. An assessment object is not an indefinitely valid authorization context;
no public helper should hand out a role to later unrelated writers. Detailed internal
reason codes may distinguish missing evidence, inactive state, target protection,
unknown action and deferred workflow. Future external errors must not distinguish
foreign target existence, reveal roles/status/email or interpolate SQL/provider data.
No HTTP status/error adapter or audit storage is added before its phase approval.

**R testable guarantee:** a revocation/status change committed before the canonical
query is observed by the next assessment and denies. An overlapping read may reflect
its earlier snapshot; do not promise retroactive revocation of an already-completed
read. No side effects occur, and a stale assessment cannot authorize a future command.
READ COMMITTED plus several independent SELECTs is not automatically a single snapshot.

**Future M/L requirement:** current actor/target roles and statuses must be rechecked
under a common writer protocol immediately before effects in the same transaction.
For owner/status writers retain sorted affected-user locks before sorted organization
locks, recount owners whose user/membership are active, and reject last-owner loss.
All writers, including future global user suspension, must participate; no new user
locks after organization locks. A CHECK or an initial actor-only row lock is not an
organization-wide invariant. Deadlocks/lock timeouts must roll back without silent
permission retries. Exact org/membership locks, isolation, privileges and any definer
function require separate review; do not extend the existing actor lock implicitly.

Current 03.03 actor locking/receipt guarantees remain unchanged. No claim of concurrent
owner removal protection is made while owner-changing operations remain unavailable.
Tests may use approved test-migrator state writers to establish interleavings; that
does not implement a production revocation/demotion command or broaden runtime rights.

**Existing security limits remain:** the runtime's current global projections and
INSERT capabilities do not enforce row ownership against arbitrary SQL or a
compromised runtime. Centralizing application policy and restricting repository call
paths cannot turn those credentials into database-enforced tenant isolation. Preserve
scoped service queries and module boundaries, but re-review narrow lookup/definer
paths and RLS in 03.07; do not claim isolation already exists. The 03.02 access-token
type/human-subject contract, JWKS byte/key/global-refresh bounds and actual deployment
log redaction remain open. Development future-table default privileges remain gated,
and audit/retention/quotas/recovery remain separate requirements. None is repaired by
this matrix, and no shared/public deployment becomes authorized by matrix approval.

## 9. Test and adversarial scenario matrix

These are **planned requirements**, not new test results. Parameterize meaningful
role/action/state combinations rather than generating redundant counts. Every Allow,
Deny and Deferred cell plus each global override must have a traceable test.

| Category / rule IDs | Positive or expected unavailable case | Adversarial case 1 | Adversarial case 2 |
|---|---|---|---|
| Basic metadata O1/O2 | Active member basic-read assessment; owner/admin name-only update eligibility | Member forges owner in body/header; persisted member still denied update | Admin sends name plus slug/status/contact_email or changes selected org UUID; deny protected fields/foreign scope |
| Directory O3 | Active same-org ordinary member eligible; own active row allowed in future projection | Cursor/filter references another org; no cross-org row/count | Revoked actor or directory target with suspended user; actor denied/target excluded, no email/issuer leaks |
| Ordinary membership M1/M2 | Owner/admin eligible for distinct active ordinary target; actual writer unavailable | Generic member-remove action targets admin/owner; target's current role wins and denies | Reuse revoked membership or candidate UUID to bypass consent/self restrictions; no reinstatement/enrollment |
| Administrator roles A1–A3 | Owner eligible for member->admin and existing-admin changes; no effects | Admin promotes another member or itself using forged requested/current role | Member UUID swapped for an owner or foreign-org membership; deny without target disclosure |
| Owner continuity/transfer L3–L5 | Recognized owner request remains Deferred and zero effects | Two owners simultaneously demote/remove each other; no available writer, future protocol required | Owner removal with alleged count=2 from client while stored sole active owner; no count trust or execution |
| Self/lifecycle L1/L2/L7/L8 | Self-leave/status/link request stays Deferred | Admin or member self-promotes through renamed self-service action; Deny | Org admin tries global suspension/linking or reactivates an archived target via ordinary-member add |
| Organization deletion L6 | Owner request Deferred, no deletion/receipt cleanup | Admin disguises delete as metadata patch | Owner uses foreign org/dependency UUID or cleanup cascade to remove retained receipts; unavailable/denied |
| Workspace/producer boundary | Owner with valid grant is delegated/Deferred to future scope evaluator | Owner/admin without grant reads sibling workspace or viewer mutates; never org-policy Allow | Producer calls directory/admin action, or human role submits observations; principal-type separation |
| Evidence/transaction G1–G10 | Same-org current trusted evidence; next assessment sees committed revocation | Alter frozen/cached context or fake stored role; no trusted-caller bypass | Revocation or role change overlaps resolution; defined snapshot semantics, no later use of stale Allow |

Future integration scope after matrix approval: seed tracked synthetic orgs/users/
memberships using the isolated test migrator; evaluate with runtime; verify denied
assessments produce no writes and leave sessions clean. Prove target scoping, bounded
queries, ambiguity/error handling, populated resolution, new-call revocation, and
compatibility with all current provisioning tests. Do not exercise a future writer
and label it implemented. Keep actual SQL denial checks and exact head ACL matrix.

Before any new live test, repeat the full read-only 15432/pipesentinel_test preflight,
roles/head/owners/emptiness/ACLs/hash checks. An accessible TCP port is insufficient.
Any new migration/grant/definer/schema change requires explicit owner review/approval;
no production/dev target, infrastructure, credential or private `.env` change.

## 10. Owner approval record and scope boundary

The owner approved P1–P8 exactly on 2026-12-28, including all six confirmations below. The design approval gate is satisfied; implementation proceeds within this boundary:

1. Owner-only administration of admins, refining the old broad non-owner rule.
2. Name-only metadata updates and basic id/name/slug read eligibility for active members.
3. Active-member directory eligibility for all three human roles, its minimal projection
   and proposed 50/100 pagination; no new listing/projection privilege yet.
4. Ordinary member-add eligibility without silent enrollment: future admission/consent
   workflow, active targets, no reinstatement and no self role mutation.
5. Dedicated Deferred ownership/transfer/delete/self-removal/global lifecycle workflows;
   no claiming last-owner enforcement for an unavailable writer.
6. 03.04 assessment/resolution-only scope: policy Allow never enables an absent write,
   listing, workspace/machine permission, new grant or HTTP route.

If broader metadata/member **execution** or directory output is required in 03.04,
state that explicitly: it changes privacy/privilege/transaction/audit scope and needs
a reviewed design before implementation. Approval of this matrix does not activate
new database privileges. After design approval continue the explicitly requested
03.04.2–03.04.7 scope without stopping for routine implementation choices; stop for
new privileged changes, material unresolved rules, isolation failures or final review.

**DO IT YOURSELF / INTERVIEW READY:** explain why an admin targeting a member differs
from an admin targeting an admin; why role eligibility is not operation availability;
which fields make a directory safe; and why transaction-scoped evidence cannot be
cached as authority. Identify one rejected alternative and a failing test for each
important rule. The owner supplied explicit matrix approval. Final scoped 03.04 acceptance was granted on 2026-12-28 based on the implementation/test evidence linked above.

## References and verification limits

Official guidance reviewed **2026-12-28**: [OWASP authorization guidance](https://cheatsheetseries.owasp.org/cheatsheets/Authorization_Cheat_Sheet.html)
supports checking authorization at trusted boundaries, least privilege and default
denial; it does not select PipeSentinel's business rules. [PostgreSQL 18 isolation](https://www.postgresql.org/docs/18/transaction-iso.html)
and [explicit locking](https://www.postgresql.org/docs/18/explicit-locking.html) explain
snapshot/locking behavior, not correctness of unimplemented services. P1–P8 are now approved; planned tests remain unverified until executed and recorded.
