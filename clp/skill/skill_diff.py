import typing
import random


from clp.cas import (
    ExprABC,
    ConstExpr,
    SymbolConstExpr,
    MulExpr,
    PowExpr,
    LogExpr,
    TrigExpr,
)
from clp.skill.skill_classes import SkillLevel, SkillABC, DiffSkillABC


class DiffPolynomialSkill(DiffSkillABC):

    @staticmethod
    def get_ancestors() -> list[typing.Type["SkillABC"]]:
        return []

    @classmethod
    def generate_to_diff(cls, level: SkillLevel) -> tuple[ExprABC, str]:
        if level == 1:
            expr = cls._gen_monomial()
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
        hint = """
        Use the power rule $\\frac{\\mathrm{d}}{\\mathrm{d}x}(x^n) = n x^{n-1}$
        """
        return expr, hint


class DiffExponentialSkill(DiffSkillABC):

    @staticmethod
    def get_ancestors() -> list[typing.Type["SkillABC"]]:
        return [DiffPolynomialSkill]

    @classmethod
    def generate_to_diff(cls, level: SkillLevel) -> tuple[ExprABC, str]:
        if level == 1:
            inner = cls._gen_monomial(integer_coefficient=True, max_power=1)
        elif level == 2:
            inner = cls._gen_monomial(integer_coefficient=False, max_power=1)
        elif level == 3:
            inner = cls._gen_monomial()
        else:
            inner = cls._gen_polynomial(n_terms=2)
        expr = PowExpr(SymbolConstExpr.e(), inner)

        if level == 1 or level == 2:
            hint = """
            Use the rule $\\frac{\\mathrm{d}}{\\mathrm{d}x}(e^{kx}) = ke^{kx}$
            """
        else:
            hint = """
            Use the chain rule $\\frac{\\mathrm{d}}{\\mathrm{d}x}(e^{f(x)}) = 
            f'(x)\,e^{f(x)}$
            """

        return expr, hint


class DiffLogarithmSkill(DiffSkillABC):

    @staticmethod
    def get_ancestors() -> list[typing.Type["SkillABC"]]:
        return [DiffPolynomialSkill]

    @classmethod
    def generate_to_diff(cls, level: SkillLevel) -> tuple[ExprABC, str]:
        if level == 1:
            inner = cls._gen_monomial(max_power=1)
        elif level == 2:
            inner = cls._gen_monomial()
        elif level == 3:
            inner = cls._gen_polynomial(n_terms=2)
        else:
            inner = cls._gen_polynomial(n_terms=1, integer_coefficients=False)
            trig_fn_name = random.choice(["sin", "cos", "tan"])
            inner = TrigExpr(trig_fn_name, inner)
        expr = LogExpr(SymbolConstExpr.e(), inner)

        if level == 1:
            hint = """
            Use the rule $\\frac{\\mathrm{d}}{\\mathrm{d}x}(\ln(kx)) = 
            \\frac{1}{x}$
            """
        elif level == 2:
            hint = """
            Use the rule $\\frac{\\mathrm{d}}{\\mathrm{d}x}(\ln(x^n)) = 
            \\frac{\\mathrm{d}}{\\mathrm{d}x}(n\ln(x)) = \\frac{n}{x}$
            """
        else:
            hint = """
            Use the chain rule $\\frac{\\mathrm{d}}{\\mathrm{d}x}(\ln(f(x))) = 
            \\frac{f'(x)}{f(x)}$
            """

        return expr, hint


class DiffTrigSkill(DiffSkillABC):

    @staticmethod
    def get_ancestors() -> list[typing.Type["SkillABC"]]:
        return [DiffPolynomialSkill]

    @classmethod
    def generate_to_diff(cls, level: SkillLevel) -> tuple[ExprABC, str]:
        if level == 1:
            outer_factor = cls._gen_rational(integer=True)
        else:
            outer_factor = cls._gen_rational(
                integer=True, allow_negative=True, max_denominator=6
            )

        if level in [1, 2]:
            trig_fn_name = random.choice(["sin", "cos", "tan"])
        else:
            trig_fn_name = random.choice(["sin", "cos", "tan", "sec", "csc", "cot"])

        if level in [1, 2, 3]:
            inner = cls._symbol()
        else:
            inner = cls._gen_monomial(max_power=1)

        expr = MulExpr(outer_factor, TrigExpr(trig_fn_name, inner))

        hint_derivative = {
            "sin": "\\cos x",
            "cos": "-\\sin x",
            "tan": "(\\sec x)^2",
            "sec": "\\sec x \\, \\tan x",
            "csc": "-\\csc x \\, \\cot x",
            "cot": "-(\\csc x)^2",
        }[trig_fn_name]
        hint = f"""
        Use the result $\\frac{{\\mathrm{{d}}}}{{\\mathrm{{d}}x}}
        (\\{trig_fn_name} x) = {hint_derivative}$
        """

        return expr, hint


class DiffCompositeSkill(DiffSkillABC):

    @staticmethod
    def get_ancestors() -> list[typing.Type["SkillABC"]]:
        return [DiffPolynomialSkill, DiffExponentialSkill, DiffTrigSkill]

    @classmethod
    def generate_to_diff(cls, level: SkillLevel) -> tuple[ExprABC, str]:
        if level == 1:
            inner = cls._gen_monomial(max_power=1)
        elif level == 2:
            inner = cls._gen_monomial()
        elif level == 3:
            inner = cls._gen_polynomial(n_terms=2)
        else:
            inner = cls._gen_polynomial(n_terms=2, integer_coefficients=False)

        if level in [1, 2]:
            trig_fn_name = random.choice(["sin", "cos", "tan"])
        else:
            trig_fn_name = random.choice(["sin", "cos", "tan", "sec", "csc", "cot"])
        expr = TrigExpr(trig_fn_name, inner)
        hint = """
        Use the chain rule $\\frac{\\mathrm{d}}{\\mathrm{d}x}(f(g(x))) = 
        f'(x)\\,g'(f(x))$
        """
        return expr, hint


class DiffProductSkill(DiffSkillABC):

    @staticmethod
    def get_ancestors() -> list[typing.Type["SkillABC"]]:
        return [
            DiffPolynomialSkill,
            DiffTrigSkill,
            DiffExponentialSkill,
            DiffCompositeSkill,
        ]

    @classmethod
    def generate_to_diff(cls, level: SkillLevel) -> tuple[ExprABC, str]:
        if level == 1:
            left = cls._gen_monomial()
            right_inner = cls._symbol()
        elif level == 2:
            left = cls._gen_monomial()
            right_inner = cls._gen_monomial(max_power=1, integer_coefficient=True)
        elif level == 3:
            left = cls._gen_monomial(integer_coefficient=False)
            right_inner = cls._gen_monomial(max_power=1)
        else:
            left = cls._gen_polynomial(n_terms=2, integer_coefficients=True)
            right_inner = cls._gen_monomial(max_power=1)

        # 'wraps' a function to make a right, e.g. e^x, sin(), or cos()
        if random.randint(1, 2) == 1:
            right = PowExpr(SymbolConstExpr.e(), right_inner)
        else:
            right = TrigExpr(random.choice(["sin", "cos", "tan"]), right_inner)

        expr = MulExpr(left, right)
        hint = """
        Use the product rule $\\frac{\\mathrm{d}}{\\mathrm{d}x}(uv) = 
        u\\,\\frac{\\mathrm{d}v}{\\mathrm{d}x} + 
        v\\,\\frac{\\mathrm{d}u}{\\mathrm{d}x}$
        """
        return expr, hint


class DiffQuotientSkill(DiffSkillABC):

    @staticmethod
    def get_ancestors() -> list[typing.Type["SkillABC"]]:
        return [
            DiffPolynomialSkill,
            DiffTrigSkill,
            DiffExponentialSkill,
            DiffCompositeSkill,
        ]

    @classmethod
    def generate_to_diff(cls, level: SkillLevel) -> tuple[ExprABC, str]:
        if level in [1, 2]:
            numerator_inner = cls._symbol()
        else:
            numerator_inner = cls._gen_monomial(integer_coefficient=True, max_power=1)

        if level == 1:
            numerator = TrigExpr(random.choice(["sin", "cos", "tan"]), numerator_inner)
        else:
            if random.randint(1, 2) == 1:
                numerator = PowExpr(SymbolConstExpr.e(), numerator_inner)
            else:
                numerator = TrigExpr(
                    random.choice(["sin", "cos", "tan"]), numerator_inner
                )

        if level in [1, 2]:
            denominator = cls._gen_monomial(integer_coefficient=True, max_power=2)
        else:
            denominator = cls._gen_monomial(max_power=2)

        expr = MulExpr(numerator, PowExpr(denominator, ConstExpr(-1)))
        hint = """
        Use the quotient rule: $\\frac{\\mathrm{d}}{\\mathrm{d}x}(\\frac{u}{v}) = 
        \\frac{1}{v^2}\\left(v\\,\\frac{\\mathrm{d}u}{\\mathrm{d}x} 
        - u\\,\\frac{\\mathrm{d}v}{\\mathrm{d}x}\\right)$
        """
        return expr, hint
