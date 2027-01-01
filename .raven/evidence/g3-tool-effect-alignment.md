# G3 operational lesson: match tool effect to requested outcome

## Observation

While preparing a local ignored verification script, a session-creation action was used instead of a file-writing action. It created an idle isolated worktree before any task was dispatched. The mismatch was identified, the session was archived, and no repository changes from that worktree were used.

## Reusable lesson

Before invoking a tool, match its side effect to the intended outcome. A file-writing request must use a file-writing operation; a session/agent operation can create a worktree or branch. After any unexpected side effect, inspect only the known affected artifact, stop/close it when safe, and verify the active checkout remains unchanged before continuing.

## Scope and confidence

- This is an observed host-tool workflow failure, not a code defect or test result.
- It generalizes only to environments where file edits and session/worktree creation are separate tool effects.
- No repository source, user identifiers, session identifiers, branch names or paths are included.
