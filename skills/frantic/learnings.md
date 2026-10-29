# Learnings

Mistakes the main thread made, why they happened, and the rule that prevents them. Read before writing the first helper brief of a session. Append an entry whenever a mistake is caught, whether by the user, a helper or yourself. Keep each entry to the four lines below.

When the same root cause shows up twice, promote its rule into the matching section of SKILL.md, then mark the entry `Promoted: SKILL.md §<n>`.

Entry format:

```
## <YYYY-MM-DD> <project>: <short title>
- What happened:
- Root cause:
- Rule:
- Caught by: user | helper | self   (Promoted: no)
```

## 2026-10-29 Auto R: brief contradicted the contract it relied on
- What happened: the removal brief told five spec writers that a category left with no rule returns code 0. The contract (CTR-65) says code 3; code 0 is for a category whose rules don't match.
- Root cause: I paraphrased a spec rule from memory in the brief instead of citing it, and didn't check the file.
- Rule: in briefs, refer to spec behaviour by rule ID ("as CTR-65 says") and don't restate it. If you must restate it, grep the rule first and quote it.
- Caught by: helper (Promoted: no)

## 2026-10-29 Auto R: own suggestion passed on as the user's requirement
- What happened: after the user's "standard library only" decision, I told writers to add helpers "through NewFunctions". That was my idea, not the user's. A writer then built a give-up for class members around it and asked the user to rule on it (OQ-JS-5), when I could have dropped my own suggestion.
- Root cause: the brief mixed the user's verbatim decision with my implementation idea, without labelling which was which.
- Rule: briefs quote user decisions verbatim and label everything else "my suggestion, change it if it gets in the way". When a helper hits a wall caused by a labelled suggestion, decide it yourself; don't escalate it to the user.
- Caught by: helper (Promoted: no)

## 2026-10-29 Auto R: compile checks taken as validation of security rules
- What happened: the plan called the security fix specs ready once every expected output compiled. Spec-only reviewers then found blockers in all five languages: an open-redirect bypass via `///evil.com`, XSS fixes claiming a complete fix (code 1) in `href` and script contexts, injectable ODBC connection strings, and a `~//` local-URL bypass. Behaviour testing was only added when the user asked.
- Root cause: I treated "compiles" as "correct" and planned no step that attacks the fix.
- Rule: for any security rule or fix, the plan includes behaviour probes with the standard payloads for its CWE, plus a benign-input check, before calling it done. Compiling proves syntax only.
- Caught by: user (Promoted: no)

## 2026-10-29 Auto R: session died with no handoff
- What happened: the previous session hit the spend limit with four helpers running. No handoff existed, so the next session rebuilt its state from the transcript and scratchpad.
- Root cause: the handoff was written only when the user signed off, and a cutoff gives no warning.
- Rule: write a checkpoint handoff as soon as helpers are running, and refresh it when the ledger's state changes (new decision, helper reported, commit).
- Caught by: user (Promoted: no)

## 2026-10-29 agent-dashboard / coding-orchestrator: Python rewrite turned LF files into CRLF
- What happened: a `read_text`/`write_text` edit script on Windows rewrote LF files in the kit repo and the installed skill as CRLF.
- Root cause: Python text mode on Windows writes `\n` as `\r\n`.
- Rule: when scripting edits on Windows, use `read_bytes`/`write_bytes` or `open(..., newline='')`, or the Edit tool. Then check that the files' line endings are unchanged, for example by counting `\r\n` against HEAD.
- Caught by: self (Promoted: no)

## 2026-10-29 Auto R: acceptance cases generated before the spec stopped changing
- What happened: the spec-vector cases were extracted at 12:23, the specs kept changing until 13:20, and five implementers started against the stale cases. The Python implementer noticed when 3 of its vectors expected advice text the spec no longer had.
- Root cause: generated test inputs were treated as fixed once committed, and nothing tied them to the spec version they came from.
- Rule: regenerate derived artefacts (test cases, extracted tables) immediately before spawning the helpers that use them, and again after any spec edit, telling running helpers the new commit.
- Caught by: helper (Promoted: no)
