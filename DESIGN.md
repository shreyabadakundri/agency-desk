# AgencyDesk — Design Notes

## Tenant isolation

Every tenant-owned row carries an `agency_id` foreign key (`projects`, `tasks`, `comments`, `time_entries`, `file_attachments`). Clients and agency memberships also belong to a single agency. API handlers never trust IDs alone: `get_project_for_context` and `get_task_for_context` verify that the resource’s `agency_id` matches the JWT session’s `agency_id`. Cross-tenant ID guessing returns **404** (not 403) to avoid leaking existence.

Agency members are further scoped: non-admins only see projects where they appear in `project_members`. Clients only see projects for their `client_id`.

## Blocking internal content from clients

Tasks, comments, and file attachments have an `is_internal` flag. **Every** client-facing code path applies `is_internal = false`:

- Task lists, search (`?search=`), and status filters
- Single-task fetch by ID
- Comments and file lists
- File download
- Project dashboard counts and hours

Clients cannot create tasks, change status, or set `is_internal` on comments/files. Internal records return 404 to clients, not 403.

## One person, two agencies

Users are global (`users.email` is unique). Access is modeled separately:

- **Agency staff:** `agency_memberships (user_id, agency_id, role)` — unique per pair
- **Client portal:** `client_portal_access (user_id, client_id)` — a user can hold access for clients in different agencies

Login returns all contexts; the user picks one and receives a JWT bound to that `agency_id` + role (or `client_id`). The same email (`client@example.com` in seed data) can portal into Acme Corp (Agency A) and Globex Inc (Agency B) with separate sessions that cannot cross-read projects.

## Edge case: invite races

Pending invites are deduplicated in application logic (`upsert_client_invite`): resending refreshes the token on the existing pending row instead of inserting a duplicate. Accepting an already-accepted invite is idempotent — it returns the user’s login contexts without creating a second `client_portal_access` row. Covered by `test_resend_invite_does_not_duplicate` and `test_accept_invite_twice_is_idempotent`.

## Edge case: removing a project member mid-task

When an admin removes someone from `project_members`, we **clear `assignee_membership_id`** on all tasks in that project assigned to them. Tasks remain on the board with explicit unassigned state. Covered by `test_removing_member_clears_assignments`.
