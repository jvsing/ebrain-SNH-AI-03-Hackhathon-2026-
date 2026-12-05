# Organization workspaces: future architecture

**Design only (decision D-14). Nothing here is built**, and the frontend migration must not add organization
tables, endpoints or screens. Status: proposed; needs owner approval before implementation.
Earlier, broader thinking: `docs/archive/scr/SCR-012…SCR-022` (history, not authority).

## 1. Concepts

| Concept | Meaning |
|---|---|
| Personal workspace | Exists today. Exactly one per user. Only its owner reads or writes it. Never visible to any organization |
| Organization | A named group with members |
| Organization workspace | Exactly one per organization in the first release. Holds shared memory |
| Project | Stays a memory **label**. Project-level permissions come in phase 4, not before |
| Membership | A user's role in an organization |
| Publish | A deliberate, previewed **copy** of selected knowledge from a Personal workspace into an organization workspace |

## 2. Roles and permissions

| Action | Owner | Admin | Member | Viewer |
|---|---|---|---|---|
| Read organization memory, evidence, Mesh | yes | yes | yes | yes |
| Submit and publish into the organization | yes | yes | yes | no |
| Forget a session or memory they contributed | yes | yes | yes | no |
| Forget anything in the organization | yes | yes | no | no |
| Invite and remove members and viewers | yes | yes | no | no |
| Change roles of admins and owners | yes | no | no | no |
| Rename or close the organization | yes | no | no | no |

Rules: an organization always has at least one owner (the last owner cannot leave or be demoted). An admin cannot
raise anyone to owner. Removal takes effect on the next request. Whoever left keeps nothing; what they published
stays, with their name as contributor until an owner or admin forgets it.

## 3. Data model

```text
organization(id uuid pk, name, created_by uuid, created_at, closed_at)
organization_member(organization_id fk, user_id uuid, role check in (OWNER,ADMIN,MEMBER,VIEWER),
                    status check in (ACTIVE,REMOVED), joined_at, removed_at, pk(organization_id,user_id))
organization_invite(id pk, organization_id fk, invited_github_login, role, token_hash, expires_at,
                    accepted_by, accepted_at, revoked_at)
workspace  + kind text not null default 'PERSONAL' check in (PERSONAL, ORGANIZATION)
           + organization_id uuid null references organization
           owner_user_id becomes nullable
           check ((kind='PERSONAL' and owner_user_id is not null and organization_id is null)
               or (kind='ORGANIZATION' and owner_user_id is null and organization_id is not null))
           unique(owner_user_id) where kind='PERSONAL';  unique(organization_id)
publication(id pk, workspace_id (target), published_by uuid, published_at, source_workspace_id,
            source_snapshot_hash, item_count)
evidence_item + publication_id uuid null, contributed_by uuid null
```

All existing memory tables stay scoped by `workspace_id`; no existing row moves.

## 4. Security boundaries and tenant isolation

- The client may **name** a workspace; the server **decides**. Per transaction: verify the principal live, check an
  ACTIVE membership for the requested organization workspace, then set `app.user_id`, `app.workspace_id`,
  `app.role`.
- Row-level security stays forced. Workspace tables keep `workspace_id = app.workspace_id`. The `workspace` policy
  becomes: personal rows by owner; organization rows only where an ACTIVE membership for `app.user_id` exists.
  Writes additionally require a writing role, checked in SQL policy and in code.
- A foreign, unknown or removed organization answers exactly like a missing record (404), without counts.
- No query ever spans two workspaces. Search, context, graph and conflicts are computed within one.
- Command-line and agent connections default to Personal. Using an organization needs an explicit workspace choice
  per connection or per call, shown in `whoami`. Agents never publish on their own.

## 5. Private versus shared, and publishing

1. The member selects memories or sessions in their Personal workspace.
2. **Preview** lists exactly what will be copied: claims, quotes, source labels, dates. Items flagged for secrets
   or injection are excluded and named.
3. The member confirms. The server copies into the organization workspace as ordinary submissions: new IDs, new
   evidence, `contributed_by`, `publication_id`.
4. There is **no live link**. Later changes or Forget in Personal do not change the organization copy, and the
   preview says so. The organization copy is forgotten by organization rules.
5. Nothing in an organization ever reveals that a private source exists, beyond "published by <member>".

## 6. Provenance and conflicts across organizational knowledge

- The same engine and rule set apply inside the organization workspace; publishing is a submission, so it can
  Corroborate, Replace, Coexist, Dispute or be Quarantined.
- Independence: two members publishing the same document must count as **one** independent source (content hash and
  independence root carry over). Echo protection applies to anything read from the organization and re-submitted.
- Trust still comes from the source type; a role never raises trust. No one "picks a winner".
- Self-healing stays within a workspace. A dependency never crosses Personal and organization.
- Every record shows contributor, publication and quotes.

## 7. API implications

| Area | Proposal |
|---|---|
| Selection | Path scoped: `/api/v1/orgs/{org_id}/…` mirrors memory operations. Existing `/api/v1/…` stays Personal forever, so current clients keep working |
| New | `GET/POST /api/v1/orgs`, members, invites, `publish/preview`, `publish/confirm` |
| Contract | `Me` gains `organizations: [{id,name,role}]` |
| MCP | optional `workspace` argument on tools, default Personal |
| Web | a workspace switcher in the account area; routes `/o/{org_id}/…`; query keys already include the workspace (PR-16) |

## 8. Migration from personal-only accounts

Expand-only: add columns with defaults, backfill `kind='PERSONAL'`, add constraints after verification, add
policies, deploy code that still serves only Personal, then enable organizations. No data moves; no account changes.
Rollback: disable organization routes; the added columns are harmless.

## 9. Phases (each needs its own approval)

| Phase | Content | Gate |
|---|---|---|
| 1 | Schema expand, membership checks, RLS; no UI | isolation tests with 3 users and 2 organizations |
| 2 | Organizations, invites, roles, read and submit | security review |
| 3 | Publish with preview, provenance, organization Mesh | publish and Forget tests |
| 4 | Project-level permissions, audit view, leaving and closing | |

## 10. Open questions for that future work

Retention when an organization closes; who may publish another member's contribution; whether a Forget in Personal
should offer to forget published copies; free-tier limits with shared use.
