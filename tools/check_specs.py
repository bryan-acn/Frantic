"""Checks that the specs in docs/specs follow the spec format (see the README's "Spec checker" section).

Usage, from the project root: python path/to/check_specs.py [--staged]

The project root is the current working directory. --staged checks the git index instead of the
working tree. Prints one line per problem and exits 1, or prints nothing and exits 0.

Tests refs use <path>::<test name>. Python refs retain pytest syntax and AST checks;
other files use exact-case paths and names found in the file text.
"""
import ast
import os
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

RULE_ID = r"[A-Z]+-[1-9][0-9]*"
RULE_ID_ONLY = re.compile(RULE_ID)
RULE_DEFINITION = re.compile(rf"- \*\*({RULE_ID})\*\* ")
SECTION_HEADING = re.compile(r"## (?:[0-9]+\.)?\s*(.*?)\s*$")
SEPARATOR_CELL = re.compile(r":?-+:?")
LINE_NUMBER = re.compile(r"[0-9-]+")
TEST_REF = re.compile(r"(.+\.py)::(?:([A-Za-z_][A-Za-z0-9_]*)::)?([A-Za-z_][A-Za-z0-9_]*)(?:\[.*\])?")
PYTHON_TEST_FORM = "not of the form <path>/test_<name>.py::<test_name> or <path>/<name>_test.py::<test_name> (optionally ::<TestClass>::<test_name>)"
SEPARATOR_CHARS = ",; \t"
CODE_MAP_HEADER = ["Rule", "Code", "Tests"]


class SpecFile:
    def __init__(self, root, path, first_definition_file):
        self.root = root
        self.name = path.name
        self.lines = path.read_text(encoding="utf-8", errors="replace").splitlines()
        self.first_definition_file = first_definition_file
        self.problems = []
        self.file_texts = {}
        self.test_trees = {}

    def report(self, line_index, rule_id, text):
        self.problems.append((line_index, rule_id, text))

    def sections(self, title):
        found = []
        for start, line in enumerate(self.lines):
            heading = SECTION_HEADING.fullmatch(line) if line.startswith("## ") else None
            if heading and heading.group(1) == title:
                end = start + 1
                while end < len(self.lines) and not self.lines[end].startswith("## "):
                    end += 1
                found.append((start, end))
        return found

    def section(self, title):
        found = self.sections(title)
        for extra_start, _ in found[1:]:
            self.report(extra_start, "-", f"more than one {title} section")
        return found[0] if found else None

    def check(self):
        defined = self.check_behaviour()
        self.check_code_map(defined)
        self.check_not_to_be_implemented()
        self.problems.sort(key=lambda problem: problem[0])
        return [f"{self.name}: {rule_id}: {text}" for _, rule_id, text in self.problems]

    def check_behaviour(self):
        defined = {}
        behaviour = self.section("Behaviour")
        if behaviour is None:
            self.report(0, "-", "no Behaviour section")
            return defined
        start, end = behaviour
        for index in range(start + 1, end):
            definition = RULE_DEFINITION.match(self.lines[index])
            if not definition:
                if self.lines[index].startswith("- **"):
                    self.report(index, "-", f"malformed rule definition {quote(self.lines[index])}")
                continue
            rule_id = definition.group(1)
            if rule_id in self.first_definition_file:
                self.report(index, rule_id, f"defined again (first defined in {self.first_definition_file[rule_id]})")
            else:
                self.first_definition_file[rule_id] = self.name
            defined.setdefault(rule_id, index)
        if not defined:
            self.report(start, "-", "no rule defined in the Behaviour section")
        return defined

    def check_code_map(self, defined):
        code_map = self.section("Code map")
        if code_map is None:
            self.report(0, "-", "no Code map section")
            return
        start, end = code_map
        tables = table_line_runs(self.lines, start + 1, end)
        if not tables:
            self.report(start, "-", "no table in the Code map section")
            return
        for extra_table in tables[1:]:
            self.report(extra_table[0], "-", "more than one table in the Code map section")
        table = tables[0]
        header = [cell.strip() for cell in split_cells(self.lines[table[0]])]
        if header != CODE_MAP_HEADER:
            self.report(table[0], "-", "Code map header must be | Rule | Code | Tests |")
            return
        separator = split_cells(self.lines[table[1]]) if len(table) > 1 else []
        if len(separator) != 3 or not all(SEPARATOR_CELL.fullmatch(cell.strip()) for cell in separator):
            self.report(table[0], "-", "Code map header is not followed by a separator row")
            return
        rows = {}
        for index in table[2:]:
            cells = split_cells(self.lines[index])
            rule_cell = cells[0].strip() if cells else ""
            rule_id = rule_cell if RULE_ID_ONLY.fullmatch(rule_cell) else "-"
            if len(cells) != 3:
                self.report(index, rule_id, f"row has {len(cells)} cells, not 3")
                if rule_id != "-":
                    rows.setdefault(rule_id, index)
                continue
            if rule_id == "-":
                self.report(index, "-", f"Rule cell {quote(rule_cell)} is not exactly one rule ID")
            elif rule_id in rows:
                self.report(index, rule_id, "second row for this rule")
            else:
                rows[rule_id] = index
                if rule_id not in defined:
                    self.report(index, rule_id, "row for a rule not defined in this file")
            for problem in self.code_cell_problems(cells[1]) + self.tests_cell_problems(cells[2]):
                self.report(index, rule_id, problem)
        for rule_id, index in defined.items():
            if rule_id not in rows:
                self.report(index, rule_id, "no Code map row")

    def check_not_to_be_implemented(self):
        for index in (index for start, end in self.sections("Code map") for index in range(start, end)):
            line = self.lines[index]
            if "to be implemented" in line.lower():
                cells = split_cells(line) if line.strip().startswith("|") else []
                rule_cell = cells[0].strip() if cells else ""
                rule_id = rule_cell if RULE_ID_ONLY.fullmatch(rule_cell) else "-"
                self.report(index, rule_id, 'Code map says "to be implemented"')

    def code_cell_problems(self, cell):
        refs, leftover = backticked_refs(cell)
        problems = []
        if leftover:
            problems.append(f"Code cell has text outside backticks and parentheses: {quote(leftover)}")
        if not refs:
            problems.append("Code cell has no ref")
        for ref in refs:
            problem = self.code_ref_problem(ref)
            if problem:
                problems.append(f"`{ref}`: {problem}")
        return problems

    def code_ref_problem(self, ref):
        if re.match(r"^[A-Za-z]:[/\\]", ref):
            return "no such path (relative to the repo root, with / and exact case)"
        path_text, has_symbol, symbol = ref.partition(":")
        if "*" in path_text or "?" in path_text:
            return "path has a wildcard"
        target = resolve_exact_case(self.root, path_text)
        if target is None:
            return "no such path (relative to the repo root, with / and exact case)"
        if not has_symbol:
            return None
        if target.is_dir():
            return "symbol given for a directory"
        symbol = symbol.removeprefix("#").removesuffix("()")
        if LINE_NUMBER.fullmatch(symbol):
            return "symbol is a line number or range"
        text = self.read(target)
        if target.suffix == ".tf":
            return terraform_symbol_problem(text, symbol)
        if not has_identifier(text, symbol.split(".")[-1]):
            return "symbol not found"
        return None

    def tests_cell_problems(self, cell):
        trimmed = cell.strip()
        if trimmed.startswith("manual:"):
            return [] if trimmed[len("manual:"):].strip() else ["Tests cell says manual: with no reason"]
        refs, leftover = backticked_refs(cell)
        problems = []
        if leftover:
            problems.append(f"Tests cell has text outside backticks and parentheses: {quote(leftover)}")
        if not refs:
            problems.append("Tests cell has no test ref and no manual: reason")
        for ref in refs:
            problem = self.test_ref_problem(ref)
            if problem:
                problems.append(f"`{ref}`: {problem}")
        return problems

    def test_ref_problem(self, ref):
        path_text, separator, qualified_name = ref.partition("::")
        if not path_text.lower().endswith(".py"):
            test_name = qualified_name.rsplit("::", 1)[-1]
            if not path_text or not separator or not test_name:
                return (
                    "not of the form <path>::<test name> (non-Python) or "
                    + PYTHON_TEST_FORM.removeprefix("not of the form ")
                )
            target = resolve_exact_case(self.root, path_text)
            if target is None or not target.is_file():
                return "no such test file"
            text = self.read(target)
            found = any(quote_char + test_name + quote_char in text for quote_char in ('"', "'", "`"))
            if test_name.isidentifier():
                found = found or re.search(rf"(?<!\w){re.escape(test_name)}[ \t]*\(", text) is not None
            return None if found else "no such test name"
        test_ref = TEST_REF.fullmatch(ref)
        if not test_ref:
            return PYTHON_TEST_FORM
        path_text, class_name, test_name = test_ref.groups()
        file_name = re.split(r"[/\\]", path_text)[-1]
        if not (file_name.startswith("test_") or file_name.endswith("_test.py")):
            return PYTHON_TEST_FORM
        target = resolve_exact_case(self.root, path_text)
        if target is None or not target.is_file():
            return "no such test file"
        tree = self.test_tree(target)
        if tree is None:
            return "test file doesn't parse"
        scope = tree.body
        if class_name is not None:
            classes = [node for node in tree.body if isinstance(node, ast.ClassDef) and node.name == class_name]
            if not class_name.startswith("Test") or not classes:
                return "no such test class"
            scope = classes[-1].body
        is_test = test_name.startswith("test") and any(
            isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)) and node.name == test_name for node in scope
        )
        return None if is_test else "no such test function"

    def test_tree(self, path):
        if path not in self.test_trees:
            try:
                self.test_trees[path] = ast.parse(self.read(path))
            except SyntaxError:
                self.test_trees[path] = None
        return self.test_trees[path]

    def read(self, path):
        if path not in self.file_texts:
            self.file_texts[path] = path.read_text(encoding="utf-8", errors="replace")
        return self.file_texts[path]


def table_line_runs(lines, start, end):
    runs = []
    for index in range(start, end):
        if lines[index].startswith("|"):
            if runs and runs[-1][-1] == index - 1:
                runs[-1].append(index)
            else:
                runs.append([index])
    return runs


def split_cells(line):
    cells = [""]
    in_backticks = False
    for char in line.strip():
        if char == "`":
            in_backticks = not in_backticks
        if char == "|" and not in_backticks:
            cells.append("")
        else:
            cells[-1] += char
    if cells[0].strip() == "":
        cells.pop(0)
    if cells and cells[-1].strip() == "" and line.strip().endswith("|"):
        cells.pop()
    return cells


def backticked_refs(cell):
    """Returns the backticked spans outside parentheses, and any other text left outside parentheses."""
    refs = []
    leftover = ""
    depth = 0
    index = 0
    while index < len(cell):
        char = cell[index]
        if char == "`":
            closing = cell.find("`", index + 1)
            if closing == -1:
                if depth == 0:
                    leftover += cell[index:]
                break
            if depth == 0:
                refs.append(cell[index + 1:closing])
            index = closing + 1
            continue
        if char == "(":
            depth += 1
        elif char == ")" and depth > 0:
            depth -= 1
        elif depth == 0:
            leftover += char
        index += 1
    if depth > 0:
        leftover += "("
    return refs, leftover.strip(SEPARATOR_CHARS)


def resolve_exact_case(root, path_text):
    if path_text.endswith("/"):
        path_text = path_text[:-1]
        must_be_directory = True
    else:
        must_be_directory = False
    if not path_text or "\\" in path_text or ":" in path_text:
        return None
    try:
        resolved_root = Path(root).resolve(strict=True)
        current = resolved_root
        for segment in path_text.split("/"):
            if segment in ("", ".", "..") or not current.is_dir() or segment not in os.listdir(current):
                return None
            current = (current / segment).resolve(strict=True)
            if not current.is_relative_to(resolved_root):
                return None
        if must_be_directory and not current.is_dir():
            return None
    except (OSError, RuntimeError, ValueError):
        return None
    return current


def has_identifier(text, name):
    if not name:
        return False
    return re.search(rf"(?<!\w){re.escape(name)}(?!\w)", text) is not None


def opens_block(text, keyword, *labels):
    quoted_labels = "".join(rf"[ \t]+\"{re.escape(label)}\"" for label in labels)
    return re.search(rf"^[ \t]*{keyword}{quoted_labels}[ \t]*\{{", text, re.MULTILINE) is not None


def assigned_in_locals_block(text, name):
    block_opening = re.compile(r"[ \t]*locals[ \t]*\{")
    assignment = re.compile(rf"[ \t]*{re.escape(name)}[ \t]*=(?!=)")
    lines = text.splitlines()
    for opening, line in enumerate(lines):
        if not block_opening.match(line):
            continue
        depth = 0
        for index in range(opening, len(lines)):
            if index > opening and depth == 1 and assignment.match(lines[index]):
                return True
            depth += lines[index].count("{") - lines[index].count("}")
            if depth <= 0:
                break
    return False


def terraform_symbol_problem(text, symbol):
    parts = symbol.split(".")
    kind = parts[0]
    if kind in ("terraform", "provider") and len(parts) >= 2:
        found = has_identifier(text, parts[-1])
    elif kind in ("variable", "output", "module"):
        if len(parts) < 2:
            return "not a Terraform address"
        found = opens_block(text, kind, parts[1])
    elif kind == "data":
        if len(parts) < 3:
            return "not a Terraform address"
        found = opens_block(text, "data", parts[1], parts[2])
    elif kind == "locals":
        if len(parts) < 2:
            return "not a Terraform address"
        found = assigned_in_locals_block(text, parts[1])
    elif len(parts) >= 2:
        found = opens_block(text, "resource", parts[0], parts[1])
    else:
        return "not a Terraform address"
    return None if found else "symbol not found"


def quote(text, limit=60):
    return '"' + (text if len(text) <= limit else text[:limit] + "...") + '"'


def escape_output(text):
    escapes = {"\r": "\\r", "\n": "\\n", "\t": "\\t"}
    return "".join(escapes.get(character, f"\\x{ord(character):02x}")
                   if ord(character) < 32 or 127 <= ord(character) <= 159 else character
                   for character in text)


def print_output_line(text, *, file=None):
    print(escape_output(text), file=file)


class IndexExportError(Exception):
    """The git index could not be exported into a temporary folder."""


class SpecsUnreadable(Exception):
    def __init__(self, root, error):
        message = "The specs could not be checked because a file could not be read"
        if getattr(error, "filename", None):
            try:
                path = Path(error.filename)
                if not path.is_absolute():
                    path = Path(root) / path
                relative_path = path.resolve().relative_to(Path(root).resolve()).as_posix()
            except (OSError, ValueError, RuntimeError):
                pass
            else:
                message += ": " + relative_path
        super().__init__(message + ".")


def check(root):
    root = Path(root)
    first_definition_file = {}
    problems = []
    try:
        spec_paths = sorted((root / "docs" / "specs").glob("*.md"), key=lambda path: path.name)
        for path in spec_paths:
            if path.name == "README.md":
                continue
            if not path.resolve().is_relative_to(root.resolve()):
                problems.append(f"{path.name}: -: spec file resolves outside the project root")
                continue
            problems += SpecFile(root, path, first_definition_file).check()
    except (OSError, RuntimeError) as error:
        raise SpecsUnreadable(root, error) from error
    return problems


def check_staged(root):
    try:
        export_dir = tempfile.mkdtemp(prefix="check_specs_")
    except OSError as error:
        raise IndexExportError from error
    try:
        try:
            subprocess.run(
                ["git", "checkout-index", "--all", f"--prefix={Path(export_dir).as_posix()}/"],
                cwd=root, check=True, capture_output=True
            )
        except (OSError, subprocess.CalledProcessError) as error:
            raise IndexExportError from error
        report_missing_specs(export_dir)
        return check(export_dir)
    finally:
        shutil.rmtree(export_dir, ignore_errors=True)


def report_missing_specs(root):
    if not (Path(root) / "docs" / "specs").is_dir():
        print_output_line("docs/specs not found; nothing to check.", file=sys.stderr)


def main(arguments):
    root = Path.cwd()
    try:
        if arguments == ["--staged"]:
            problems = check_staged(root)
        elif not arguments:
            report_missing_specs(root)
            problems = check(root)
        else:
            print_output_line("usage: python check_specs.py [--staged] (run from the project root)", file=sys.stderr)
            return 2
    except IndexExportError:
        print_output_line("The git index could not be read.", file=sys.stderr)
        return 2
    except SpecsUnreadable as error:
        print_output_line(str(error), file=sys.stderr)
        return 2
    if problems:
        if hasattr(sys.stdout, "reconfigure"):
            sys.stdout.reconfigure(errors="backslashreplace")
        for problem in problems:
            print_output_line(problem)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
