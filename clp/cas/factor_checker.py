from __future__ import annotations

import itertools
from fractions import Fraction

from clp.cas.expr import (
    ExprABC,
    ConstExpr,
    SymbolExpr,
    AddExpr,
    MulExpr,
    PowExpr,
    LogExpr,
    TrigExpr,
)
from clp.cas.simplifier import Simplifier


class FactorChecker:
    """
    Utility class for checking if one expression has a factor of another expression.
    This is done by recursively checking if expressions can 'match' each other to all
    have a common factor.
    """

    @classmethod
    def is_multiple(cls, a: ExprABC, b: ExprABC) -> Fraction | None:
        """
        Checks if one expression has a common factor of another. Returns either a
        Fraction representing the common factor, or None if there is no factor.
        """
        if not isinstance(a, type(b)):
            # try adding in a factor of 1 for MulExpr
            # e.g. in the case we have x and 3x, turn the x into 1 * x.
            if isinstance(a, MulExpr):
                return cls.is_multiple(a, MulExpr(ConstExpr.one(), b))
            if isinstance(b, MulExpr):
                return cls.is_multiple(MulExpr(ConstExpr.one(), a), b)
            return None

        if isinstance(a, (SymbolExpr, PowExpr, TrigExpr, LogExpr)):
            return cls.__check_eq(a, b)
        elif isinstance(a, ConstExpr):
            # noinspection PyTypeChecker
            return cls.__check_const(a, b)
        elif isinstance(a, AddExpr):
            # noinspection PyTypeChecker
            return cls.__check_add(a, b)
        elif isinstance(a, MulExpr):
            # noinspection PyTypeChecker
            return cls.__check_mul(a, b)
        else:
            raise ValueError(f"Unknown expr type '{type(a)}'")

    @staticmethod
    def __check_eq(x: ExprABC, y: ExprABC) -> Fraction | None:
        # check for direct equality of any expression
        if x == y:
            return Fraction(1)
        return None

    @classmethod
    def __check_const(cls, x: ConstExpr, y: ConstExpr) -> Fraction | None:
        # check for factors between two constants
        if x.const == 0 or y.const == 0:
            return None
        return x.const / y.const

    @classmethod
    def __check_add(cls, x: AddExpr, y: AddExpr) -> Fraction | None:
        x_terms = [Simplifier.simplify(t) for t in x.terms]
        y_terms = [Simplifier.simplify(t) for t in y.terms]

        # iterate through every possible combination of term pairing to see if it works
        for pairs in [
            list(zip(x_terms, perm)) for perm in itertools.permutations(y_terms)
        ]:
            factor = None
            # fun control flow: we break if the pairing doesn't work
            # if break is not executed during the loop, the else block is executed
            for left, right in pairs:
                pair_factor = cls.is_multiple(left, right)
                if not pair_factor:
                    break
                if factor and pair_factor != factor:
                    break
                factor = pair_factor
            else:
                return factor

        return None

    @classmethod
    def __check_mul(cls, x: MulExpr, y: MulExpr) -> Fraction | None:
        # helper function to filter out constant factors and variable factors
        def filter_const_and_variable(
            factors: list[ExprABC],
        ) -> tuple[ConstExpr, list[ExprABC]]:
            const_factor_ = ConstExpr.one()
            variable_factors = []
            for f in factors:
                if isinstance(f, ConstExpr):
                    const_factor_ = Simplifier.simplify(MulExpr(f, const_factor_))
                else:
                    variable_factors.append(f)
            return const_factor_, variable_factors

        x_factors = [Simplifier.simplify(f) for f in x.factors]
        x_const, x_variables = filter_const_and_variable(x_factors)
        y_factors = [Simplifier.simplify(f) for f in y.factors]
        y_const, y_variables = filter_const_and_variable(y_factors)
        if len(x_variables) != len(y_variables):
            return None
        const_factor = cls.is_multiple(x_const, y_const)

        # iterate through every combination of factor pairing to see if it works
        for pairs in [
            list(zip(x_variables, perm)) for perm in itertools.permutations(y_variables)
        ]:
            factor = const_factor
            for left, right in pairs:
                pair_factor = cls.is_multiple(left, right)
                if not pair_factor:
                    break
                factor = factor * pair_factor
            else:
                return factor

        return None
