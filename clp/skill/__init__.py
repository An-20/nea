import typing

from clp.skill.question_resolver import QuestionResolver
from clp.skill.skill_classes import (
    SkillABC,
    DiffSkillABC,
    DirectInteSkillABC,
    ReverseInteSkillABC,
)
from clp.skill.skill_diff import (
    DiffPolynomialSkill,
    DiffExponentialSkill,
    DiffLogarithmSkill,
    DiffTrigSkill,
    DiffCompositeSkill,
    DiffProductSkill,
    DiffQuotientSkill,
)
from clp.skill.skill_inte import (
    IntePolynomialSkill,
    InteExponentialSkill,
    InteLogarithmSkill,
    InteTrigSkill,
    InteCompositeSkill,
    InteByPartsSkill,
    InteByPartialFracSkill,
)

SKILLS: list[typing.Type[SkillABC]] = [
    DiffPolynomialSkill,
    DiffExponentialSkill,
    DiffLogarithmSkill,
    DiffTrigSkill,
    DiffCompositeSkill,
    DiffProductSkill,
    DiffQuotientSkill,
    IntePolynomialSkill,
    InteExponentialSkill,
    InteLogarithmSkill,
    InteTrigSkill,
    InteCompositeSkill,
    InteByPartsSkill,
    InteByPartialFracSkill,
]
