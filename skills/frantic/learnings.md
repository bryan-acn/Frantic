# Learnings

Mistakes the main thread made, why they happened, and the rule that prevents them. Read before writing the first helper brief of a session. Append an entry whenever a mistake is caught, whether by the user, a helper or yourself. Keep each entry to the four lines below.

This file holds only lessons that would still apply in a different repo, told without any one project's internals (no project names, rule IDs, function names or open-question IDs). A lesson that only applies to one repo, and the project-specific detail behind a general lesson, go in that project's `~/.claude/projects/<project slug>/learnings.md` instead.

When the same root cause shows up twice, promote its rule into the matching section of SKILL.md, then mark the entry `Promoted: SKILL.md §<n>`.

Entry format:

```
## <YYYY-MM-DD> <short title>
- What happened:
- Root cause:
- Rule:
- Caught by: user | helper | self   (Promoted: no)
```

## 2026-10-29 Brief contradicted the contract it relied on
- What happened: a brief to several spec writers restated the result a spec rule gives for one case, and got it wrong: it gave the result the spec assigns to a neighbouring case. A helper caught the contradiction.
- Root cause: I paraphrased a spec rule from memory in the brief instead of citing it, and didn't check the file.
- Rule: in briefs, refer to spec behaviour by rule ID ("as <AREA>-<n> says") and don't restate it. If you must restate it, grep the rule first and quote it.
- Caught by: helper (Promoted: no)

## 2026-10-29 Own suggestion passed on as the user's requirement
- What happened: next to a verbatim user decision, the brief told writers how to build the new code. That approach was my idea, not the user's. A writer then accepted a limitation that followed from it and asked the user to rule on it, when I could have dropped my own suggestion.
- Root cause: the brief mixed the user's verbatim decision with my implementation idea, without labelling which was which.
- Rule: briefs quote user decisions verbatim and label everything else "my suggestion, change it if it gets in the way". When a helper hits a wall caused by a labelled suggestion, decide it yourself; don't escalate it to the user.
- Caught by: helper (Promoted: no)

## 2026-10-29 Compile checks taken as validation of security rules
- What happened: the plan called the security fix specs ready once every expected output compiled. Spec-only reviewers then found blocking bypasses in every language the specs covered (open redirect, XSS fixes claimed complete in contexts they don't cover, injection). Behaviour testing was only added when the user asked.
- Root cause: I treated "compiles" as "correct" and planned no step that attacks the fix.
- Rule: for any security rule or fix, the plan includes behaviour probes with the standard payloads for its CWE, plus a benign-input check, before calling it done. Compiling proves syntax only.
- Caught by: user (Promoted: no)

## 2026-10-29 Session died with no handoff
- What happened: the previous session hit the spend limit with four helpers running. No handoff existed, so the next session rebuilt its state from the transcript and scratchpad.
- Root cause: the handoff was written only when the user signed off, and a cutoff gives no warning.
- Rule: write a checkpoint handoff as soon as helpers are running, and refresh it when the ledger's state changes (new decision, helper reported, commit).
- Caught by: user (Promoted: SKILL.md §8)

## 2026-10-29 Python rewrite turned LF files into CRLF
- What happened: a `read_text`/`write_text` edit script on Windows rewrote LF files in the kit repo and the installed skill as CRLF.
- Root cause: Python text mode on Windows writes `\n` as `\r\n`.
- Rule: when scripting edits on Windows, use `read_bytes`/`write_bytes` or `open(..., newline='')`, or the Edit tool. Then check that the files' line endings are unchanged, for example by counting `\r\n` against HEAD.
- Caught by: self (Promoted: no)

## 2026-10-29 Acceptance cases generated before the spec stopped changing
- What happened: test cases derived from the specs were generated, the specs kept changing for about another hour, and the implementers started against the stale cases. One noticed when some of its cases expected text the spec no longer had.
- Root cause: generated test inputs were treated as fixed once committed, and nothing tied them to the spec version they came from.
- Rule: regenerate derived artefacts (test cases, extracted tables) immediately before spawning the helpers that use them, and again after any spec edit, telling running helpers the new commit.
- Caught by: helper (Promoted: no)

## 2026-10-29 Next steps queued behind a test run instead of dispatched
- What happened: when the last implementer reported, I made a fix myself, started the full test run as a background shell, and held every integration step (code map, cleanup, review) until it finished. The user saw no agents running and asked where the work was.
- Root cause: I treated the integration steps as one sequence, without checking which of them actually depended on the run's result.
- Rule: when a helper reports, dispatch at once every next step that doesn't depend on a pending result. Hold back only the ones that do, and tell the user what is running, including background shells, which don't show in the agent list.
- Caught by: user (Promoted: no)

## 2026-11-02 CR check with grep in a shell loop gave false positives
- What happened: a `grep -c $'\r'` inside a Git Bash for-loop reported a CR on every line of six files, while a Python byte count showed 0 CR.
- Root cause: I trusted a shell-quoting-sensitive check without cross-checking it.
- Rule: count CR bytes with Python (`open(f,'rb').read().count(b'\r')`) against the git baseline, not with grep in a shell loop.
- Caught by: self (Promoted: no)

## 2026-11-02 New kit rule not applied to the session that added it
- What happened: this session added the "checkpoint handoff as soon as helpers are running" trigger to SKILL.md section 8, then ran helpers for hours without writing one. The user noticed only that the README didn't mention the trigger.
- Root cause: I treated edits to the kit as work on a document, not as rules that bind the running session, and never re-read the changed sections.
- Rule: after changing the kit mid-session, re-read the changed sections and apply any new rule to the current session at once (here: write the checkpoint).
- Caught by: self (Promoted: no)

## 2026-11-02 Stopped Codex run judged gone while it kept editing
- What happened: after TaskStop on a Codex run's shell I listed the running `codex.exe` processes, decided they predated the run, and told the user nothing was left. The run was alive, kept editing under the old brief, and blocked the next resume.
- Root cause: I compared process creation times in local time with log times in UTC, and assumed TaskStop ends the whole process tree.
- Rule: compare times in one time zone, and confirm a process belongs to a run by its parent chain (the run's `timeout.exe`), not by its start time alone.
- Caught by: self (Promoted: no)
