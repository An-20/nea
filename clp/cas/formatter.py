from __future__ import annotations

from fractions import Fraction
from clp.cas.expr import (
    ExprABC,
    ConstExpr,
    SymbolExpr,
    SymbolConstExpr,
    AddExpr,
    MulExpr,
    PowExpr,
    LogExpr,
    TrigExpr,
)
from clp.cas.visitor import VisitorABC
from clp.cas.simplifier import Simplifier


class LatexFormatter(VisitorABC):
    """
    Stateless visitor that turns an Expr into a str to render with LaTeX.
    """

    def __init__(self, reorder: bool = True):
        self.reorder: bool = reorder

    @classmethod
    def format(cls, expr: ExprABC, reorder: bool = True) -> str:
        instance = cls(reorder=reorder)
        return instance.visit(expr)

    @staticmethod
    def pad(x: str, pad_len: int = 1) -> str:
        """Left-pads a string with pad_len LaTeX space characters."""
        pads = "\\," * pad_len
        return pads + x + pads

    @staticmethod
    def to_add_key(expr: ExprABC) -> tuple:
        """
        Returns a modified key to use when sorting factors in a sum (AddExpr). Exprs are
        given a key to sort according to the following priority (highest first):
        - Polynomial terms, e.g. x^5, 3x^2, x in decreasing order of powers.
        - All other terms, in standard lexicographic key-tuple sorting.
        """
        if expr.is_symbol() and not isinstance(expr, SymbolConstExpr):
            # handle case for bare symbol x
            return 0, (expr.symbol, -1)
        elif expr.is_pow() and expr.base.is_symbol() and expr.power.is_const():
            # handle case for x^n for constant n
            return 0, (expr.base.symbol, -expr.power.const)
        elif (
            expr.is_mul()
            and len(expr.factors) == 2
            and expr.factors[0].is_pow()
            and expr.factors[0].base.is_symbol()
            and expr.factors[0].power.is_const()
        ):
            # handle case for f(x) x^n for constant n
            return 0, (expr.factors[0].base.symbol, -expr.factors[0].power.const)

        return 1, expr.as_key_tuple()

    @staticmethod
    def to_mul_key(expr: ExprABC) -> tuple:
        """
        Returns a modified key to use when sorting factors in a product (MulExpr). Exprs
        are given a key to sort according to the following priority (highest first):
        - Constant or symbolic constant terms e.g. 2, pi, 3/5
        - Symbols and symbol powers, e.g. x, y, x^5, y^3
        - All other terms, in standard lexicographic key-tuple sorting.
        """
        key_tuple = expr.as_key_tuple()
        if expr.is_const() or isinstance(expr, SymbolConstExpr):
            return 0, key_tuple
        elif expr.is_symbol():
            return 1, expr.symbol, key_tuple
        elif expr.is_pow() and expr.base.is_symbol():
            return 1, expr.base.symbol, key_tuple

        return 2, key_tuple

    def __format_factor(self, factor: ExprABC) -> str:
        """Formats a single factor, adding parenthesis as necessary."""
        factor_visited = self.visit(factor)
        if factor.is_add():
            return f"({factor_visited})"
        else:
            return factor_visited

    def __format_factors(self, const_factor: int, factors: list[ExprABC]) -> str:
        """
        Formats a constant factor and list of factors, adding parenthesis and padding as
        necessary.
        """
        if not factors:
            return f"{const_factor}"
        if const_factor == 1:
            num_factors = len(factors)
            out = ""
        else:
            num_factors = len(factors) + 1
            out = f"{const_factor}"

        for factor in factors:
            if num_factors > 1:
                out += "\\," + self.__format_factor(factor)
            else:
                out += "\\," + self.visit(factor)

        return out

    def visit_const(self, expr: ConstExpr) -> str:
        if expr.const.denominator == 1:
            return str(expr.const.numerator)
        return f"\\frac{{{expr.const.numerator}}}{{{expr.const.denominator}}}"

    def visit_symbol(self, expr: SymbolExpr) -> str:
        greek_symbols = ["alpha", "beta", "gamma", "delta", "pi"]
        if isinstance(expr, SymbolExpr) and expr.symbol in greek_symbols:
            return f"\\{expr.symbol} "
        return str(expr.symbol)

    def visit_add(self, expr: AddExpr) -> str:
        out = ""
        end_out = ""

        if self.reorder:
            terms = list(sorted(expr.terms, key=self.to_add_key))
        else:
            terms = expr.terms
        for term in terms:
            if term.is_symbol() and term.symbol.upper() == "C":
                # always put constant of integration at end
                end_out = " + C"
                continue

            # pull out a negative factor from MulExpr terms if needed
            if (
                term.is_mul()
                and term.factors[-1].is_const()
                and term.factors[-1].const < 0
            ):
                # reform the MulExpr term with the constant made positive instead
                if len(term.factors) == 2 and term.factors[-1].const == -1:
                    term = term.factors[0]
                else:
                    term = MulExpr(
                        *term.factors[:-1], ConstExpr(-term.factors[-1].const)
                    )
                out += f" - {self.visit(term)}"

            elif term.is_const() and term.const < 0:
                out += f" - {self.visit(ConstExpr(-term.const))}"

            else:
                out += f" + {self.visit(term)}"

        out = out.lstrip(" +")
        out += end_out
        return out

    def visit_mul(self, expr: MulExpr):
        # apply one simplification: combining constant factor
        leading_constant = None
        factors = []
        for factor in expr.factors:
            if factor.is_const() and leading_constant is not None:
                leading_constant *= factor.const
            elif factor.is_const():
                leading_constant = factor.const
            else:
                factors.append(factor)

        if leading_constant == 0:
            return "0"
        if leading_constant is not None:
            leading_constant = ConstExpr(leading_constant)

        numerator_factors = []
        denominator_factors = []

        if self.reorder:
            factors = list(sorted(factors, key=self.to_mul_key))

        for factor in factors:
            # for factors with negative constant powers, simplify them and then put them
            # in the denominator.
            if factor.is_pow() and factor.power.is_const() and factor.power.const < 0:
                denominator_factor = PowExpr(
                    factor.base, ConstExpr(-factor.power.const)
                )
                denominator_factor = Simplifier.simplify(denominator_factor)
                denominator_factors.append(denominator_factor)

            # else, put the factor in the numerator.
            else:
                numerator_factors.append(factor)

        if leading_constant:
            out = self.visit(leading_constant)
        else:
            out = ""

        # two cases if there are no denominator factors
        if not numerator_factors and not denominator_factors:
            if out:
                return out
            return "1"

        elif numerator_factors and not denominator_factors:
            if out == "-1":  # if there are numerator factors, a 1 is not needed
                out = "-"
            for factor in numerator_factors:
                out += self.__format_factor(factor)
            return out

        # we definitely have denominator factors now
        if leading_constant is None:
            leading_constant = ConstExpr(1)

        denominator_out = self.__format_factors(
            leading_constant.const.denominator, denominator_factors
        )

        # two cases: denominator_factors and not numerator_factors
        # e.g. 1/(x+2) or 3/((x+2)(x+3))
        if denominator_factors and not numerator_factors:
            return f"\\frac{{{leading_constant.const.numerator}}}{{{denominator_out}}}"

        # or denominator_factors and numerator_factors
        else:
            numerator_out = self.__format_factors(
                leading_constant.const.numerator, numerator_factors
            )
            return f"\\frac{{{numerator_out}}}{{{denominator_out}}}"

    def visit_pow(self, expr: PowExpr):
        # handle x^(-n) by putting it in the denominator
        if expr.power.is_const() and expr.power.const < 0:
            return self.visit(MulExpr(expr))

        base = self.visit(expr.base)

        # special case for square roots of leaves e.g. sqrt(5) or sqrt(x)
        if (
            expr.power.is_const()
            and expr.power.const == Fraction(0.5)
            and expr.base.is_leaf()
        ):
            return f"\\sqrt{{{self.visit(expr.base)}}}"

        if not expr.base.is_leaf():
            base = f"({base})"
        return f"{{{base}}}^{{{self.visit(expr.power)}}}"

    def visit_log(self, expr: LogExpr):
        argument = self.visit(expr.argument)
        argument = f"|{argument}|" if expr.mod_arg else f"({argument})"

        # handle special cases: ln and log
        if expr.base == SymbolConstExpr.e():
            return self.pad(f"\\ln{argument}")
        elif expr.base == ConstExpr(10):
            return self.pad(f"\\log{argument}")

        return self.pad(f"\\log_{{{self.visit(expr.base)}}}{argument}")

    def visit_trig(self, expr: TrigExpr):
        argument = self.visit(expr.argument)

        # leaf arguments e.g. just 2 or x do not need parenthesis
        if not expr.argument.is_leaf():
            argument = f"({argument})"
        return self.pad(f"\\{expr.fn_name} {argument}")
