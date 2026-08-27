import typing
import random

from clp.cas import (
    ExprABC,
    ConstExpr,
    SymbolConstExpr,
    MulExpr,
    PowExpr,
    TrigExpr,
    LatexFormatter,
    Differentiator,
    Simplifier,
)
from clp.skill.skill_classes import (
    SkillLevel,
    SkillABC,
    DirectInteSkillABC,
    ReverseInteSkillABC,
)
from clp.skill.skill_diff import (
    DiffExponentialSkill,
    DiffLogarithmSkill,
    DiffTrigSkill,
    DiffCompositeSkill,
)


class IntePolynomialSkill(DirectInteSkillABC):

    @staticmethod
    def get_ancestors() -> list[typing.Type["SkillABC"]]:
        return []

    @classmethod
    def generate_to_inte(cls, level: SkillLevel) -> tuple[ExprABC, str]:
        hint = """
        Reverse power rule: $\\int\\,x^n\\,\\mathrm{{d}}x = 
        \\frac{1}{n+1}x^{n+1}$
        """
        if level == 1:
            # for level 1 only, we want results to be easily integrable
            expr = cls._gen_monomial(max_power=8)
            differentiated = Simplifier.simplify(
                Differentiator.diff(expr, cls._symbol())
            )
            return differentiated, hint

        elif level == 2:
            expr = cls._gen_polynomial(n_terms=random.randint(2, 3))
        elif level == 3:
            expr = cls._gen_polynomial(
                n_terms=random.randint(2, 3), integer_coefficients=False
            )
        else:
            expr = cls._gen_polynomial(
                n_terms=random.randint(2, 3),
                integer_coefficients=False,
                integer_powers=False,
            )
        return Simplifier.simplify(expr), hint


class InteExponentialSkill(ReverseInteSkillABC):

    @staticmethod
    def get_ancestors() -> list[typing.Type["SkillABC"]]:
        return []

    @classmethod
    def generate_to_diff(cls, level: SkillLevel) -> tuple[ExprABC, str]:
        to_diff, hint = DiffExponentialSkill().generate_to_diff(level)
        if level in [3, 4]:  # level 1 and 2 have a useful hint for e^(kx)
            hint = """
            Reverse chain rule: 
            $\\int\\,f'(x)\\,e^{f(x)}\\,\\mathrm{{d}}x = e^{f(x)}$
            """
        return to_diff, hint


class InteLogarithmSkill(ReverseInteSkillABC):

    @staticmethod
    def get_ancestors() -> list[typing.Type["SkillABC"]]:
        return []

    @classmethod
    def generate_to_diff(cls, level: SkillLevel) -> tuple[ExprABC, str]:
        to_diff, hint = DiffLogarithmSkill().generate_to_diff(level)
        if level in [3, 4]:  # level 1 and 2 have a useful hint for e^(kx)
            hint = """
            Reverse chain rule:
            $\\int\\,\\,\\frac{f'(x)}{f(x)}\\,\\mathrm{{d}}x = \\ln(f(x))$
            """
        return to_diff, hint


class InteTrigSkill(ReverseInteSkillABC):

    @staticmethod
    def get_ancestors() -> list[typing.Type["SkillABC"]]:
        return []

    @classmethod
    def generate_to_diff(cls, level: SkillLevel) -> tuple[ExprABC, str]:
        to_diff, hint = DiffTrigSkill().generate_to_diff(level)
        return to_diff, hint


class InteCompositeSkill(ReverseInteSkillABC):

    @staticmethod
    def get_ancestors() -> list[typing.Type["SkillABC"]]:
        return [IntePolynomialSkill, InteExponentialSkill]

    @classmethod
    def generate_to_diff(cls, level: SkillLevel) -> tuple[ExprABC, str]:
        hint = """
        Reverse chain rule: 
        $\\int\\,f'(x)\\,g'(f(x))\\,\\mathrm{{d}}x = g(f(x))$
        """
        to_diff, _ = DiffCompositeSkill().generate_to_diff(level)
        return to_diff, hint


class InteByPartsSkill(DirectInteSkillABC):

    @staticmethod
    def get_ancestors() -> list[typing.Type["SkillABC"]]:
        return [InteCompositeSkill]

    @classmethod
    def generate_to_inte(cls, level: SkillLevel) -> tuple[ExprABC, str]:
        if level == 1:
            left = cls._gen_monomial(
                integer_power=True, integer_coefficient=True, max_power=1
            )
        elif level == 2:
            left = cls._gen_monomial(integer_power=True, max_power=1)
        else:
            left = cls._gen_monomial(integer_power=True, max_power=2)

        # makes a 'right' by wrapping a simple 'inner' in e^x, sin(), or cos()
        if level == 3:
            right_inner = cls._gen_monomial(max_power=1, integer_coefficient=True)
        elif level == 4:
            right_inner = cls._gen_monomial(max_power=1)
        else:
            right_inner = cls._symbol()

        if random.randint(1, 3) == 1:
            right = PowExpr(SymbolConstExpr.e(), right_inner)
        else:
            right = TrigExpr(random.choice(["sin", "cos"]), right_inner)

        hint = """
        $\\int\\,u\\,\\frac{\\mathrm{d}v}{\\mathrm{d}x}\\mathrm{{d}}x = 
        uv - \\int\\,v\\,\\frac{\\mathrm{d}u}{\\mathrm{d}x}$
        """.strip()
        hint += f"""
        ,  $u = {LatexFormatter.format(left)}$, 
        $\\frac{{\\mathrm{{d}}v}}{{\\mathrm{{d}}x}} = 
        {LatexFormatter.format(right)}$"""
        # construct hint in parts because using f-strings on such LaTeX
        # brace-heavy strings is a nightmare

        expr = Simplifier.simplify(MulExpr(left, right))
        return expr, hint


class InteByPartialFracSkill(DirectInteSkillABC):

    @staticmethod
    def get_ancestors() -> list[typing.Type["SkillABC"]]:
        return [InteLogarithmSkill]

    @classmethod
    def generate_to_inte(cls, level: SkillLevel) -> tuple[ExprABC, str]:
        if level in [1, 2]:
            numerator = cls._gen_rational(integer=True)
        else:
            numerator = cls._gen_linear_factor()

        if level == 1:
            denominator_factors = [cls._gen_linear_factor() for _ in range(2)]
        else:
            if random.randint(1, 2) == 1:
                denominator_factors = [cls._gen_linear_factor() for _ in range(3)]
            else:
                denominator_factors = [
                    cls._gen_linear_factor(),
                    PowExpr(cls._gen_linear_factor(), ConstExpr(2)),
                ]

        return (
            MulExpr(
                numerator, *[PowExpr(x, ConstExpr(-1)) for x in denominator_factors]
            ),
            "Apply integration by partial fractions",
        )
