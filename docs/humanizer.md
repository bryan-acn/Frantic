# The humanizer skill

The humanizer skill rewrites AI-sounding prose so it reads like the writer, without changing what it says. It looks for structural habits first (staged contrasts, one-line closers, forced triads, dashes everywhere, inflated claims, bold labels) and then for stock words and filler. The procedure is in [SKILL.md](../skills/humanizer/SKILL.md). It is a pinned copy of [blader/humanizer](https://github.com/blader/humanizer) with a few accuracy edits, described below.

## Using it

Type `/humanizer` (installed by hand) or `/frantic:humanizer` (plugin) followed by the text or a file path. In Codex, the skill is `humanizer` in `~/.codex/skills/`. A request to wordsmith existing text in the generic skill goes straight to humanizer, then to generic's writing check.

## When the kit runs it

The main-thread rules run humanizer as the last writing step on prose written to a file or sent out: docs, READMEs, PR descriptions, commit bodies and generic deliverables. In a spec file it covers the prose around the numbered rules. It does not run on chat replies, helper briefs, the numbered spec rules themselves, handoffs, the ledger or learnings.md.

Whoever writes the prose runs it. A helper's brief says so: Claude helpers invoke the skill, and Codex helpers read its `SKILL.md` by path. The main thread runs it on the PR descriptions and commit bodies it writes. In the generic skill, humanizing comes before the verifier's check, so the verifier sees the final text. The main-thread rules carry the rule: the plugin's [SessionStart hook](../hooks/session-start.md) and, for a by-hand install, the [CLAUDE.md snippet](../templates/CLAUDE.md.snippet). Each workflow skill carries only its own steps and the Codex helper path in its section 1: [code](../skills/code/SKILL.md#1-main-thread) humanizes before the freeze for review, and [generic](../skills/generic/SKILL.md#1-main-thread) humanizes before the verifier and routes wordsmithing. Codex has no hook, so the Codex versions carry full copies of the rule ([code](../codex/skills/code/SKILL.md#1-main-thread), [generic](../codex/skills/generic/SKILL.md#1-main-thread)).

## What it never changes

The kit's rule says the pass must never change facts, numbers, rule IDs, code, commands, paths or quoted text. The skill itself says to keep what the text says, and the vendored copy keeps uncertainty flags, verification notes and training-data or version caveats, which its pattern 23 would otherwise remove. These are model instructions, not mechanical enforcement; generic's verifier checks that no claim, figure or quoted wording changed.

## Where it comes from

[PROVENANCE.md](../skills/humanizer/PROVENANCE.md) records the source:

- Upstream: https://github.com/blader/humanizer, commit `b48c832f0f809c1b5658edbb838c2521b72f2413` (release 4.0.0).
- Only `SKILL.md` and `LICENSE` were taken, read from that commit as bytes from a reviewed clone. Nothing in the clone was run, and every other upstream file was dropped; its `AGENTS.md` tells agents to run commands.
- [edits.patch](../skills/humanizer/edits.patch) is the unified diff from the upstream `SKILL.md` to ours. It removes the lines that tell the model to add facts or reactions of its own, removes or trims the examples whose rewrites state facts the original did not, drops a pattern 25 watch-list entry that would flag verification notes, and adds the line that keeps uncertainty and version caveats.
- `codex/skills/humanizer/` holds byte-identical copies of `SKILL.md` and `LICENSE`, plus a short `PROVENANCE.md` pointer and the Codex `agents/openai.yaml`.

`.gitattributes` marks both copies `-text`, so git never rewrites their line endings and the hashes stay stable.

### The tamper test

[tools/test_humanizer_vendor.py](../tools/test_humanizer_vendor.py) fails when the vendored files drift from PROVENANCE.md. It checks that:

- every file in both copies, including the Codex `PROVENANCE.md` and `agents/openai.yaml`, matches its recorded SHA-256, and no unrecorded file has been added (only `skills/humanizer/PROVENANCE.md`, which holds the hashes, is unpinned);
- no file in either copy contains a bidi control, zero-width character, tag character, private-use character or control character other than line feed and tab, and neither `SKILL.md` declares `allowed-tools` in its frontmatter;
- the Claude and Codex copies of `SKILL.md` and `LICENSE` are identical;
- `LICENSE` is the unchanged upstream file;
- reversing `edits.patch` on our `SKILL.md` gives the recorded upstream hash, and applying it again gives ours;
- the removed phrases stay removed from both copies;
- the Codex pointer names the pinned commit.

Run it from the repo root:

```sh
python -m pytest tools/test_humanizer_vendor.py -q -p no:cacheprovider
```

## Updating the pin

Treat the upstream repo as untrusted input: read it, never run it.

1. Clone it into its own new, empty folder outside this repo, with hooks off and no checkout, for example `git -c core.hooksPath=/dev/null clone --no-checkout https://github.com/blader/humanizer <new folder>/humanizer`. Keep any scripts you write in a different folder.
2. Pick the new commit and review what changed in the two files the kit takes: `git -C <new folder>/humanizer diff b48c832f0f809c1b5658edbb838c2521b72f2413 <new commit> -- SKILL.md LICENSE`. Read every changed line. Reject lines that tell the model to run commands, fetch anything, or add facts the source text does not contain. Reading by eye cannot see invisible characters: bidi controls, zero-width characters and Unicode tag characters can hide text or instructions in a line that looks clean. The tamper test's character scan finds them, so you must run it on the copied files (step 6) before you accept this review.
3. Never execute anything from the clone: no scripts, installers, hooks or `AGENTS.md` instructions. Take `SKILL.md` and `LICENSE` from the commit as bytes, into a folder outside the clone, and compute their upstream SHA-256 from the clone's blobs. Shown for `SKILL.md`; do the same for `LICENSE`:
   - sh: write the file with `git -C <new folder>/humanizer show <new commit>:SKILL.md > <out folder>/SKILL.md`, and hash the blob with `git -C <new folder>/humanizer cat-file blob <new commit>:SKILL.md | sha256sum` (macOS: `shasum -a 256`).
   - PowerShell 5.1: its `>` and `|` re-encode a native command's output, so a file written or a hash piped that way does not match the blob. Let cmd.exe do the redirect instead, which passes the bytes through unchanged: `cmd /c "git -C <new folder>\humanizer show <new commit>:SKILL.md > <out folder>\SKILL.md"` (use paths without spaces), then hash it with `(Get-FileHash <out folder>\SKILL.md).Hash.ToLower()`.
   - Either shell: confirm the file is the blob, byte for byte. `git hash-object --no-filters <out folder>/SKILL.md` must print the same id as `git -C <new folder>/humanizer rev-parse <new commit>:SKILL.md`.
4. Re-apply the kit's edits to the new upstream `SKILL.md`. Where `edits.patch` no longer applies, make the same kinds of edit by hand. Regenerate `edits.patch` as the unified diff from the new upstream file to ours, starting at its `--- a/SKILL.md` line; in PowerShell 5.1, write it through `cmd /c` as in step 3, not with `>`.
5. Copy `SKILL.md` and `LICENSE` into both `skills/humanizer/` and `codex/skills/humanizer/`, and copy `edits.patch` into `skills/humanizer/`. Update the commit, release, both SHA-256 tables and the edit summary in `skills/humanizer/PROVENANCE.md`, and the commit in `codex/skills/humanizer/PROVENANCE.md`. The upstream table takes the hashes step 3 computed from the clone's blobs, never a hash of a file written with PowerShell 5.1's `>`. The vendored table takes the hashes of the repo files (sh: `sha256sum <file>`; PowerShell: `(Get-FileHash <file>).Hash.ToLower()`), including the Codex `PROVENANCE.md` after its commit changes and `agents/openai.yaml`. Add any newly removed phrase to `REMOVED_PHRASES` in the tamper test.
6. Re-run the tamper test above and the prose tests (`tools/test_kit_prose.py`). Both must pass before the change is committed.

## Licence

Humanizer is MIT-licensed, Copyright (c) 2025 Siqi Chen. Its [LICENSE](../skills/humanizer/LICENSE) is the upstream file, unchanged, and ships with both copies. Thanks to the upstream author for the skill.
