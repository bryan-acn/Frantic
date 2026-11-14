# Install or upgrade Frantic by hand

This guide is written for an agent (Claude Code or Codex) to follow step by step for the user, and works as a checklist for a person too. It covers a fresh by-hand install and an upgrade from the old `frantic` skill, for Claude and for the Codex port. A plugin install has its own short section at the end. Background on each piece is in [core.md](core.md).

Rules for the agent:

- Run the steps in order. After each step, run its check and stop if the result differs from what the step expects; tell the user what you saw.
- Each step gives a `sh` command (macOS, Linux, or Git Bash on Windows) and a PowerShell command. Use one shell for the whole run.
- Shell variables do not carry over between steps. Wherever a step says `<backup>`, use the folder path that step 2 printed, and wherever it says `<python>`, use the command step 4 printed.
- Never touch `~/.claude/projects/` (handoffs, project learnings and memory) or `~/.codex/frantic/` (Codex handoffs and project learnings). Do not read, move, back up or delete anything there.
- Ask the user for a yes where step 4 says so. Do not delete or edit anything before that yes.
- Steps 4 and 6 use Python 3. If step 4 finds no Python 3, make the same edits with your file tools and show the user the same diff.
- Skip the Codex lines if the user does not use the Codex port, and skip the Claude lines if they use only Codex.
- Every block exits 0 on its normal paths and prints a line saying when there is nothing to do. A non-zero exit, or a line starting with `error:` or `fatal:`, is a failure: stop.

## 0. Get the kit

Run from the folder that will hold the clone. Every later command runs from this same folder. The clone command uses the Azure DevOps copy of this repo; if the user clones from another copy, use that copy's URL instead.

Already have a clone in `frantic`: update it (same command in sh and PowerShell).

```sh
git -C frantic pull
```

No clone yet: clone it (same command in sh and PowerShell).

```sh
git clone https://appsecbot@dev.azure.com/appsecbot/Automations/_git/Frantic frantic
```

Check: `frantic/skills/code/SKILL.md`, `frantic/skills/generic/SKILL.md`, `frantic/skills/housekeeping/SKILL.md`, `frantic/skills/humanizer/SKILL.md` and `frantic/templates/CLAUDE.md.snippet` exist.

## 1. Detect what is installed

```sh
for p in ~/.claude/skills/frantic ~/.claude/skills/code ~/.claude/skills/generic ~/.claude/skills/housekeeping ~/.claude/skills/task-list ~/.claude/skills/humanizer \
  ~/.claude/agents/spec-writer.md ~/.claude/agents/implementer.md ~/.claude/agents/reviewer.md \
  ~/.claude/tools ~/.claude/hooks/compaction-handoff.md ~/.claude/CLAUDE.md ~/.claude/pending-decisions.md \
  ~/.codex/skills/frantic ~/.codex/skills/code ~/.codex/skills/generic ~/.codex/skills/housekeeping ~/.codex/skills/humanizer ~/.codex/tools; do
  if [ -e "$p" ]; then echo "present $p"; else echo "absent  $p"; fi
done
ls ~/.codex/agents/frantic_*.toml 2>/dev/null || echo "absent  ~/.codex/agents/frantic_*.toml"
for d in ~/.claude/skills/housekeeping ~/.codex/skills/housekeeping; do
  [ -d "$d" ] || continue
  if grep -qs '^# Housekeeping: Frantic checkpoints and sign-off' "$d/SKILL.md"; then echo "kit housekeeping $d"
  else echo "foreign housekeeping $d: its SKILL.md lacks the kit heading"; fi
done
if [ -f ~/.claude/CLAUDE.md ]; then
  grep -n '^## Staying Responsive' ~/.claude/CLAUDE.md || echo "No Staying Responsive block in ~/.claude/CLAUDE.md"
else echo "No ~/.claude/CLAUDE.md, so no Staying Responsive block"; fi
if command -v claude >/dev/null; then claude plugin details frantic || echo "claude plugin details frantic failed: read its message above"
else echo "claude CLI not on PATH: ask the user whether the frantic plugin is installed"; fi
```

```powershell
foreach ($p in "skills\frantic", "skills\code", "skills\generic", "skills\housekeeping", "skills\task-list", "skills\humanizer", "agents\spec-writer.md", "agents\implementer.md", "agents\reviewer.md", "tools", "hooks\compaction-handoff.md", "CLAUDE.md", "pending-decisions.md") {
  if (Test-Path "$HOME\.claude\$p") { "present ~\.claude\$p" } else { "absent  ~\.claude\$p" } }
foreach ($p in "skills\frantic", "skills\code", "skills\generic", "skills\housekeeping", "skills\humanizer", "tools") {
  if (Test-Path "$HOME\.codex\$p") { "present ~\.codex\$p" } else { "absent  ~\.codex\$p" } }
$codexAgents = Get-ChildItem "$HOME\.codex\agents\frantic_*.toml" -ErrorAction SilentlyContinue
if ($codexAgents) { $codexAgents | ForEach-Object FullName } else { "absent  ~\.codex\agents\frantic_*.toml" }
foreach ($d in "$HOME\.claude\skills\housekeeping", "$HOME\.codex\skills\housekeeping") {
  if (Test-Path $d) { if (Select-String -Path "$d\SKILL.md" -Pattern '^# Housekeeping: Frantic checkpoints and sign-off' -CaseSensitive -Quiet -ErrorAction SilentlyContinue) { "kit housekeeping $d" } else { "foreign housekeeping ${d}: its SKILL.md lacks the kit heading" } } }
$blockLines = if (Test-Path "$HOME\.claude\CLAUDE.md") { Select-String -Path "$HOME\.claude\CLAUDE.md" -Pattern '^## Staying Responsive' }
if ($blockLines) { $blockLines } else { "No Staying Responsive block in ~\.claude\CLAUDE.md (or no CLAUDE.md)" }
if (Get-Command claude -ErrorAction SilentlyContinue) { claude plugin details frantic; if ($LASTEXITCODE -ne 0) { "claude plugin details frantic failed: read its message above"; $global:LASTEXITCODE = 0 } } else { "claude CLI not on PATH: ask the user whether the frantic plugin is installed" }
```

Tell the user what you found, in one line per item:

- `skills/frantic` present: an old install; this run is an upgrade.
- `skills/code` or `skills/housekeeping` present: a newer by-hand install; this run reinstalls it.
- `foreign housekeeping` printed: `skills/housekeeping` is present but its `SKILL.md` lacks the heading `# Housekeeping: Frantic checkpoints and sign-off`, so it is the user's own skill. Tell them it clashes with the kit's `housekeeping` skill, that step 5 would delete it (after step 2's backup), and that step 3 does not save its `learnings.md` for merging into the kit's learnings (the copy stays only in the backup). Get a yes before going on.
- Neither present: a fresh install; steps 3 and 6 have nothing to do.
- `skills/humanizer` present on either side: step 5 replaces it with the kit's pinned copy, and step 2 backs it up. If it is the user's own copy, for example one installed from upstream, say so and let them decide before step 4.
- More than one `## Staying Responsive` line in `CLAUDE.md`: stop and ask the user which block is theirs.
- `claude plugin details frantic` reports the plugin as installed: read [Plugin installs](#plugin-installs) with the user before going on. Running a by-hand copy and the plugin together duplicates the rules.

## 2. Back up everything this run will touch

```sh
backup=~/.claude/backups/frantic-install-$(date +%Y%m%d-%H%M%S)
mkdir -p "$backup/claude/skills" "$backup/claude/agents" "$backup/claude/hooks" "$backup/codex/skills" "$backup/codex/agents"
for d in frantic code generic housekeeping task-list humanizer; do [ -d ~/.claude/skills/$d ] && cp -R ~/.claude/skills/$d "$backup/claude/skills/"; done
for f in spec-writer implementer reviewer; do [ -f ~/.claude/agents/$f.md ] && cp ~/.claude/agents/$f.md "$backup/claude/agents/"; done
[ -d ~/.claude/tools ] && cp -R ~/.claude/tools "$backup/claude/"
[ -f ~/.claude/hooks/compaction-handoff.md ] && cp ~/.claude/hooks/compaction-handoff.md "$backup/claude/hooks/"
[ -f ~/.claude/CLAUDE.md ] && cp ~/.claude/CLAUDE.md "$backup/claude/"
for d in frantic code generic housekeeping humanizer; do [ -d ~/.codex/skills/$d ] && cp -R ~/.codex/skills/$d "$backup/codex/skills/"; done
for f in ~/.codex/agents/frantic_*.toml; do [ -f "$f" ] && cp "$f" "$backup/codex/agents/"; done
[ -d ~/.codex/tools ] && cp -R ~/.codex/tools "$backup/codex/"
echo "Backup folder: $backup"; find "$backup" -type f | sort
```

```powershell
$backup = "$HOME\.claude\backups\frantic-install-$(Get-Date -Format yyyyMMdd-HHmmss)"
New-Item -ItemType Directory -Force "$backup\claude\skills", "$backup\claude\agents", "$backup\claude\hooks", "$backup\codex\skills", "$backup\codex\agents" | Out-Null
foreach ($d in "frantic", "code", "generic", "housekeeping", "task-list", "humanizer") { if (Test-Path "$HOME\.claude\skills\$d") { Copy-Item -Recurse "$HOME\.claude\skills\$d" "$backup\claude\skills\" } }
foreach ($f in "spec-writer", "implementer", "reviewer") { if (Test-Path "$HOME\.claude\agents\$f.md") { Copy-Item "$HOME\.claude\agents\$f.md" "$backup\claude\agents\" } }
if (Test-Path "$HOME\.claude\tools") { Copy-Item -Recurse "$HOME\.claude\tools" "$backup\claude\" }
if (Test-Path "$HOME\.claude\hooks\compaction-handoff.md") { Copy-Item "$HOME\.claude\hooks\compaction-handoff.md" "$backup\claude\hooks\" }
if (Test-Path "$HOME\.claude\CLAUDE.md") { Copy-Item "$HOME\.claude\CLAUDE.md" "$backup\claude\" }
foreach ($d in "frantic", "code", "generic", "housekeeping", "humanizer") { if (Test-Path "$HOME\.codex\skills\$d") { Copy-Item -Recurse "$HOME\.codex\skills\$d" "$backup\codex\skills\" } }
Get-ChildItem "$HOME\.codex\agents\frantic_*.toml" -ErrorAction SilentlyContinue | Copy-Item -Destination "$backup\codex\agents\"
if (Test-Path "$HOME\.codex\tools") { Copy-Item -Recurse "$HOME\.codex\tools" "$backup\codex\" }
"Backup folder: $backup"; Get-ChildItem -Recurse -File $backup | ForEach-Object FullName
```

Check: the printed list has a copy of every item step 1 reported present, except `pending-decisions.md`, which this run never changes. Show the user the backup folder path. To undo the run later, copy these files back.

## 3. Save the learnings

The global learnings file holds lessons the user's sessions recorded. The copy in step 5 would overwrite it, so save it first.

```sh
for side in claude codex; do for d in frantic code housekeeping; do
  skill_dir="$HOME/.$side/skills/$d"
  [ -f "$skill_dir/learnings.md" ] || continue
  if [ "$d" = housekeeping ] && ! grep -qs '^# Housekeeping: Frantic checkpoints and sign-off' "$skill_dir/SKILL.md"; then
    echo "Not saved: $skill_dir/learnings.md belongs to the user's own housekeeping skill (step 2 backed it up)"; continue; fi
  cp "$skill_dir/learnings.md" "<backup>/saved-learnings-$side-$d.md"
done; done
saved_count=0
for f in "<backup>"/saved-learnings-*.md; do [ -f "$f" ] || continue; echo "$f: $(grep -c '^## [0-9]' "$f") entries"; saved_count=$((saved_count + 1)); done
[ "$saved_count" -gt 0 ] || echo "No learnings files found: nothing to save"
```

```powershell
foreach ($side in "claude", "codex") { foreach ($d in "frantic", "code", "housekeeping") {
  $skillDir = "$HOME\.$side\skills\$d"
  if (-not (Test-Path "$skillDir\learnings.md")) { continue }
  if ($d -eq "housekeeping" -and -not (Select-String -Path "$skillDir\SKILL.md" -Pattern '^# Housekeeping: Frantic checkpoints and sign-off' -CaseSensitive -Quiet -ErrorAction SilentlyContinue)) {
    "Not saved: $skillDir\learnings.md belongs to the user's own housekeeping skill (step 2 backed it up)"; continue }
  Copy-Item "$skillDir\learnings.md" "<backup>\saved-learnings-$side-$d.md" } }
$savedFiles = Get-ChildItem "<backup>\saved-learnings-*.md"
if ($savedFiles) { $savedFiles | ForEach-Object { "$($_.FullName): $((Select-String -Path $_.FullName -Pattern '^## [0-9]').Count) entries" } } else { "No learnings files found: nothing to save" }
```

Check: one saved file per learnings file step 1 implies (an old or newer install), except a foreign housekeeping folder's, which the block reports as not saved. Entries are the `## <date> <title>` headings; tell the user how many each file has.

## 4. Prepare the changes and ask for a yes

First find a working Python 3. On Windows, `python3` and sometimes `python` are the Microsoft Store stub, which does not print a Python version, so the check tries `py -3`, then `python`, then `python3`, and accepts the first that prints a `Python 3` version:

```sh
python_command=""
for candidate in "py -3" python python3; do
  if $candidate --version 2>/dev/null | grep -q '^Python 3'; then python_command=$candidate; break; fi
done
if [ -n "$python_command" ]; then echo "Use: $python_command ($($python_command --version))"; else echo "No Python 3 found: make the edits with your file tools"; fi
```

```powershell
$pythonCommand = $null
foreach ($candidate in "py -3", "python", "python3") {
  $parts = $candidate -split ' '
  $arguments = @($parts | Select-Object -Skip 1)
  if (-not $pythonCommand -and (Get-Command $parts[0] -ErrorAction SilentlyContinue)) {
    $version = & $parts[0] @arguments --version 2>$null
    if ("$version" -match '^Python 3') { $pythonCommand = $candidate } } }
if ($pythonCommand) { "Use: $pythonCommand ($version)" } else { "No Python 3 found: make the edits with your file tools" }
```

Use the printed command for `<python>` below and in step 6.

Then write the two helper scripts below into `<backup>`, byte for byte, with your file-writing tool: `<backup>/replace-block.py` and `<backup>/merge-learnings.py`.

`replace-block.py` writes a proposed `CLAUDE.md` with the old `## Staying Responsive` block replaced by the current snippet. The block ends at the next `#` or `##` heading or a `---` line. With no block, it appends the snippet; with more than one, it stops.

```python
import re, sys
claude_md, snippet_path, proposed_path = sys.argv[1:]
with open(snippet_path, encoding="utf-8") as f:
    snippet = f.read()
try:
    with open(claude_md, encoding="utf-8-sig", newline="") as f:
        text = f.read()
except FileNotFoundError:
    text = ""
newline = "\r\n" if "\r\n" in text else "\n"
block = snippet.replace("\n", newline)
lines = text.splitlines(keepends=True)
starts = [i for i, line in enumerate(lines) if line.startswith("## Staying Responsive")]
if len(starts) > 1:
    sys.exit(f"Found {len(starts)} Staying Responsive blocks; stop and ask the user.")
if starts:
    start = starts[0]
    end = start + 1
    while end < len(lines) and not re.match(r"#{1,2} |(?:---|\*\*\*|___)\s*$", lines[end]):
        end += 1
    while end > start + 1 and not lines[end - 1].strip():
        end -= 1
    result = "".join(lines[:start]) + block + "".join(lines[end:])
else:
    separator = "" if not text else newline if text.endswith("\n") else newline * 2
    result = text + separator + block
with open(proposed_path, "w", encoding="utf-8", newline="") as f:
    f.write(result)
print("Replaced the existing block" if starts else "Appended the snippet", "in", proposed_path)
```

`merge-learnings.py` appends each saved `## <date> <title>` entry that the new file lacks, and leaves everything already in the new file alone. Running it twice adds nothing the second time.

```python
import sys
*saved_paths, target_path = sys.argv[1:]
def entries(path):
    found, current, fenced = [], None, False
    with open(path, encoding="utf-8-sig", newline="") as f:
        for line in f:
            if not fenced and line.startswith("## "):
                current = [line]
                found.append(current)
            elif current is not None:
                current.append(line)
            if line.startswith("`" * 3):
                fenced = not fenced
    return found
existing = {entry[0].strip() for entry in entries(target_path)}
added = []
with open(target_path, "a", encoding="utf-8", newline="") as target:
    for path in saved_paths:
        for entry in entries(path):
            title = entry[0].strip()
            if title not in existing:
                target.write("\n" + "".join(entry).rstrip("\r\n") + "\n")
                existing.add(title)
                added.append(title)
print(f"Added {len(added)} entries to {target_path}")
for title in added:
    print("  " + title)
```

Then build the proposed `CLAUDE.md`:

```sh
<python> -I "<backup>/replace-block.py" ~/.claude/CLAUDE.md frantic/templates/CLAUDE.md.snippet "<backup>/CLAUDE.md.proposed"
```

```powershell
<python> -I "<backup>\replace-block.py" "$HOME\.claude\CLAUDE.md" frantic\templates\CLAUDE.md.snippet "<backup>\CLAUDE.md.proposed"
```

Carry the user's customisations from the old block into `<backup>/CLAUDE.md.proposed` with your edit tool. Always delete the `<!-- Optional ... -->` comment line. Then:

- Pending-decisions path: if the old block's pending-decisions bullet named a path other than `~/.claude/pending-decisions.md`, put that path in the new bullet.
- Dashboard bullet: if the old block's dashboard bullet (the line with `Its watcher command is`) has a filled-in watcher command, replace the whole new dashboard bullet with the user's old bullet, unchanged and byte for byte, including any text after the watcher command. If the old block has no dashboard bullet, its bullet still says `<your watcher command>`, or there is no old block, delete the new dashboard bullet.

Note which rule you applied; step 8 checks the result against it.

Show the user the diff. With no `~/.claude/CLAUDE.md` yet, the command diffs against an empty file, so the whole proposed file shows as added:

```sh
if [ -f ~/.claude/CLAUDE.md ]; then current_claude_md=~/.claude/CLAUDE.md; else current_claude_md=/dev/null; echo "No ~/.claude/CLAUDE.md yet: the proposed file is all new"; fi
git diff --no-index -- "$current_claude_md" "<backup>/CLAUDE.md.proposed"
case $? in 0) echo "No CLAUDE.md changes" ;; 1) echo "Diff shown above" ;; *) echo "git diff failed: see the error above"; false ;; esac
```

```powershell
if (Test-Path "$HOME\.claude\CLAUDE.md") { $currentClaudeMd = "$HOME\.claude\CLAUDE.md" } else { $currentClaudeMd = "/dev/null"; "No ~\.claude\CLAUDE.md yet: the proposed file is all new" }
git diff --no-index -- $currentClaudeMd "<backup>\CLAUDE.md.proposed"
if ($LASTEXITCODE -eq 0) { "No CLAUDE.md changes" } elseif ($LASTEXITCODE -eq 1) { "Diff shown above"; $global:LASTEXITCODE = 0 } else { throw "git diff failed: see the error above" }
```

Exit code 1 from `git diff` alone does not prove the diff ran: git also exits 1 when it cannot read a file, printing `error: Could not access`. If you see that line, stop.

Then ask one yes/no question that lists exactly:

- the folders step 5 deletes, from those step 1 found: `~/.claude/skills/frantic`, `code`, `generic`, `housekeeping`, `task-list` and `humanizer`, and `~/.codex/skills/frantic`, `code`, `generic`, `housekeeping` and `humanizer` (all backed up in step 2);
- the files step 5 overwrites: the three agent files, the kit's scripts in `~/.claude/tools/` and `~/.codex/tools/`, the Codex `frantic_*.toml` agents, and `~/.claude/hooks/compaction-handoff.md` if present;
- the `CLAUDE.md` diff above;
- that `~/.claude/projects/` and `~/.codex/frantic/` are not touched.

Without a yes, stop here. Nothing has changed yet except the backup folder.

## 5. Remove the old skill folders and copy the kit

Claude:

```sh
rm -rf ~/.claude/skills/frantic ~/.claude/skills/code ~/.claude/skills/generic ~/.claude/skills/housekeeping ~/.claude/skills/task-list ~/.claude/skills/humanizer
mkdir -p ~/.claude/skills ~/.claude/agents ~/.claude/tools
cp -R frantic/skills/code frantic/skills/generic frantic/skills/housekeeping frantic/skills/task-list frantic/skills/humanizer ~/.claude/skills/
cp frantic/agents/*.md ~/.claude/agents/
find frantic/tools -maxdepth 1 -type f ! -name 'test_*.py' -exec cp {} ~/.claude/tools/ \;
if [ -f ~/.claude/hooks/compaction-handoff.md ]; then cp frantic/hooks/compaction-handoff.md ~/.claude/hooks/ && echo "Updated the compaction hook"
else echo "No compaction hook installed: nothing to update"; fi
```

```powershell
foreach ($d in "frantic", "code", "generic", "housekeeping", "task-list", "humanizer") { if (Test-Path "$HOME\.claude\skills\$d") { Remove-Item -Recurse -Force -Confirm:$false "$HOME\.claude\skills\$d" } }
New-Item -ItemType Directory -Force "$HOME\.claude\skills", "$HOME\.claude\agents", "$HOME\.claude\tools" | Out-Null
Copy-Item -Recurse frantic\skills\code, frantic\skills\generic, frantic\skills\housekeeping, frantic\skills\task-list, frantic\skills\humanizer "$HOME\.claude\skills\"
Copy-Item frantic\agents\*.md "$HOME\.claude\agents\"
Get-ChildItem frantic\tools -File | Where-Object Name -notlike 'test_*.py' | Copy-Item -Destination "$HOME\.claude\tools\"
if (Test-Path "$HOME\.claude\hooks\compaction-handoff.md") { Copy-Item frantic\hooks\compaction-handoff.md "$HOME\.claude\hooks\"; "Updated the compaction hook" } else { "No compaction hook installed: nothing to update" }
```

Codex:

```sh
rm -rf ~/.codex/skills/frantic ~/.codex/skills/code ~/.codex/skills/generic ~/.codex/skills/housekeeping ~/.codex/skills/humanizer
mkdir -p ~/.codex/skills ~/.codex/agents ~/.codex/tools
cp -R frantic/codex/skills/code frantic/codex/skills/generic frantic/codex/skills/housekeeping frantic/codex/skills/humanizer ~/.codex/skills/
cp frantic/codex/agents/*.toml ~/.codex/agents/
find frantic/tools -maxdepth 1 -type f ! -name 'test_*.py' -exec cp {} ~/.codex/tools/ \;
```

```powershell
foreach ($d in "frantic", "code", "generic", "housekeeping", "humanizer") { if (Test-Path "$HOME\.codex\skills\$d") { Remove-Item -Recurse -Force -Confirm:$false "$HOME\.codex\skills\$d" } }
New-Item -ItemType Directory -Force "$HOME\.codex\skills", "$HOME\.codex\agents", "$HOME\.codex\tools" | Out-Null
Copy-Item -Recurse frantic\codex\skills\code, frantic\codex\skills\generic, frantic\codex\skills\housekeeping, frantic\codex\skills\humanizer "$HOME\.codex\skills\"
Copy-Item frantic\codex\agents\*.toml "$HOME\.codex\agents\"
Get-ChildItem frantic\tools -File | Where-Object Name -notlike 'test_*.py' | Copy-Item -Destination "$HOME\.codex\tools\"
```

Check: `~/.claude/skills/frantic` and `~/.codex/skills/frantic` are gone; `code`, `generic`, `housekeeping`, `task-list` and `humanizer` (Codex: `code`, `generic`, `housekeeping` and `humanizer`) each contain a `SKILL.md`; the tools folders hold `check_specs.py`, `frantic_metrics.py` and `README.md` and no `test_*.py`.

The Codex reviewer also needs the `$review-agent` skill, which this repo does not bundle; see [core.md step 8](core.md#8-the-codex-side-port-optional).

## 6. Put the saved learnings back

Skip this step if step 3 saved nothing. The Claude line merges every file step 3 saved for Claude (from an old `frantic` install, a newer `code` or `housekeeping` one, or several), and the Codex line does the same for Codex. Step 3 never saves a foreign housekeeping folder's learnings, so none is merged.

```sh
set -- "<backup>"/saved-learnings-claude-*.md; if [ -f "$1" ]; then <python> -I "<backup>/merge-learnings.py" "$@" ~/.claude/skills/housekeeping/learnings.md; else echo "No saved Claude learnings: nothing to merge"; fi
set -- "<backup>"/saved-learnings-codex-*.md; if [ -f "$1" ]; then <python> -I "<backup>/merge-learnings.py" "$@" ~/.codex/skills/housekeeping/learnings.md; else echo "No saved Codex learnings: nothing to merge"; fi
```

```powershell
<python> -I "<backup>\merge-learnings.py" (Get-ChildItem "<backup>\saved-learnings-claude-*.md").FullName "$HOME\.claude\skills\housekeeping\learnings.md"
<python> -I "<backup>\merge-learnings.py" (Get-ChildItem "<backup>\saved-learnings-codex-*.md").FullName "$HOME\.codex\skills\housekeeping\learnings.md"
```

Check: `grep -c '^## [0-9]'` (PowerShell: the `Select-String` count from step 3) on the new `learnings.md` is at least the largest count step 3 printed for that side. Tell the user which entries were added.

## 7. Replace the CLAUDE.md block

```sh
cp "<backup>/CLAUDE.md.proposed" ~/.claude/CLAUDE.md
[ -f ~/.claude/pending-decisions.md ] || printf '# Pending decisions\n' > ~/.claude/pending-decisions.md
```

```powershell
Copy-Item "<backup>\CLAUDE.md.proposed" "$HOME\.claude\CLAUDE.md"
if (-not (Test-Path "$HOME\.claude\pending-decisions.md")) { [IO.File]::WriteAllText("$HOME\.claude\pending-decisions.md", "# Pending decisions`n") }
```

If the user's block names another pending-decisions path, create that file instead and skip the second line. Check: step 8 checks the new block.

The optional compaction-checkpoint hook needs a `settings.json` entry on a first install; that is in [core.md step 2](core.md#2-the-user-level-rules) and this guide does not add it.

## 8. Verify

Claude:

```sh
ls ~/.claude/skills ~/.claude/tools ~/.claude/agents/spec-writer.md ~/.claude/agents/implementer.md ~/.claude/agents/reviewer.md
echo "Staying Responsive headings: $(grep -c '^## Staying Responsive' ~/.claude/CLAUDE.md)"
echo "Lines naming frantic:generic: $(grep -c 'frantic:generic' ~/.claude/CLAUDE.md)"
echo "Leftover placeholder or optional comment: $(grep -cE '<your watcher command>|<!-- Optional' ~/.claude/CLAUDE.md)"
old_dashboard=$(grep -s 'Its watcher command is' "<backup>/claude/CLAUDE.md" | grep -vF '<your watcher command>')
new_dashboard=$(grep 'Its watcher command is' ~/.claude/CLAUDE.md)
if [ "$new_dashboard" != "$old_dashboard" ]; then echo "error: the dashboard bullet is not the old one unchanged; old: ${old_dashboard:-none}"; false
elif [ -n "$new_dashboard" ]; then echo "Dashboard bullet kept unchanged: $new_dashboard"; else echo "No dashboard bullet"; fi
grep -rnE 'skills/frantic|/frantic([^:/a-z_-]|$)' ~/.claude/skills/code ~/.claude/skills/generic ~/.claude/skills/housekeeping ~/.claude/skills/task-list \
  ~/.claude/agents/spec-writer.md ~/.claude/agents/implementer.md ~/.claude/agents/reviewer.md ~/.claude/tools ~/.claude/CLAUDE.md
case $? in 0) echo "Old frantic references found: show them to the user" ;; 1) echo "No old frantic references" ;; *) echo "error: grep failed: see the error above"; false ;; esac
```

In sh, run the humanizer check as its own block, so a mismatch is its exit code:

```sh
if cmp -s frantic/skills/humanizer/SKILL.md ~/.claude/skills/humanizer/SKILL.md; then echo "Humanizer matches the clone"
else echo "error: ~/.claude/skills/humanizer/SKILL.md is missing or differs from the clone"; false; fi
```

```powershell
Get-ChildItem "$HOME\.claude\skills", "$HOME\.claude\tools" | ForEach-Object FullName
Get-ChildItem "$HOME\.claude\agents\spec-writer.md", "$HOME\.claude\agents\implementer.md", "$HOME\.claude\agents\reviewer.md" | ForEach-Object FullName
$humanizerHashes = Get-FileHash frantic\skills\humanizer\SKILL.md, "$HOME\.claude\skills\humanizer\SKILL.md" -ErrorAction SilentlyContinue
if (@($humanizerHashes).Count -eq 2 -and $humanizerHashes[0].Hash -eq $humanizerHashes[1].Hash) { "Humanizer matches the clone" } else { throw "error: ~\.claude\skills\humanizer\SKILL.md is missing or differs from the clone" }
$global:LASTEXITCODE = 0
$claudeMd = "$HOME\.claude\CLAUDE.md"
"Staying Responsive headings: $(@(Select-String -Path $claudeMd -Pattern '^## Staying Responsive').Count)"
"Lines naming frantic:generic: $(@(Select-String -Path $claudeMd -Pattern 'frantic:generic').Count)"
"Leftover placeholder or optional comment: $(@(Select-String -Path $claudeMd -Pattern '<your watcher command>|<!-- Optional').Count)"
$oldClaudeMd = "<backup>\claude\CLAUDE.md"
$oldDashboard = if (Test-Path $oldClaudeMd) { @(Select-String -Path $oldClaudeMd -Pattern 'Its watcher command is' -SimpleMatch -CaseSensitive | Where-Object { -not $_.Line.Contains('<your watcher command>') } | ForEach-Object Line) -join "`n" } else { "" }
$newDashboard = @(Select-String -Path $claudeMd -Pattern 'Its watcher command is' -SimpleMatch -CaseSensitive | ForEach-Object Line) -join "`n"
if ($newDashboard -cne $oldDashboard) { throw "error: the dashboard bullet is not the old one unchanged; old: $oldDashboard" } elseif ($newDashboard) { "Dashboard bullet kept unchanged: $newDashboard" } else { "No dashboard bullet" }
$searchPaths = "$HOME\.claude\skills\code", "$HOME\.claude\skills\generic", "$HOME\.claude\skills\housekeeping", "$HOME\.claude\skills\task-list", "$HOME\.claude\agents", "$HOME\.claude\tools", "$HOME\.claude\CLAUDE.md"
$missingPaths = @($searchPaths | Where-Object { -not (Test-Path $_) })
if ($missingPaths) { throw "error: not found: $($missingPaths -join ', ')" }
$oldReferences = Get-ChildItem -Recurse -File $searchPaths -ErrorVariable searchErrors | Select-String -Pattern 'skills/frantic|/frantic([^:/a-z_-]|$)' -ErrorVariable +searchErrors
if ($searchErrors) { throw "error: search failed: see the error above" } elseif ($oldReferences) { $oldReferences; "Old frantic references found: show them to the user" } else { "No old frantic references" }
```

Codex:

```sh
ls ~/.codex/skills ~/.codex/tools ~/.codex/agents/frantic_*.toml
grep -rnE 'skills/frantic|/frantic([^:/a-z_-]|$)' ~/.codex/skills/code ~/.codex/skills/generic ~/.codex/skills/housekeeping ~/.codex/tools
case $? in 0) echo "Old frantic references found: show them to the user" ;; 1) echo "No old frantic references" ;; *) echo "error: grep failed: see the error above"; false ;; esac
```

In sh, again as its own block:

```sh
if cmp -s frantic/codex/skills/humanizer/SKILL.md ~/.codex/skills/humanizer/SKILL.md; then echo "Humanizer matches the clone"
else echo "error: ~/.codex/skills/humanizer/SKILL.md is missing or differs from the clone"; false; fi
```

```powershell
Get-ChildItem "$HOME\.codex\skills", "$HOME\.codex\tools", "$HOME\.codex\agents\frantic_*.toml" | ForEach-Object FullName
$humanizerHashes = Get-FileHash frantic\codex\skills\humanizer\SKILL.md, "$HOME\.codex\skills\humanizer\SKILL.md" -ErrorAction SilentlyContinue
if (@($humanizerHashes).Count -eq 2 -and $humanizerHashes[0].Hash -eq $humanizerHashes[1].Hash) { "Humanizer matches the clone" } else { throw "error: ~\.codex\skills\humanizer\SKILL.md is missing or differs from the clone" }
$global:LASTEXITCODE = 0
$searchPaths = "$HOME\.codex\skills\code", "$HOME\.codex\skills\generic", "$HOME\.codex\skills\housekeeping", "$HOME\.codex\tools"
$missingPaths = @($searchPaths | Where-Object { -not (Test-Path $_) })
if ($missingPaths) { throw "error: not found: $($missingPaths -join ', ')" }
$oldReferences = Get-ChildItem -Recurse -File $searchPaths -ErrorVariable searchErrors | Select-String -Pattern 'skills/frantic|/frantic([^:/a-z_-]|$)' -ErrorVariable +searchErrors
if ($searchErrors) { throw "error: search failed: see the error above" } elseif ($oldReferences) { $oldReferences; "Old frantic references found: show them to the user" } else { "No old frantic references" }
```

Check:

- Each side you installed prints `Humanizer matches the clone`.
- No `frantic` folder under either `skills` folder, and the search prints `No old frantic references`. The kit's own files have no such references, so a hit is in the user's own text (for example, another section of `CLAUDE.md`): show it to the user and let them decide; do not edit it. The PowerShell search also covers the user's other agent files and ignores case, so it may show more.
- `Staying Responsive headings: 1`, `Lines naming frantic:generic` at least 1, and `Leftover placeholder or optional comment: 0`.
- The dashboard line follows the rule from step 4: if the old block had a filled-in watcher command, it prints `Dashboard bullet kept unchanged:` and the user's whole old bullet; otherwise it prints `No dashboard bullet`. An `error:` line means the new bullet is not the old one byte for byte: copy the whole old line over again as step 4 says.
- The new block is not a byte copy of `templates/CLAUDE.md.snippet`: it differs from it only by the deleted comment line, the dashboard bullet (deleted, or replaced by the user's old bullet) and the pending-decisions path if the user had their own.

Then tell the user:

- the backup folder path, and that copying its files back undoes the run;
- to start a fresh session (CLAUDE.md changes need one), type `/` and look for `code`, `generic`, `housekeeping`, `task-list` and `humanizer`, then try `/code` on a small coding task, `/generic` on a small research or writing task and `/housekeeping` (expect a handoff with `Ledger: none` and the pending list);
- for Codex, to start a new Codex session and confirm the code, generic, housekeeping and humanizer skills and the three `frantic_*` agents are listed.

## Plugin installs

The plugin needs none of steps 2-8: its SessionStart hook supplies the main-thread rules and its skills use the plugin's own `tools/` folder. Update it with `claude plugin update frantic@frantic`, then start a new session or run `/reload-plugins`. The skills are then `/frantic:code`, `/frantic:generic`, `/frantic:housekeeping`, `/frantic:task-list` and `/frantic:humanizer`. Still create the pending-decisions file as step 7 shows. Our managed settings block the plugin route; see [core.md](core.md#plugin-install-not-available-under-our-managed-settings).

Keep only one install. If step 1 found both the plugin and by-hand copies, ask the user which to keep. To keep the by-hand copy, run `claude plugin disable frantic@frantic`. To keep the plugin, back up as in step 2, then, with the user's yes, delete the by-hand skill folders and agent files and remove the `## Staying Responsive` block from `~/.claude/CLAUDE.md`. That deletes the by-hand `~/.claude/skills/housekeeping/learnings.md` (in an older install, the `learnings.md` under `~/.claude/skills/code/`), so tell the user its entries now exist only in the backup, at `<backup>/claude/skills/housekeeping/learnings.md` (older install: the same file under `<backup>/claude/skills/code/`), and to keep that backup until those entries are merged into the plugin's learnings file (below).

Under a plugin install, the kit's skills keep global learnings in `${CLAUDE_PLUGIN_DATA}/learnings.md`, which Claude Code resolves to `~/.claude/plugins/data/<id>/learnings.md`; the skills create it from the shipped `learnings.md` on first use. The plugin's own files are in `~/.claude/plugins/cache/<marketplace>/<plugin>/<version>/`, where Claude Code's docs say not to write state and each update installs a new version folder, so the kit writes no learnings there. The data folder survives `claude plugin update`; `claude plugin uninstall frantic@frantic` deletes it unless you pass `--keep-data`.

Moving from a by-hand install to the plugin: after the first plugin session has briefed a helper (that creates the file), merge the saved by-hand entries into it. Find `<python>` and write `<backup>/merge-learnings.py` as step 4 shows, then run `<python> -I "<backup>/merge-learnings.py" "<backup>/claude/skills/housekeeping/learnings.md" ~/.claude/plugins/data/<id>/learnings.md` (PowerShell: `<python> -I "<backup>\merge-learnings.py" "<backup>\claude\skills\housekeeping\learnings.md" "$HOME\.claude\plugins\data\<id>\learnings.md"`), where `<id>` is this plugin's folder under `~/.claude/plugins/data/`. In either shell, pass the backup's `code` learnings file in place of the `housekeeping` one for an older install, or pass both if the backup has both. Check as in step 6.

This was checked against Claude Code's plugin docs only; plugin installs could not be tested live under our managed settings.
