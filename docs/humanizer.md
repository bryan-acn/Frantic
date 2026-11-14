# The humanizer skill

The humanizer skill rewrites AI-sounding prose so it reads like the writer, without changing what it says. It looks for structural habits first (staged contrasts, one-line closers, forced triads, dashes everywhere, inflated claims, bold labels) and then for stock words and filler. The procedure is in [SKILL.md](../skills/humanizer/SKILL.md). It is a pinned copy of [blader/humanizer](https://github.com/blader/humanizer) with a few accuracy edits, described below.

## Using it

Type `/humanizer` (installed by hand) or `/frantic:humanizer` (plugin) followed by the text or a file path. In Codex, the skill is `humanizer` in `~/.codex/skills/`. A request to wordsmith existing text in the generic skill goes straight to humanizer, then to generic's writing check.

## When the kit runs it

The code and generic skills run humanizer as the last writing step on prose written to a file or sent out: docs, READMEs, PR descriptions, commit bodies and generic deliverables. In a spec file it covers the prose around the numbered rules. It does not run on chat replies, helper briefs or the numbered spec rules themselves.

Whoever writes the prose runs it. A helper's brief says so: Claude helpers invoke the skill, and Codex helpers read its `SKILL.md` by path. The main thread runs it on the PR descriptions and commit bodies it writes. In the generic skill, humanizing comes before the verifier's check, so the verifier sees the final text. The full rule is in [generic's SKILL.md section 1](../skills/generic/SKILL.md#1-main-thread); code's section 1 points to it.

## What it never changes

The kit's rule says the pass must never change facts, numbers, rule IDs, code, commands, paths or quoted text. The skill itself says to keep what the text says, and the vendored copy keeps uncertainty flags, verification notes and training-data or version caveats, which its pattern 23 would otherwise remove. These are model instructions, not mechanical enforcement; generic's verifier checks that no claim, figure or quoted wording changed.

## Where it comes from

[PROVENANCE.md](../skills/humanizer/PROVENANCE.md) records the source:

- Upstream: https://github.com/blader/humanizer, commit `b48c832f0f809c1b5658edbb838c2521b72f2413` (release 4.0.0).
- Only `SKILL.md` and `LICENSE` were taken, read from that commit as bytes from a reviewed clone. Nothing in the clone was run, and every other upstream file was dropped; its `AGENTS.md` tells agents to run commands.
- [edits.patch](../skills/humanizer/edits.patch) is the unified diff from the upstream `SKILL.md` to ours. It removes the lines that tell the model to add facts or reactions of its own, removes the examples whose rewrites state facts the original did not, and adds the line that keeps uncertainty and version caveats.
- `codex/skills/humanizer/` holds byte-identical copies of `SKILL.md` and `LICENSE`, plus a short `PROVENANCE.md` pointer and the Codex `agents/openai.yaml`.

`.gitattributes` marks both copies `-text`, so git never rewrites their line endings and the hashes stay stable.

### The tamper test

[tools/test_humanizer_vendor.py](../tools/test_humanizer_vendor.py) fails when the vendored files drift from PROVENANCE.md. It checks that:

- every vendored file matches its recorded SHA-256, and no unrecorded file has been added;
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
2. Pick the new commit and review what changed in the two files the kit takes: `git -C <new folder>/humanizer diff b48c832f0f809c1b5658edbb838c2521b72f2413 <new commit> -- SKILL.md LICENSE`. Read every changed line. Reject lines that tell the model to run commands, fetch anything, or add facts the source text does not contain.
3. Never execute anything from the clone: no scripts, installers, hooks or `AGENTS.md` instructions. Take `SKILL.md` and `LICENSE` as bytes with `git -C <new folder>/humanizer show <new commit>:SKILL.md` (and `:LICENSE`), redirected to files outside the clone.
4. Re-apply the kit's edits to the new upstream `SKILL.md`. Where `edits.patch` no longer applies, make the same kinds of edit by hand. Regenerate `edits.patch` as the unified diff from the new upstream file to ours, starting at its `--- a/SKILL.md` line.
5. Copy `SKILL.md` and `LICENSE` into both `skills/humanizer/` and `codex/skills/humanizer/`, and copy `edits.patch` into `skills/humanizer/`. Update the commit, release, both SHA-256 tables and the edit summary in `skills/humanizer/PROVENANCE.md`, and the commit in `codex/skills/humanizer/PROVENANCE.md`. Add any newly removed phrase to `REMOVED_PHRASES` in the tamper test.
6. Re-run the tamper test above and the prose tests (`tools/test_kit_prose.py`). Both must pass before the change is committed.

## Licence

Humanizer is MIT-licensed, Copyright (c) 2025 Siqi Chen. Its [LICENSE](../skills/humanizer/LICENSE) is the upstream file, unchanged, and ships with both copies. Thanks to the upstream author for the skill.
