# The task-list skill

The task-list skill shows everything waiting on your input as one numbered list, so asks don't get lost in scrollback while many helpers run. The procedure is in [SKILL.md](../skills/task-list/SKILL.md). It has no Codex version.

## Using it

Say "task list", "what do you need from me", "what's pending" or "what's waiting on me", or type `/task-list` (installed by hand) or `/frantic:task-list` (plugin). The skill first synchronises the pending-decisions file with the conversation: it adds asks still waiting on you and removes ones already decided or done. Then it replies with only the list:

- **Needs your input**: numbered items you must act on (a decision, an approval, a sign-in, or a manual test only you can do), most blocking first, each with one recommendation and a short reason.
- **FYI, no action needed**: work in progress that will need input later.

Answer by number, for example "1 yes, 3 skip". The skill acts on each answer, removes decided lines and confirms in one line per number. If nothing needs input, it says so and lists the FYIs.

## The pending-decisions file

The file is `~/.claude/pending-decisions.md` unless your CLAUDE.md names another path; create it with the line `# Pending decisions` ([install step 3](core.md#3-the-pending-decisions-file)). The main-thread rules write to it whenever something waits on you, and the code skill's approval gate adds its yes/no item there too.

Each item is one line: `- [<project>] Action in one sentence. Detail. Recommend: <option>.` Every project's session shares the file, so updates re-read it right before writing, change only their own project's lines and keep all other lines byte for byte. When a proposal changes, its old line is removed and a new one added, so an old answer can't approve the new version.

## Optional dashboard

If your CLAUDE.md says you use a dashboard that reads this file, yes/no items end with `{ask: yes-no <tag>}`, where the tag is a fresh random 6-hex string, and changed proposals get fresh tags. If CLAUDE.md also names a watcher command, the skill runs it in the background for the open tags and treats each answer it prints as yours; at session start it runs once with a short timeout to pick up answers given while no session was watching. No dashboard is included in this repo; without one, leave the markup out and answer in chat.
