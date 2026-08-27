from __future__ import annotations

import json
import datetime
from textwrap import TextWrapper

from clp.api import AssignmentDict, AssignmentWithCompletionDict


def remove_indentation(input_str: str) -> str:
    """Removes indentation from multiline strings in source code."""
    lines = input_str.splitlines()
    return "\n".join([x.strip() for x in lines])


def pretty_print_datetime(dt: datetime.datetime, include_seconds: bool = False) -> str:
    """Pretty-prints a datetime object."""
    fmt = "%B %d %Y at %H:%M"
    if include_seconds:
        fmt = "%B %d %Y at %H:%M:%S"
    return dt.strftime(fmt)


def pretty_print_datetime_from_iso(iso: str, include_seconds: bool = False) -> str:
    """Pretty-prints a datetime, first parsing it from an ISO8601 string."""
    dt = datetime.datetime.fromisoformat(iso)
    return pretty_print_datetime(dt, include_seconds)


def pretty_print_assignment_skills(
    item: AssignmentDict, max_line_length: int | None = 40
) -> str:
    """Pretty-prints list of assignment skills from an AssignmentDict."""
    skills = json.loads(item["question_set"])["skills"]
    skill_names = map(pretty_print_skill_name, skills)
    skills_pretty = ", ".join(skill_names)
    wrapper = TextWrapper(width=max_line_length)
    return "\n".join(wrapper.wrap(skills_pretty))


SKILL_NAME_MAPPING: dict[str, str] = {
    "DiffPolynomialSkill": "Differentiation of Polynomials",
    "DiffExponentialSkill": "Differentiation of Exponentials",
    "DiffLogarithmSkill": "Differentiation of Logarithms",
    "DiffTrigSkill": "Differentiation of Trig Functions",
    "DiffCompositeSkill": "Differentiation by Chain Rule",
    "DiffProductSkill": "Differentiation of Products",
    "DiffQuotientSkill": "Differentiation of Quotients",
    "IntePolynomialSkill": "Integration of Polynomials",
    "InteExponentialSkill": "Integration of Exponentials",
    "InteLogarithmSkill": "Integration of Logarithms",
    "InteTrigSkill": "Integration of Trig Functions",
    "InteCompositeSkill": "Integration by Reverse Chain",
    "InteByPartsSkill": "Integration by Parts",
    "InteByPartialFracSkill": "Integration by Partial Fractions",
}
SKILL_NAMES_PRETTY: list[str] = list(SKILL_NAME_MAPPING.values())


def pretty_print_skill_name(skill_name: str) -> str:
    """Pretty-prints a skill name."""
    if skill_name in SKILL_NAME_MAPPING:
        return SKILL_NAME_MAPPING[skill_name]
    return "Unknown skill"


def skill_pretty_name_to_skill(skill_pretty_name: str) -> str:
    for skill_name, pretty_name in SKILL_NAME_MAPPING.items():
        if pretty_name == skill_pretty_name:
            return skill_name
    raise ValueError(f"Unknown pretty skill name '{skill_pretty_name}'")


def assignment_is_complete(item: AssignmentWithCompletionDict) -> bool:
    return item["completion"]["is_complete"]


def assignment_is_upcoming(item: AssignmentWithCompletionDict) -> bool:
    now_dt = datetime.datetime.now()
    due_dt = datetime.datetime.fromisoformat(item["assignment"]["due_datetime_iso"])
    return not assignment_is_complete(item) and now_dt <= due_dt


def assignment_is_overdue(item: AssignmentWithCompletionDict) -> bool:
    return not assignment_is_complete(item) and not assignment_is_upcoming(item)
