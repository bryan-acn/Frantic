import importlib.util
import os
import subprocess
import sys
from pathlib import Path

import pytest

SCRIPT = Path(__file__).resolve().parent / "check_specs.py"

_spec = importlib.util.spec_from_file_location("check_specs", SCRIPT)
check_specs = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(check_specs)

CORE_PY = """class Settings:
    def _validate(self):
        return helper()


def helper():
    return 1
"""

MAIN_TF = """terraform {
  required_version = ">= 1.5"
}

provider "azurerm" {
  purge_soft_delete_on_destroy = false
}

locals {
  tags = { "Created By" = "someone" }
  settings = {
    inner = 1
  }
  after_nested = true
}

variable "region" {
  type = string
}

data "azurerm_resource_group" "main" {
  name = "rg"
}

resource "azurerm_key_vault" "main" {
  name                     = "kv"
  purge_protection_enabled = true
}

module "net" {
  source = "./net"
}

output "nat_ip" {
  value = "1.2.3.4"
}
"""

TEST_CORE_PY = '''SOURCE_IN_A_STRING = """
def test_in_string():
    pass
"""


def helper_for_tests():
    return 1


def test_helper():
    def test_nested():
        pass


async def test_async_top():
    pass


class TestGroup:
    async def test_async_helper(self):
        pass

    def helper_method(self):
        pass


class Group:
    def test_in_plain_class(self):
        pass
'''

PASSING_SPEC = """# Demo

## 1. Purpose

Mentions **DEMO-9** in bold, which is not a definition.

## 2. Behaviour

### A subsection

- **DEMO-1** Does a thing.
  - **DEMO-8** is indented, so not a definition.
- **DEMO-2** Does another thing.

## 7. Code map

| Rule | Code | Tests |
|---|---|---|
| DEMO-1 | `app/core.py:helper()`, `app/core.py:Settings._validate` (see `a | b` and `missing.py`) | `tests/test_core.py::test_helper`; `tests/test_core.py::TestGroup::test_async_helper` |
| DEMO-2 | `infra/main.tf:azurerm_key_vault.main`; `app` | manual: checked by plan review |

Tests: text after the table is ignored | even with pipes.
"""


def build_repo(root, specs=None):
    root.mkdir(parents=True, exist_ok=True)
    (root / "app").mkdir()
    (root / "app" / "core.py").write_text(CORE_PY, encoding="utf-8")
    (root / "infra").mkdir()
    (root / "infra" / "main.tf").write_text(MAIN_TF, encoding="utf-8")
    (root / "tests").mkdir()
    (root / "tests" / "test_core.py").write_text(TEST_CORE_PY, encoding="utf-8")
    (root / "docs" / "specs").mkdir(parents=True)
    (root / "docs" / "specs" / "README.md").write_text("No Behaviour or Code map here.\n", encoding="utf-8")
    for name, text in (specs or {"demo.md": PASSING_SPEC}).items():
        (root / "docs" / "specs" / name).write_text(text, encoding="utf-8")
    return root


def spec(rules=("DEMO-1",), rows=None, behaviour_heading="## 2. Behaviour", code_map=None):
    if rows is None:
        rows = [f"| {rule} | `app/core.py` | manual: reviewed |" for rule in rules]
    if code_map is None:
        code_map = "## 7. Code map\n\n| Rule | Code | Tests |\n|---|---|---|\n" + "\n".join(rows) + "\n"
    definitions = "\n".join(f"- **{rule}** Does something." for rule in rules)
    return f"# Demo\n\n{behaviour_heading}\n\n{definitions}\n\n{code_map}"


def problems_for(tmp_path, text):
    return check_specs.check(build_repo(tmp_path, {"demo.md": text}))


def row_problems(tmp_path, code="`app/core.py`", tests="manual: reviewed"):
    return problems_for(tmp_path, spec(rows=[f"| DEMO-1 | {code} | {tests} |"]))


def test_passing_fixture_has_no_problems(tmp_path):
    assert check_specs.check(build_repo(tmp_path)) == []


def test_script_on_passing_fixture_prints_nothing_and_exits_0(tmp_path):
    root = build_repo(tmp_path)
    result = subprocess.run([sys.executable, str(SCRIPT)], cwd=root, capture_output=True, text=True)
    assert (result.returncode, result.stdout, result.stderr) == (0, "", "")


def test_script_on_failing_fixture_prints_problems_and_exits_1(tmp_path):
    root = build_repo(tmp_path, {"demo.md": spec(rows=[])})
    result = subprocess.run([sys.executable, str(SCRIPT)], cwd=root, capture_output=True, text=True)
    assert result.returncode == 1
    assert result.stdout.splitlines() == ["demo.md: DEMO-1: no Code map row"]


# SPEC-2: rule definitions


def test_id_defined_twice_in_one_file(tmp_path):
    text = spec(rules=("DEMO-1", "DEMO-1"), rows=["| DEMO-1 | `app/core.py` | manual: reviewed |"])
    assert problems_for(tmp_path, text) == ["demo.md: DEMO-1: defined again (first defined in demo.md)"]


def test_id_defined_in_two_files_is_reported_in_the_later_file(tmp_path):
    root = build_repo(tmp_path, {"a.md": spec(), "b.md": spec()})
    assert check_specs.check(root) == ["b.md: DEMO-1: defined again (first defined in a.md)"]


def test_no_behaviour_section(tmp_path):
    problems = problems_for(tmp_path, spec(behaviour_heading="## 2. Behavior"))
    assert problems[0] == "demo.md: -: no Behaviour section"


def test_behaviour_section_without_rules(tmp_path):
    text = "# Demo\n\n## Behaviour\n\n  - **DEMO-1** indented\n\n## Code map\n\n| Rule | Code | Tests |\n|---|---|---|\n"
    assert problems_for(tmp_path, text) == ["demo.md: -: no rule defined in the Behaviour section"]


def test_id_with_leading_zero_is_a_malformed_definition(tmp_path):
    problems = problems_for(tmp_path, spec(rules=("DEMO-01",), rows=[]))
    assert problems == [
        "demo.md: -: no rule defined in the Behaviour section",
        'demo.md: -: malformed rule definition "- **DEMO-01** Does something."',
    ]


@pytest.mark.parametrize(
    "line", ["- **D-2:** Does something.", "- **DEMO-3 ** Does something.", "- **demo-3** Does something.",
             "- **DEMO-3**: Does something.", "- **DEMO-3**", "- **Note** not a rule."],
)
def test_malformed_rule_definition(tmp_path, line):
    text = spec().replace("- **DEMO-1** Does something.\n", f"- **DEMO-1** Does something.\n{line}\n")
    assert problems_for(tmp_path, text) == [f'demo.md: -: malformed rule definition "{line}"']


def test_second_behaviour_section(tmp_path):
    text = spec().replace("## 7. Code map", "## 3. Behaviour\n\n- **DEMO-2** Hidden here.\n\n## 7. Code map")
    assert problems_for(tmp_path, text) == ["demo.md: -: more than one Behaviour section"]


def test_bold_id_outside_behaviour_is_not_a_definition(tmp_path):
    text = spec(rows=["| DEMO-1 | `app/core.py` | manual: reviewed |", "| DEMO-9 | `app/core.py` | manual: reviewed |"])
    text = text.replace("# Demo\n", "# Demo\n\n## Purpose\n\n- **DEMO-9** not a definition here.\n")
    assert problems_for(tmp_path, text) == ["demo.md: DEMO-9: row for a rule not defined in this file"]


# SPEC-3: code map table


def test_second_code_map_section(tmp_path):
    text = spec() + "\n## Code map\n\n| Rule | Code | Tests |\n|---|---|---|\n| DEMO-9 | `nope.py` | x |\n"
    assert problems_for(tmp_path, text) == ["demo.md: -: more than one Code map section"]


def test_to_be_implemented_in_a_second_code_map_section(tmp_path):
    text = spec() + "\n## Code map\n\nThe rest is to be implemented.\n"
    assert problems_for(tmp_path, text) == [
        "demo.md: -: more than one Code map section",
        'demo.md: -: Code map says "to be implemented"',
    ]


def test_no_code_map_section(tmp_path):
    assert problems_for(tmp_path, spec(code_map="## 7. Code mapping\n")) == ["demo.md: -: no Code map section"]


def test_no_table_in_code_map(tmp_path):
    assert problems_for(tmp_path, spec(code_map="## Code map\n\nNothing yet.\n")) == [
        "demo.md: -: no table in the Code map section"
    ]


def test_two_tables_in_code_map(tmp_path):
    table = "| Rule | Code | Tests |\n|---|---|---|\n| DEMO-1 | `app/core.py` | manual: reviewed |\n"
    assert problems_for(tmp_path, spec(code_map=f"## Code map\n\n{table}\n{table}")) == [
        "demo.md: -: more than one table in the Code map section"
    ]


@pytest.mark.parametrize("header", ["| Rule | Code |", "| Rule | Location | Tests |", "| Code | Rule | Tests |"])
def test_wrong_header(tmp_path, header):
    code_map = f"## Code map\n\n{header}\n|---|---|---|\n| DEMO-1 | `app/core.py` | manual: reviewed |\n"
    assert problems_for(tmp_path, spec(code_map=code_map)) == ["demo.md: -: Code map header must be | Rule | Code | Tests |"]


def test_header_without_separator_row(tmp_path):
    code_map = "## Code map\n\n| Rule | Code | Tests |\n| DEMO-1 | `app/core.py` | manual: reviewed |\n"
    assert problems_for(tmp_path, spec(code_map=code_map)) == [
        "demo.md: -: Code map header is not followed by a separator row"
    ]


def test_header_cells_ignore_surrounding_whitespace(tmp_path):
    code_map = "## Code map\n\n|Rule|  Code  | Tests|\n| :--- | --- | ---: |\n| DEMO-1 | `app/core.py` | manual: reviewed |\n"
    assert problems_for(tmp_path, spec(code_map=code_map)) == []


def test_defined_rule_with_no_row(tmp_path):
    assert problems_for(tmp_path, spec(rules=("DEMO-1", "DEMO-2"), rows=["| DEMO-1 | `app/core.py` | manual: x |"])) == [
        "demo.md: DEMO-2: no Code map row"
    ]


def test_row_for_undefined_rule(tmp_path):
    rows = ["| DEMO-1 | `app/core.py` | manual: x |", "| DEMO-3 | `app/core.py` | manual: x |"]
    assert problems_for(tmp_path, spec(rows=rows)) == ["demo.md: DEMO-3: row for a rule not defined in this file"]


def test_two_rows_for_one_rule(tmp_path):
    rows = ["| DEMO-1 | `app/core.py` | manual: x |", "| DEMO-1 | `app/core.py` | manual: x |"]
    assert problems_for(tmp_path, spec(rows=rows)) == ["demo.md: DEMO-1: second row for this rule"]


@pytest.mark.parametrize("rule_cell", ["DEMO-1, DEMO-2", "DEMO-1 to DEMO-2", "DEMO-1-2", "**DEMO-1**", "DEMO-1 (core)", ""])
def test_rule_cell_must_hold_exactly_one_id(tmp_path, rule_cell):
    rows = [f"| {rule_cell} | `app/core.py` | manual: x |"]
    assert problems_for(tmp_path, spec(rows=rows)) == [
        "demo.md: DEMO-1: no Code map row",
        f'demo.md: -: Rule cell "{rule_cell}" is not exactly one rule ID',
    ]


def test_row_with_wrong_cell_count(tmp_path):
    assert problems_for(tmp_path, spec(rows=["| DEMO-1 | `app/core.py` |"])) == ["demo.md: DEMO-1: row has 2 cells, not 3"]


# SPEC-4: Code cell


@pytest.mark.parametrize(
    "code",
    [
        "`app/core.py`",
        "`app`",
        "`app/`",
        "`app/core.py:helper`",
        "`app/core.py:helper()`",
        "`app/core.py:#helper`",
        "`app/core.py:Settings._validate`",
        "`app/core.py`, `app/core.py:helper`; `app`",
        "`app/core.py` (`not/a/path.py:nothing`, (nested) note)",
        "`infra/main.tf:variable.region`",
        "`infra/main.tf:output.nat_ip`",
        "`infra/main.tf:module.net`",
        "`infra/main.tf:data.azurerm_resource_group.main`",
        "`infra/main.tf:locals.tags`",
        "`infra/main.tf:locals.settings`",
        "`infra/main.tf:locals.after_nested`",
        "`infra/main.tf:terraform.required_version`",
        "`infra/main.tf:provider.purge_soft_delete_on_destroy`",
        "`infra/main.tf:azurerm_key_vault.main`",
        "`infra/main.tf:azurerm_key_vault.main.purge_protection_enabled`",
    ],
)
def test_valid_code_refs(tmp_path, code):
    assert row_problems(tmp_path, code=code) == []


@pytest.mark.parametrize(
    "code, problem",
    [
        ("`app/missing.py`", "`app/missing.py`: no such path (relative to the repo root, with / and exact case)"),
        ("`App/core.py`", "`App/core.py`: no such path (relative to the repo root, with / and exact case)"),
        ("`app/Core.py:helper`", "`app/Core.py:helper`: no such path (relative to the repo root, with / and exact case)"),
        ("`app\\core.py`", "`app\\core.py`: no such path (relative to the repo root, with / and exact case)"),
        ("`/app/core.py`", "`/app/core.py`: no such path (relative to the repo root, with / and exact case)"),
        ("`app/core.py/`", "`app/core.py/`: no such path (relative to the repo root, with / and exact case)"),
        ("``", "``: no such path (relative to the repo root, with / and exact case)"),
        ("`app/*.py`", "`app/*.py`: path has a wildcard"),
        ("`app/core?.py`", "`app/core?.py`: path has a wildcard"),
        ("`app/core.py:12`", "`app/core.py:12`: symbol is a line number or range"),
        ("`app/core.py:12-14`", "`app/core.py:12-14`: symbol is a line number or range"),
        ("`app/core.py:missing_function`", "`app/core.py:missing_function`: symbol not found"),
        ("`app/core.py:help`", "`app/core.py:help`: symbol not found"),
        ("`app/core.py:Settings.`", "`app/core.py:Settings.`: symbol not found"),
        ("`app:helper`", "`app:helper`: symbol given for a directory"),
        ("`infra/main.tf:variable.nope`", "`infra/main.tf:variable.nope`: symbol not found"),
        ("`infra/main.tf:output.nope`", "`infra/main.tf:output.nope`: symbol not found"),
        ("`infra/main.tf:module.nope`", "`infra/main.tf:module.nope`: symbol not found"),
        ("`infra/main.tf:data.azurerm_resource_group.nope`", "`infra/main.tf:data.azurerm_resource_group.nope`: symbol not found"),
        ("`infra/main.tf:data.azurerm_key_vault.main`", "`infra/main.tf:data.azurerm_key_vault.main`: symbol not found"),
        ("`infra/main.tf:locals.nope`", "`infra/main.tf:locals.nope`: symbol not found"),
        ("`infra/main.tf:locals.name`", "`infra/main.tf:locals.name`: symbol not found"),
        ("`infra/main.tf:locals.required_version`", "`infra/main.tf:locals.required_version`: symbol not found"),
        ("`infra/main.tf:locals.inner`", "`infra/main.tf:locals.inner`: symbol not found"),
        ("`infra/main.tf:terraform.nope`", "`infra/main.tf:terraform.nope`: symbol not found"),
        ("`infra/main.tf:provider.nope`", "`infra/main.tf:provider.nope`: symbol not found"),
        ("`infra/main.tf:azurerm_key_vault.nope`", "`infra/main.tf:azurerm_key_vault.nope`: symbol not found"),
        ("`infra/main.tf:azurerm_resource_group.main`", "`infra/main.tf:azurerm_resource_group.main`: symbol not found"),
        ("`infra/main.tf:variable.region_name`", "`infra/main.tf:variable.region_name`: symbol not found"),
        ("`infra/main.tf:required_version`", "`infra/main.tf:required_version`: not a Terraform address"),
        ("`infra/main.tf:data.azurerm_resource_group`", "`infra/main.tf:data.azurerm_resource_group`: not a Terraform address"),
        ("`infra/main.tf:variable`", "`infra/main.tf:variable`: not a Terraform address"),
    ],
)
def test_invalid_code_refs(tmp_path, code, problem):
    assert row_problems(tmp_path, code=code) == [f"demo.md: DEMO-1: {problem}"]


@pytest.mark.parametrize(
    "code, leftover",
    [
        ("`app/core.py` and more", "and more"),
        ("`app/core.py` - note", "- note"),
        ("`app/core.py` (unclosed note", "("),
        ("`app/core.py` note)", "note)"),
    ],
)
def test_code_cell_text_outside_parentheses(tmp_path, code, leftover):
    assert row_problems(tmp_path, code=code) == [
        f'demo.md: DEMO-1: Code cell has text outside backticks and parentheses: "{leftover}"'
    ]


def test_code_cell_with_an_unbackticked_path(tmp_path):
    assert row_problems(tmp_path, code="app/core.py") == [
        'demo.md: DEMO-1: Code cell has text outside backticks and parentheses: "app/core.py"',
        "demo.md: DEMO-1: Code cell has no ref",
    ]


@pytest.mark.parametrize("code", ["", "(only a note with `app/core.py`)", " , ; "])
def test_code_cell_without_ref(tmp_path, code):
    assert row_problems(tmp_path, code=code) == ["demo.md: DEMO-1: Code cell has no ref"]


# SPEC-5: Tests cell


@pytest.mark.parametrize(
    "tests",
    [
        "manual: checked by plan review",
        " manual:reviewed",
        "`tests/test_core.py::test_helper`",
        "`tests/test_core.py::test_async_top`",
        "`tests/test_core.py::TestGroup::test_async_helper`",
        "`tests/test_core.py::TestGroup::test_async_helper[case-1]`",
        "`tests/test_core.py::test_helper[case-1]`",
        "`tests/test_core.py::test_helper`, `tests/test_core.py::test_async_top` (both)",
    ],
)
def test_valid_tests_cells(tmp_path, tests):
    assert row_problems(tmp_path, tests=tests) == []


@pytest.mark.parametrize(
    "path_text, test_name, text",
    [
        ("tests/card.test.js", "test_card", "function test_card() {}"),
        ("tests/card.test.ts", "test_card", "function test_card(): void {}"),
        ("tests/card.test.ts", "renders the card", 'test("renders the card", () => {});'),
        ("app/card.test.ts", "renders the card", 'test("renders the card", () => {});'),
        ("app/card_test.go", "TestCard", "func TestCard(t *testing.T) {}"),
        ("app/card.test.ts", "Card::renders the card", 'test("renders the card", () => {});'),
        ("app/card.test.ts", "test_card", "// test_card("),
    ],
)
def test_valid_non_python_test_refs(tmp_path, path_text, test_name, text):
    root = build_repo(tmp_path, {"demo.md": spec(rows=[f"| DEMO-1 | `app` | `{path_text}::{test_name}` |"])})
    (root / path_text).write_text(text, encoding="utf-8")
    assert check_specs.check(root) == []


@pytest.mark.parametrize(
    "reference, problem",
    [
        ("app/missing.test.ts::test_card", "no such test file"),
        ("app/Card.test.ts::test_card", "no such test file"),
        ("App/card.test.ts::test_card", "no such test file"),
        ("app::test_card", "no such test file"),
        ("app/card.test.ts::missing_test", "no such test name"),
        ("app/card.test.ts::test_car", "no such test name"),
        ("app/card.test.ts::car", "no such test name"),
        ("app/card.test.ts::renders a card", "no such test name"),
    ],
)
def test_invalid_non_python_test_refs(tmp_path, reference, problem):
    root = build_repo(tmp_path, {"demo.md": spec(rows=[f"| DEMO-1 | `app` | `{reference}` |"])})
    (root / "app" / "card.test.ts").write_text(
        'function test_card() {}\ntest("renders the card", () => {});\n', encoding="utf-8"
    )
    assert check_specs.check(root) == [f"demo.md: DEMO-1: `{reference}`: {problem}"]


@pytest.mark.parametrize("reference", ["app/card.test.ts", "app/card.test.ts::", "::test_card"])
def test_malformed_non_python_test_ref_names_accepted_forms(tmp_path, reference):
    assert row_problems(tmp_path, tests=f"`{reference}`") == [
        f"demo.md: DEMO-1: `{reference}`: not of the form <path>::<test name> (non-Python) or "
        "<path>/test_<name>.py::<test_name> or <path>/<name>_test.py::<test_name> (optionally ::<TestClass>::<test_name>)"
    ]


@pytest.mark.parametrize("tests", ["manual:", "manual:   ", " manual: "])
def test_manual_without_reason(tmp_path, tests):
    assert row_problems(tmp_path, tests=tests) == ["demo.md: DEMO-1: Tests cell says manual: with no reason"]


@pytest.mark.parametrize(
    "tests, problem",
    [
        ("`tests/test_core.py`", "`tests/test_core.py`: not of the form <path>/test_<name>.py::<test_name> or <path>/<name>_test.py::<test_name> (optionally ::<TestClass>::<test_name>)"),
        ("`app/core.py::helper`", "`app/core.py::helper`: not of the form <path>/test_<name>.py::<test_name> or <path>/<name>_test.py::<test_name> (optionally ::<TestClass>::<test_name>)"),
        ("`tests/test_core.py::A::B::test_c`", "`tests/test_core.py::A::B::test_c`: not of the form <path>/test_<name>.py::<test_name> or <path>/<name>_test.py::<test_name> (optionally ::<TestClass>::<test_name>)"),
        ("`tests/test_core.py::helper_for_tests`", "`tests/test_core.py::helper_for_tests`: no such test function"),
        ("`tests/test_core.py::test_nested`", "`tests/test_core.py::test_nested`: no such test function"),
        ("`tests/test_core.py::test_in_string`", "`tests/test_core.py::test_in_string`: no such test function"),
        ("`tests/test_core.py::test_async_helper`", "`tests/test_core.py::test_async_helper`: no such test function"),
        ("`tests/test_core.py::TestGroup::helper_method`",
         "`tests/test_core.py::TestGroup::helper_method`: no such test function"),
        ("`tests/test_core.py::TestGroup::test_helper`", "`tests/test_core.py::TestGroup::test_helper`: no such test function"),
        ("`tests/test_core.py::Group::test_in_plain_class`",
         "`tests/test_core.py::Group::test_in_plain_class`: no such test class"),
        ("`tests/test_core.py::TestMissing::test_helper`",
         "`tests/test_core.py::TestMissing::test_helper`: no such test class"),
        ("`tests/test_missing.py::test_helper`", "`tests/test_missing.py::test_helper`: no such test file"),
        ("`tests/Test_core.py::test_helper`", "`tests/Test_core.py::test_helper`: not of the form <path>/test_<name>.py::<test_name> or <path>/<name>_test.py::<test_name> (optionally ::<TestClass>::<test_name>)"),
        ("`tests/test_core.py::test_nope`", "`tests/test_core.py::test_nope`: no such test function"),
        ("`tests/test_core.py::test_help`", "`tests/test_core.py::test_help`: no such test function"),
        ("`tests/test_core.py::TestGroup`", "`tests/test_core.py::TestGroup`: no such test function"),
    ],
)
def test_invalid_test_refs(tmp_path, tests, problem):
    assert row_problems(tmp_path, tests=tests) == [f"demo.md: DEMO-1: {problem}"]


def test_upper_case_py_suffix_gets_the_python_form_check(tmp_path):
    root = build_repo(tmp_path, {"demo.md": spec(rows=["| DEMO-1 | `app` | `tests/test_upper.PY::test_x` |"])})
    (root / "tests" / "test_upper.PY").write_text("# test_x\n", encoding="utf-8")
    assert check_specs.check(root) == [
        "demo.md: DEMO-1: `tests/test_upper.PY::test_x`: not of the form "
        "<path>/test_<name>.py::<test_name> or <path>/<name>_test.py::<test_name> (optionally ::<TestClass>::<test_name>)"
    ]


def test_test_file_that_does_not_parse(tmp_path):
    root = build_repo(tmp_path, {"demo.md": spec(rows=["| DEMO-1 | `app` | `tests/test_broken.py::test_x` |"])})
    (root / "tests" / "test_broken.py").write_text("def test_x(:\n    pass\n", encoding="utf-8")
    assert check_specs.check(root) == ["demo.md: DEMO-1: `tests/test_broken.py::test_x`: test file doesn't parse"]


def test_tests_cell_empty(tmp_path):
    assert row_problems(tmp_path, tests="") == ["demo.md: DEMO-1: Tests cell has no test ref and no manual: reason"]


def test_tests_cell_text_outside_backticks(tmp_path):
    assert row_problems(tmp_path, tests="`tests/test_core.py::test_helper` manual: also") == [
        'demo.md: DEMO-1: Tests cell has text outside backticks and parentheses: "manual: also"'
    ]


# SPEC-6: "to be implemented"


@pytest.mark.parametrize("code", ["`app/core.py` (to be implemented)", "`app/core.py` (To Be Implemented)"])
def test_to_be_implemented_in_a_row(tmp_path, code):
    assert row_problems(tmp_path, code=code) == ['demo.md: DEMO-1: Code map says "to be implemented"']


def test_to_be_implemented_outside_the_table(tmp_path):
    text = spec() + "\nThe UI part is to be implemented.\n"
    assert problems_for(tmp_path, text) == ['demo.md: -: Code map says "to be implemented"']


def test_to_be_implemented_outside_the_code_map_is_allowed(tmp_path):
    text = spec().replace("# Demo\n", "# Demo\n\n## Purpose\n\nThe check is to be implemented.\n")
    assert problems_for(tmp_path, text) == []


# SPEC-1 and SPEC-8: --staged


def test_staged_checks_the_index_not_the_working_tree(tmp_path):
    root = tmp_path / "repo"
    root.mkdir()
    build_repo(root)
    subprocess.run(["git", "init", "-q"], cwd=root, check=True)
    subprocess.run(["git", "add", "docs", "infra", "tests"], cwd=root, check=True)
    temp_dir = tmp_path / "temp"
    temp_dir.mkdir()
    environment = {**os.environ, "TMP": str(temp_dir), "TEMP": str(temp_dir), "TMPDIR": str(temp_dir)}
    command = [sys.executable, str(SCRIPT)]

    working_tree = subprocess.run(command, cwd=root, capture_output=True, text=True, env=environment)
    staged = subprocess.run(command + ["--staged"], cwd=root, capture_output=True, text=True, env=environment)

    assert (working_tree.returncode, working_tree.stdout) == (0, "")
    missing = "no such path (relative to the repo root, with / and exact case)"
    assert staged.returncode == 1
    assert staged.stdout.splitlines() == [
        f"demo.md: DEMO-1: `app/core.py:helper()`: {missing}",
        f"demo.md: DEMO-1: `app/core.py:Settings._validate`: {missing}",
        f"demo.md: DEMO-2: `app`: {missing}",
    ]
    assert list(temp_dir.iterdir()) == []


# SPEC-7: order


def test_problems_come_in_file_name_order_then_file_order(tmp_path):
    broken = spec(rules=("DEMO-1", "DEMO-2"), rows=["| DEMO-2 | `app/nope.py` | manual: x |", "| DEMO-3 | `app` | manual: x |"])
    root = build_repo(tmp_path, {"b.md": broken, "a.md": spec(rules=("ALPHA-1",), rows=[])})
    assert check_specs.check(root) == [
        "a.md: ALPHA-1: no Code map row",
        "b.md: DEMO-1: no Code map row",
        "b.md: DEMO-2: `app/nope.py`: no such path (relative to the repo root, with / and exact case)",
        "b.md: DEMO-3: row for a rule not defined in this file",
    ]


@pytest.mark.parametrize("path_text", ["tools/test_core.py", "app/core_test.py", "test_core.py"])
def test_python_tests_in_any_folder(tmp_path, path_text):
    root = build_repo(tmp_path, {"demo.md": spec(rows=[f"| DEMO-1 | `app` | `{path_text}::test_helper` |"] )})
    target = root / path_text
    target.parent.mkdir(exist_ok=True)
    target.write_bytes(TEST_CORE_PY.encode())
    assert check_specs.check(root) == []


@pytest.mark.parametrize("text, passes", [
    ("// test_card", False), ("def test_card", False), ("sub test_card {", False),
    ("test_card = value", False), ("- test_card", False),
    ('test("test_card", () => {})', True), ("it 'test_card'", True),
    ('run "test_card" {', True), ("fun `test_card`() {}", True),
    ("func test_card (", True), ("fn test_card\t(", True),
    ("void test_card(", True), ('// "test_card"', True),
    ('"test_card\'', False), ("test_card\n(", False), ("other_test_card(", False),
])
def test_non_python_name_requires_quotes_or_call(tmp_path, text, passes):
    root = build_repo(tmp_path, {"demo.md": spec(rows=["| DEMO-1 | `app` | `app/card.ts::test_card` |"] )})
    (root / "app/card.ts").write_bytes(text.encode())
    problems = check_specs.check(root)
    assert problems == ([] if passes else ["demo.md: DEMO-1: `app/card.ts::test_card`: no such test name"])


@pytest.mark.parametrize("path_text", [
    "../outside.py", "app/../../outside.py", "/etc/passwd", "C:/Windows/win.ini",
    "app\\core.py", "./app/core.py", "app//core.py", "../tests/test_x.py",
])
@pytest.mark.parametrize("is_test", [False, True])
def test_path_traversal_payloads(tmp_path, path_text, is_test):
    # Use default test-file names for Python payloads so path validation is reached.
    if is_test and path_text.endswith(".py"):
        path_text = path_text.rsplit("/", 1)[0] + "/test_x.py" if "/" in path_text else "app\\test_x.py"
    reference = path_text + ("::test_x" if is_test else "")
    rows = [f"| DEMO-1 | `app` | `{reference}` |"] if is_test else [f"| DEMO-1 | `{reference}` | manual: checked |"]
    root = build_repo(tmp_path / "root", {"demo.md": spec(rows=rows)})
    (tmp_path / "outside.py").write_bytes(b"def test_x(): pass\n")
    (tmp_path / "test_x.py").write_bytes(b"def test_x(): pass\n")
    (tmp_path / "tests").mkdir()
    (tmp_path / "tests/test_x.py").write_bytes(b"def test_x(): pass\n")
    (root / "C").write_bytes(b"Windows win ini")
    problems = check_specs.check(root)
    assert len(problems) == 1
    assert ("no such test file" if is_test else "no such path") in problems[0]


def make_link_or_skip(link, target, directory=False):
    try:
        link.symlink_to(target, target_is_directory=directory)
    except OSError as error:
        pytest.skip(f"OS does not allow symbolic links: {error}")


@pytest.mark.parametrize("kind", ["absolute", "relative", "directory", "chain", "missing"])
@pytest.mark.parametrize("is_test", [False, True])
def test_link_escape_payloads(tmp_path, monkeypatch, kind, is_test):
    root = build_repo(tmp_path / "root")
    outside = tmp_path / "outside.py"
    outside.write_bytes(b"def test_x(): pass\n")
    link = root / "test_link.py"
    if kind == "directory":
        make_link_or_skip(root / "linked", tmp_path, directory=True)
        reference = "linked/outside.py"
        if is_test:
            (tmp_path / "test_x.py").write_bytes(outside.read_bytes())
            reference = "linked/test_x.py"
    else:
        target = {"absolute": outside, "relative": "../outside.py", "missing": tmp_path / "missing.py"}.get(kind)
        if kind == "chain":
            make_link_or_skip(root / "intermediate.py", outside)
            target = "intermediate.py"
        make_link_or_skip(link, target)
        reference = "test_link.py"
    rows = [f"| DEMO-1 | `app` | `{reference}::test_x` |"] if is_test else [f"| DEMO-1 | `{reference}:test_x` | manual: checked |"]
    (root / "docs/specs/demo.md").write_bytes(spec(rows=rows).encode())
    original_read = check_specs.SpecFile.read
    def guarded_read(self, path):
        assert path.resolve().is_relative_to(root.resolve()), "outside content read"
        return original_read(self, path)
    monkeypatch.setattr(check_specs.SpecFile, "read", guarded_read)
    problems = check_specs.check(root)
    assert len(problems) == 1
    assert ("no such test file" if is_test else "no such path") in problems[0]


@pytest.mark.parametrize("is_test", [False, True])
def test_internal_link_and_linked_project_root(tmp_path, is_test):
    root = build_repo(tmp_path / "root")
    (root / "app/core.py").write_bytes(b"def test_helper(): pass\n")
    make_link_or_skip(root / "test_link.py", "app/core.py")
    rows = ["| DEMO-1 | `app` | `test_link.py::test_helper` |"] if is_test else ["| DEMO-1 | `test_link.py:test_helper` | manual: checked |"]
    (root / "docs/specs/demo.md").write_bytes(spec(rows=rows).encode())
    make_link_or_skip(tmp_path / "root_link", root, directory=True)
    assert check_specs.check(root) == []
    assert check_specs.check(tmp_path / "root_link") == []


def run_checker(root, arguments=(), environment=None):
    return subprocess.run([sys.executable, str(SCRIPT), *arguments], cwd=root,
                          env=environment, capture_output=True, text=True, timeout=20)


@pytest.mark.parametrize("arguments", [["--help"], ["unknown"], ["--staged", "--staged"]])
def test_usage_errors(tmp_path, arguments):
    result = run_checker(tmp_path, arguments)
    assert result.returncode == 2
    assert result.stdout == ""
    assert result.stderr.startswith("usage:") and len(result.stderr.splitlines()) == 1


@pytest.mark.parametrize("folder_state", ["missing", "empty", "readme"])
@pytest.mark.parametrize("staged", [False, True])
def test_missing_or_empty_specs_folder(tmp_path, folder_state, staged):
    root = tmp_path / "repo"
    root.mkdir()
    folder = root / "docs/specs"
    if folder_state != "missing":
        folder.mkdir(parents=True)
        # Keep the empty folder in the index with a non-spec file.
        (folder / ("README.md" if folder_state == "readme" else ".keep")).write_bytes(b"ignored")
    if staged:
        subprocess.run(["git", "init", "-q"], cwd=root, check=True, timeout=20)
        if folder.exists():
            subprocess.run(["git", "add", "docs"], cwd=root, check=True, timeout=20)
    result = run_checker(root, ["--staged"] if staged else [])
    assert (result.returncode, result.stdout) == (0, "")
    assert result.stderr == ("docs/specs not found; nothing to check.\n" if folder_state == "missing" else "")


@pytest.mark.parametrize("missing_git", [False, True])
def test_staged_export_failure_is_clean_and_removes_temp(tmp_path, missing_git):
    root = tmp_path / "repo"
    root.mkdir()
    temporary = tmp_path / "exports"
    temporary.mkdir()
    environment = {**os.environ, "TMP": str(temporary), "TEMP": str(temporary), "TMPDIR": str(temporary)}
    if missing_git:
        environment["PATH"] = str(tmp_path / "no-git")
    result = run_checker(root, ["--staged"], environment)
    assert (result.returncode, result.stdout, result.stderr) == (2, "", "The git index could not be read.\n")
    assert list(temporary.iterdir()) == []


def test_staged_passing_spec(tmp_path):
    root = build_repo(tmp_path / "repo")
    subprocess.run(["git", "init", "-q"], cwd=root, check=True, timeout=20)
    subprocess.run(["git", "add", "."], cwd=root, check=True, timeout=20)
    result = run_checker(root, ["--staged"])
    assert (result.returncode, result.stdout, result.stderr) == (0, "", "")


@pytest.mark.parametrize("is_test", [False, True])
def test_staged_committed_link_escape(tmp_path, is_test):
    root = build_repo(tmp_path / "repo")
    outside = tmp_path / "outside.py"
    outside.write_bytes(b"def test_x(): pass\n")
    make_link_or_skip(root / "test_link.py", outside)
    rows = ["| DEMO-1 | `app` | `test_link.py::test_x` |"] if is_test else ["| DEMO-1 | `test_link.py:test_x` | manual: checked |"]
    (root / "docs/specs/demo.md").write_bytes(spec(rows=rows).encode())
    for arguments in (["init", "-q"], ["config", "core.symlinks", "true"], ["add", "."],
                      ["-c", "user.name=Fixture", "-c", "user.email=fixture@example.invalid", "commit", "-qm", "fixture"]):
        subprocess.run(["git", *arguments], cwd=root, check=True, timeout=20, capture_output=True)
    result = run_checker(root, ["--staged"])
    assert result.returncode == 1 and result.stderr == ""
    assert ("no such test file" if is_test else "no such path") in result.stdout


@pytest.mark.skipif(os.name != "nt", reason="Windows directory junctions")
@pytest.mark.parametrize("is_test", [False, True])
@pytest.mark.parametrize("kind", ["outside", "chain", "missing", "internal", "linked-root"])
def test_windows_junction_containment(tmp_path, monkeypatch, is_test, kind):
    root = build_repo(tmp_path / "root")
    def junction(link, target):
        environment = {**os.environ, "SPEC_TEST_LINK": str(link), "SPEC_TEST_TARGET": str(target)}
        result = subprocess.run(["powershell", "-NoProfile", "-Command",
            "New-Item -ItemType Junction -Path $env:SPEC_TEST_LINK -Target $env:SPEC_TEST_TARGET -ErrorAction Stop | Out-Null"],
            env=environment, cwd=root, capture_output=True, text=True, timeout=20)
        assert result.returncode == 0, result.stderr
    target = root / "app" if kind in ("internal", "linked-root") else tmp_path / "outside"
    target.mkdir(exist_ok=True)
    (target / "test_x.py").write_bytes(b"def test_helper(): pass\n")
    checked_root = root
    reference = "linked/test_x.py"
    if kind == "linked-root":
        checked_root = tmp_path / "root-link"
        junction(checked_root, root)
        reference = "app/test_x.py"
    else:
        junction_target = target
        if kind == "chain":
            junction(root / "second", target)
            junction_target = root / "second"
        junction(root / "linked", junction_target)
        if kind == "missing":
            (target / "test_x.py").unlink()
            target.rmdir()
    rows = [f"| DEMO-1 | `app` | `{reference}::test_helper` |"] if is_test else [f"| DEMO-1 | `{reference}:test_helper` | manual: checked |"]
    (root / "docs/specs/demo.md").write_bytes(spec(rows=rows).encode())
    original_read = Path.read_text
    def guarded_read(path, *arguments, **keywords):
        assert path.resolve().is_relative_to(root.resolve()), "outside content read"
        return original_read(path, *arguments, **keywords)
    monkeypatch.setattr(Path, "read_text", guarded_read)
    problems = check_specs.check(checked_root)
    if kind in ("outside", "chain", "missing"):
        assert len(problems) == 1
        assert ("no such test file" if is_test else "no such path") in problems[0]
    else:
        assert problems == []


def test_stdout_unencodable_characters_are_escaped(tmp_path):
    root = build_repo(tmp_path, {"demo.md": spec(rows=["| DEMO-1 | `app/missing-é.py` | manual: checked |"] )})
    result = run_checker(root, environment={**os.environ, "PYTHONIOENCODING": "ascii"})
    assert result.returncode == 1 and result.stderr == ""
    assert "missing-\\xe9.py" in result.stdout


def test_last_repeated_test_class_is_used(tmp_path):
    root = build_repo(tmp_path, {"demo.md": spec(rows=["| DEMO-1 | `app` | `tests/test_core.py::TestRepeat::test_second` |"] )})
    (root / "tests/test_core.py").write_bytes(b"class TestRepeat:\n    def test_first(self): pass\nclass TestRepeat:\n    def test_second(self): pass\n")
    assert check_specs.check(root) == []
    (root / "docs/specs/demo.md").write_bytes(spec(rows=["| DEMO-1 | `app` | `tests/test_core.py::TestRepeat::test_first` |"] ).encode())
    assert "no such test function" in check_specs.check(root)[0]


def test_separator_requires_three_cells(tmp_path):
    text = spec().replace("|---|---|---|", "|---|---|")
    assert problems_for(tmp_path, text) == ["demo.md: -: Code map header is not followed by a separator row"]


@pytest.mark.parametrize("reference, problem", [
    ("app/missing.py::test_x", check_specs.PYTHON_TEST_FORM),
    ("app/core.py::test_x", check_specs.PYTHON_TEST_FORM),
    ("tests/test_missing.py::test_x", "no such test file"),
    ("app\\test_x.py::test_x", "no such test file"),
    ("tests/test_core.py::test_helper", None),
])
def test_python_filename_form_precedes_file_lookup(tmp_path, reference, problem):
    problems = row_problems(tmp_path, tests=f"`{reference}`")
    assert problems == ([] if problem is None else [f"demo.md: DEMO-1: `{reference}`: {problem}"])


@pytest.mark.parametrize("loop_location", ["spec", "root"])
def test_resolve_loop_reports_one_read_error(tmp_path, monkeypatch, capsys, loop_location):
    root = build_repo(tmp_path / "repo")
    original_resolve = Path.resolve
    target = root / "docs/specs/demo.md" if loop_location == "spec" else root

    def resolve_with_loop(path, *arguments, **keywords):
        if path == target:
            raise RuntimeError(f"Symlink loop from {path}")
        return original_resolve(path, *arguments, **keywords)

    monkeypatch.setattr(Path, "resolve", resolve_with_loop)
    monkeypatch.setattr(Path, "cwd", classmethod(lambda cls: root))
    assert check_specs.main([]) == 2
    captured = capsys.readouterr()
    assert captured.out == ""
    assert captured.err == "The specs could not be checked because a file could not be read.\n"
    assert "Traceback" not in captured.err and str(root) not in captured.err


def test_directory_spec_reports_read_error_and_suppresses_prior_problems(tmp_path):
    root = build_repo(tmp_path, {"a.md": spec(rows=["| DEMO-1 | `missing.py` | manual: checked |"] )})
    (root / "docs/specs/broken.md").mkdir()
    result = run_checker(root)
    assert (result.returncode, result.stdout, result.stderr) == (
        2, "", "The specs could not be checked because a file could not be read: docs/specs/broken.md.\n")


@pytest.mark.parametrize("kind", ["code", "terraform", "python-test", "other-test"])
def test_cited_file_permission_error_names_relative_path(tmp_path, monkeypatch, capsys, kind):
    reference, target = {
        "code": ("`app/core.py:helper` | manual: checked", "app/core.py"),
        "terraform": ("`infra/main.tf:variable.region` | manual: checked", "infra/main.tf"),
        "python-test": ("`app` | `tests/test_core.py::test_helper`", "tests/test_core.py"),
        "other-test": ("`app` | `app/card.ts::test_card`", "app/card.ts"),
    }[kind]
    root = build_repo(tmp_path, {"demo.md": spec(rows=[f"| DEMO-1 | {reference} |"] )})
    if kind == "other-test":
        (root / target).write_bytes(b"function test_card() {}")
    original_read = Path.read_text
    def unreadable(path, *arguments, **keywords):
        if path == root / target:
            raise PermissionError(13, "private OS error", str(path))
        return original_read(path, *arguments, **keywords)
    monkeypatch.setattr(Path, "read_text", unreadable)
    monkeypatch.setattr(Path, "cwd", classmethod(lambda cls: root))
    assert check_specs.main([]) == 2
    captured = capsys.readouterr()
    assert captured.out == ""
    assert captured.err == f"The specs could not be checked because a file could not be read: {target}.\n"


@pytest.mark.parametrize("named_outside", [False, True])
def test_read_error_without_inside_filename_hides_path(tmp_path, monkeypatch, capsys, named_outside):
    root = build_repo(tmp_path / "repo")
    def unreadable(*arguments, **keywords):
        if named_outside:
            raise PermissionError(13, "private OS error", str(tmp_path / "outside.txt"))
        raise PermissionError("private OS error without filename")
    monkeypatch.setattr(Path, "read_text", unreadable)
    monkeypatch.setattr(Path, "cwd", classmethod(lambda cls: root))
    assert check_specs.main([]) == 2
    captured = capsys.readouterr()
    assert (captured.out, captured.err) == ("", "The specs could not be checked because a file could not be read.\n")


def test_staged_read_error_is_not_export_error_and_cleans_temp(tmp_path, monkeypatch, capsys):
    root = build_repo(tmp_path / "repo")
    subprocess.run(["git", "init", "-q"], cwd=root, check=True, timeout=20)
    subprocess.run(["git", "add", "."], cwd=root, check=True, timeout=20)
    temporary = tmp_path / "exports"
    temporary.mkdir()
    original_mkdtemp = check_specs.tempfile.mkdtemp
    monkeypatch.setattr(check_specs.tempfile, "mkdtemp", lambda **keywords: original_mkdtemp(dir=temporary, **keywords))
    original_read = Path.read_text
    def unreadable(path, *arguments, **keywords):
        if path.is_relative_to(temporary) and path.name == "demo.md":
            raise PermissionError(13, "private OS error", str(path))
        return original_read(path, *arguments, **keywords)
    monkeypatch.setattr(Path, "read_text", unreadable)
    monkeypatch.setattr(Path, "cwd", classmethod(lambda cls: root))
    assert check_specs.main(["--staged"]) == 2
    captured = capsys.readouterr()
    assert captured.out == ""
    assert captured.err == "The specs could not be checked because a file could not be read: docs/specs/demo.md.\n"
    assert list(temporary.iterdir()) == []


def test_staged_temp_creation_failure_is_export_error(tmp_path, monkeypatch, capsys):
    def cannot_create(**keywords):
        raise PermissionError("private temporary folder")
    monkeypatch.setattr(check_specs.tempfile, "mkdtemp", cannot_create)
    monkeypatch.setattr(Path, "cwd", classmethod(lambda cls: tmp_path))
    assert check_specs.main(["--staged"]) == 2
    captured = capsys.readouterr()
    assert (captured.out, captured.err) == ("", "The git index could not be read.\n")


CONTROL_PAYLOADS = ["\x1b[31m", "\x1b]0;title\x07", "\x1b[2J", "\x07", "\x00", "\r", "\n", "\t", "\x7f", "\x9b", "\x85"]


def assert_only_line_endings_are_controls(output):
    assert output.endswith("\n")
    for character in output[:-1]:
        assert not (ord(character) < 32 or 127 <= ord(character) <= 159), repr(output)


@pytest.mark.parametrize("payload", CONTROL_PAYLOADS)
@pytest.mark.parametrize("location", ["spec-name", "cited-path", "read-error-path"])
def test_control_payloads_are_escaped_in_every_output_path(tmp_path, monkeypatch, capsys, payload, location):
    root = build_repo(tmp_path / "repo")
    parent = root / ("docs/specs" if location == "spec-name" else "app")
    suffix = ".md" if location == "spec-name" else ".py"
    candidate = parent / ("payload" + payload + suffix)
    content = spec(rows=["| DEMO-1 | `app/missing.py` | manual: checked |"] ) if location == "spec-name" else CORE_PY
    try:
        candidate.write_bytes(content.encode())
        on_disk = True
    except (OSError, ValueError):
        # Windows forbids C0 filename characters; all platforms forbid NUL.
        on_disk = False
    if location in ("spec-name", "cited-path"):
        source = candidate if location == "spec-name" and on_disk else root / "docs/specs/demo.md"
        checker = check_specs.SpecFile(root, source, {})
        if location == "spec-name":
            checker.name = candidate.name
            if not on_disk:
                checker.report(0, "DEMO-1", "fixture problem")
        else:
            # Keep embedded LF/NEL in one ref, independent of Markdown line splitting.
            reference = candidate.relative_to(root).as_posix() + ":missing_symbol"
            for problem in checker.code_cell_problems(f"`{reference}`"):
                checker.report(0, "DEMO-1", problem)
        problems = checker.check()
        monkeypatch.setattr(check_specs, "check", lambda project_root: problems)
        expected_code = 1
    else:
        original_read = Path.read_text
        def unreadable(path, *arguments, **keywords):
            if path.name == "demo.md":
                raise PermissionError(13, "fixture read error", str(candidate))
            return original_read(path, *arguments, **keywords)
        monkeypatch.setattr(Path, "read_text", unreadable)
        if not on_disk:
            original_resolve = Path.resolve
            def resolve_synthetic(path, *arguments, **keywords):
                return path if path == candidate else original_resolve(path, *arguments, **keywords)
            monkeypatch.setattr(Path, "resolve", resolve_synthetic)
        expected_code = 2
    monkeypatch.setattr(Path, "cwd", classmethod(lambda cls: root))
    assert check_specs.main([]) == expected_code
    captured = capsys.readouterr()
    output = captured.err if location == "read-error-path" else captured.out
    assert (captured.out if location == "read-error-path" else captured.err) == ""
    assert_only_line_endings_are_controls(output)
    escaped = "".join({"\r": "\\r", "\n": "\\n", "\t": "\\t"}.get(character, f"\\x{ord(character):02x}")
                      if ord(character) < 32 or 127 <= ord(character) <= 159 else character for character in payload)
    assert "payload" + escaped + suffix in output


@pytest.mark.parametrize("name", ["with spaces.py", "café.py"])
@pytest.mark.parametrize("read_error", [False, True])
def test_output_preserves_spaces_and_non_ascii_letters(tmp_path, monkeypatch, capsys, name, read_error):
    root = build_repo(tmp_path / "repo", {"demo.md": spec(rows=[f"| DEMO-1 | `app/{name}:missing` | manual: checked |"] )})
    target = root / "app" / name
    target.write_bytes(CORE_PY.encode())
    if read_error:
        original_read = Path.read_text
        def unreadable(path, *arguments, **keywords):
            if path == target:
                raise PermissionError(13, "fixture", str(path))
            return original_read(path, *arguments, **keywords)
        monkeypatch.setattr(Path, "read_text", unreadable)
    monkeypatch.setattr(Path, "cwd", classmethod(lambda cls: root))
    assert check_specs.main([]) == (2 if read_error else 1)
    captured = capsys.readouterr()
    assert name in (captured.err if read_error else captured.out)


def test_output_escapes_all_c0_del_and_c1_characters(capsys):
    text = "".join(chr(value) for value in [*range(32), *range(127, 160)])
    check_specs.print_output_line(text)
    output = capsys.readouterr().out
    assert_only_line_endings_are_controls(output)
    assert len(output.split("\\")) == 66


def make_test_junction(link, target, working_directory):
    environment = {**os.environ, "SPEC_TEST_LINK": str(link), "SPEC_TEST_TARGET": str(target)}
    result = subprocess.run(["powershell", "-NoProfile", "-Command",
        "New-Item -ItemType Junction -Path $env:SPEC_TEST_LINK -Target $env:SPEC_TEST_TARGET -ErrorAction Stop | Out-Null"],
        cwd=working_directory, env=environment, capture_output=True, text=True, timeout=20)
    assert result.returncode == 0, result.stderr


@pytest.mark.skipif(os.name != "nt", reason="Windows directory junctions")
@pytest.mark.parametrize("junction_location", ["specs", "docs", "root"])
def test_spec_discovery_junction_containment(tmp_path, monkeypatch, capsys, junction_location):
    root = tmp_path / "repo"
    root.mkdir()
    marker = "PRIVATE_OUTSIDE_SPEC_CONTENT"
    outside = tmp_path / "outside"
    outside.mkdir()
    if junction_location == "specs":
        (root / "docs").mkdir()
        make_test_junction(root / "docs/specs", outside, root)
        (outside / "x.md").write_bytes(("- **" + marker).encode())
    elif junction_location == "docs":
        (outside / "specs").mkdir()
        (outside / "specs/x.md").write_bytes(("- **" + marker).encode())
        make_test_junction(root / "docs", outside, root)
    else:
        build_repo(root)
        make_test_junction(tmp_path / "root-link", root, root)
    original_read = Path.read_text
    def guarded_read(path, *arguments, **keywords):
        assert path.resolve().is_relative_to(root.resolve()), "outside spec was read"
        return original_read(path, *arguments, **keywords)
    monkeypatch.setattr(Path, "read_text", guarded_read)
    checked_root = tmp_path / "root-link" if junction_location == "root" else root
    monkeypatch.setattr(Path, "cwd", classmethod(lambda cls: checked_root))
    assert check_specs.main([]) == (0 if junction_location == "root" else 1)
    captured = capsys.readouterr()
    assert captured.err == "" and marker not in captured.out
    if junction_location != "root":
        assert captured.out == "x.md: -: spec file resolves outside the project root\n"
    else:
        assert captured.out == ""


@pytest.mark.parametrize("kind", ["absolute", "relative", "directory", "internal"])
def test_spec_discovery_symbolic_link_containment(tmp_path, monkeypatch, capsys, kind):
    root = tmp_path / "repo"
    root.mkdir()
    (root / "docs").mkdir()
    marker = "PRIVATE_OUTSIDE_SPEC_CONTENT"
    outside = tmp_path / "outside.md"
    outside.write_bytes(("- **" + marker).encode())
    if kind == "directory":
        external_folder = tmp_path / "external-specs"
        external_folder.mkdir()
        (external_folder / "x.md").write_bytes(outside.read_bytes())
        make_link_or_skip(root / "docs/specs", external_folder, directory=True)
    else:
        (root / "docs/specs").mkdir()
        if kind == "internal":
            (root / "inside.md").write_bytes(spec(rows=["| DEMO-1 | `inside.md` | manual: checked |"] ).encode())
            make_link_or_skip(root / "docs/specs/in.md", "../../inside.md")
        else:
            make_link_or_skip(root / "docs/specs/out.md", outside if kind == "absolute" else "../../../outside.md")
    original_read = Path.read_text
    def guarded_read(path, *arguments, **keywords):
        assert path.resolve().is_relative_to(root.resolve()), "outside spec was read"
        return original_read(path, *arguments, **keywords)
    monkeypatch.setattr(Path, "read_text", guarded_read)
    monkeypatch.setattr(Path, "cwd", classmethod(lambda cls: root))
    assert check_specs.main([]) == (0 if kind == "internal" else 1)
    captured = capsys.readouterr()
    assert captured.err == "" and marker not in captured.out
    if kind != "internal":
        assert len(captured.out.splitlines()) == 1
        assert "spec file resolves outside the project root" in captured.out

