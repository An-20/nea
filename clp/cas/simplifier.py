from __future__ import annotations

import math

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


class Simplifier(VisitorABC):
    """
    Stateless visitor that simplifies mathematical expressions.
    A complete set of mathematical manipulations this visitor performs is described in
    the 'Design' section of the write-up.
    """

    @classmethod
    def simplify(cls, expr: ExprABC) -> ExprABC:
        instance = cls()
        return instance.visit(expr)

    def __try_distribute_const_coeff(self, expr: ExprABC) -> AddExpr | None:
        """
        Try and distribute a constant coefficient over a bracket.
        e.g. 5(x + 2) = 5x + 10
        expr can be any expression, but this function only returns a non-None value
        if expr is a MulExpr with factors [AddExpr, ConstExpr].
        """
        if not expr.is_mul() or len(expr.factors) != 2:
            return None
        if not expr.factors[-1].is_const():
            return None
        if not expr.factors[0].is_add():
            return None
        add, const = expr.factors
        terms = [MulExpr(const, t) for t in add.terms]
        return AddExpr(*[self.visit(t) for t in terms])

    def __try_distribute_const_idx(self, expr: ExprABC) -> MulExpr | None:
        """
        Try and distribute a constant index over a bracket.
        e.g. (ab)^3 = a^3 b^3
        expr can be any expression, but this function only returns a non-None value
        if expr is a PowExpr with factors [MulExpr, ConstExpr].
        """
        if not expr.is_pow():
            return None
        if not expr.base.is_mul() or not expr.power.is_const():
            return None
        factors = [PowExpr(f, expr.power) for f in expr.base.factors]
        return MulExpr(*[self.visit(f) for f in factors])

    def visit_const(self, expr: ConstExpr):
        return expr

    def visit_symbol(self, expr: SymbolExpr):
        return expr

    def visit_add(self, expr: AddExpr):
        terms: list[ExprABC] = []
        const_sum = Fraction(0)

        for term in expr.terms:
            term_simplified = self.visit(term)
            if term_simplified.is_add():
                terms.extend(term_simplified.terms)
            elif isinstance(term_simplified, ConstExpr):
                const_sum += term_simplified.const
            else:
                terms.append(term_simplified)

        # create a count of each term
        term_counts: dict[tuple, tuple[ExprABC, Fraction]] = {}

        for term in terms:
            coeff = 1
            if term.is_mul() and term.factors[-1].is_const():
                coeff = term.factors[-1].const
                term = self.visit(MulExpr(*term.factors[:-1]))

            kt = term.as_key_tuple()
            if kt in term_counts:
                like_term, current_coeff = term_counts[kt]
                term_counts[kt] = (like_term, current_coeff + coeff)
            else:
                term_counts[kt] = (term, coeff)

        combined_terms = []
        for term, coeff in term_counts.values():
            if coeff == 0:
                continue
            elif coeff == 1:
                combined_terms.append(term)
            else:
                combined_terms.append(MulExpr(ConstExpr(coeff), term))

        if const_sum:
            combined_terms.append(ConstExpr(const_sum))

        if not combined_terms:
            return ConstExpr.zero()
        if len(combined_terms) == 1:
            return combined_terms[0]

        return AddExpr(*combined_terms)

    def visit_mul(self, expr: MulExpr):
        if out := self.__try_distribute_const_coeff(expr):
            return self.visit(out)

        factors: list[ExprABC] = []
        const_product = Fraction(1)

        for factor in expr.factors:
            factor_simplified = self.visit(factor)
            if factor_simplified.is_mul():
                factors.extend(factor_simplified.factors)
            elif isinstance(factor_simplified, ConstExpr):
                const_product *= factor_simplified.const
            else:
                factors.append(factor_simplified)

        if const_product == 0:
            return ConstExpr(0)

        # apply index laws; combine powers on like factors
        factor_powers: dict[tuple, tuple[ExprABC, Fraction]] = {}

        for factor in factors:
            power = 1
            if factor.is_pow() and factor.power.is_const():
                power = factor.power.const
                factor = self.visit(factor.base)

            kt = factor.as_key_tuple()
            if kt in factor_powers:
                like_factor, current_power = factor_powers[kt]
                factor_powers[kt] = (like_factor, current_power + power)
            else:
                factor_powers[kt] = (factor, power)

        combined_factors = []
        for factor, power in factor_powers.values():
            if power == 0:
                continue
            if power == 1:
                combined_factors.append(factor)
            else:
                combined_factors.append(PowExpr(factor, ConstExpr(power)))

        if const_product != 1:
            combined_factors.append(ConstExpr(const_product))

        if not combined_factors:
            return ConstExpr.one()
        if len(combined_factors) == 1:
            return combined_factors[0]

        return MulExpr(*combined_factors)

    def visit_pow(self, expr: PowExpr):
        if out := self.__try_distribute_const_idx(expr):
            return self.visit(out)

        base = self.visit(expr.base)
        power = self.visit(expr.power)

        if isinstance(power, ConstExpr):
            if power.const == 0:
                return ConstExpr.one()
            if power.const == 1:
                return base

        if isinstance(base, ConstExpr) and isinstance(
            power, (ConstExpr, SymbolConstExpr)
        ):
            b = base.const
            e = power.const
            if e.denominator == 1:
                return ConstExpr(b**e.numerator)

            evaluated = b**e
            if isinstance(evaluated, float) and evaluated.is_integer():
                return ConstExpr(int(evaluated))
            elif isinstance(evaluated, Fraction) and evaluated.denominator == 1:
                return ConstExpr(evaluated)

        if base.is_pow() and base.power.is_const():
            return self.visit(PowExpr(base.base, MulExpr(base.power, power)))

        return PowExpr(base, power)

    def visit_log(self, expr: LogExpr):
        base = self.visit(expr.base)
        arg = self.visit(expr.argument)

        if isinstance(base, (ConstExpr, SymbolConstExpr)) and isinstance(
            arg, (ConstExpr, SymbolConstExpr)
        ):
            if arg == base:
                return ConstExpr.one()
            logged = math.log(arg.const, base.const)
            if logged.is_integer():
                return ConstExpr(logged)
        if arg.is_pow() and arg.base == base:
            return arg.power

        return LogExpr(base, arg, expr.mod_arg)

    def visit_trig(self, expr: TrigExpr):
        arg = self.visit(expr.argument)
        return TrigExpr(expr.fn_name, arg)
