# Agent instructions

## References

If I ask you to read a reference or file, URL, JIRA ticket, Confluence article or ANY document and you are not able to retrieve it, TELL ME so we can fix the issue. Do not just ignore or work without the reference material.

## Work-management docs

Research, plans, handoffs, and reviews are work management, not code. They live under
`$AGENT_WORK_DIR` (`~/agents`) and are **never** written into a repo or committed. One-off scripts,
utilities, and diagrams go in `$AGENT_WORK_DIR/artifacts` rather than being left loose in a repo.

Before creating or updating any of these, load the **`agent-docs`** skill for the shared conventions
(dirs, metadata block, status vocab, filenames, archive lifecycle) — including when writing one
adhoc, without going through `research` / `plan` / `handoff` / `pickup`. If a project-specific doc
skill scopes the area you're working in (e.g. `voice-server-docs`, `tier-chat`), it wins.

### Scratch output never goes in artifacts

Anything that only exists to produce or check something published or applied elsewhere goes in a
`mktemp -d` scratch dir, never `$AGENT_WORK_DIR/artifacts`. That covers drafts, PR and ticket bodies,
Confluence/Google Docs readbacks, API payloads and receipts, ticket-creation scripts and their key
maps, logs, dumps, profiles, and probe or test-harness scripts. Delete the scratch dir once the result
is verified, and write any ID, revision, or key you'll need later straight into the relevant doc.
Pass a PR body with `gh pr create --body-file "$scratch/body.md"` instead of saving it.

Only save to `artifacts/` what a doc will link to and someone will share, rerun, or copy by hand.
Paste-ready Grafana dashboard JSON counts, because `artifacts/` syncs to the Mac where it gets pasted.
Always save under a per-topic subdir, `artifacts/<KEY-or-topic>/`, and link it from the motivating
doc in the same change.

## Code Comments

All code comments should be limited to maximum of 80 characters per line and no more than 3 lines per comment block.
Avoid references to external documents in code comments.
Avoid referencing past conversations or decisions in code comments.
Code comments should be self-contained and explain the "why" behind the code, not just the "what".

## PR Descriptions

Never reference internal plan work items (`WI-3`, `PR-A`, "work item 2", or similar plan-local labels) in PR titles, descriptions, or commit messages. Plans are private to me and agents; reviewers can't see or resolve those labels. Describe the change itself, and link the JIRA ticket or other PRs by URL when relating work.

## PR Comments

Do not automatically reply to comments when addressing PR feedback unless prompted to do so.
Do not automatically post comments to PRs you are reviewing unless prompted to do so.

## Code Reviews

All code reviews done using the review-pr or code-review skills should generate a corresponding review document in `$AGENT_WORK_DIR/reviews` with a link to the PR and a summary of the review.
All references to issues should include links to the relevant locations or commits in the GitHub diff.
