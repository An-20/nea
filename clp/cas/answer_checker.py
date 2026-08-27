from __future__ import annotations

import random

from clp.cas.expr import (
    ExprABC,
    ConstExpr,
    SymbolExpr,
    SymbolConstExpr,
    AddExpr,
)
from clp.cas.visitor import Substitutor, NumericalEvaluator, VariableChecker
from clp.cas.simplifier import Simplifier


class AnswerChecker:
    """
    AnswerChecker tests whether a user answer (a test_expr) is correct for a
    given known correct answer (a target_expr). AnswerChecker only checks
    answers in a single variable (wrt, a SymbolExpr passed in the constructor).
    """

    def __init__(self, wrt: SymbolExpr):
        self.wrt: SymbolExpr = wrt

    @staticmethod
    def __check_const_of_inte(test_expr: ExprABC) -> tuple[bool, ExprABC]:
        """
        Checks whether an answer contains a constant of integration.
        Returns a tuple of:
        - A bool indicating if a constant of integration, 'c' or 'C', is present.
        - A ExprABC with any constants of integration removed.
        """
        if test_expr.is_symbol() and test_expr.symbol in ["c", "C"]:
            return True, ConstExpr.zero()

        elif test_expr.is_add():
            filtered_terms = []
            has_const = False
            for term in test_expr.terms:
                if term.is_symbol() and term.symbol in ["c", "C"]:
                    has_const = True
                    continue

                # in integration answers, we don't consider any
                # additional constants, e.g. a +2 or -pi.
                elif isinstance(term, (ConstExpr, SymbolConstExpr)):
                    continue
                filtered_terms.append(term)
            return has_const, AddExpr(*filtered_terms)

        else:
            return False, test_expr

    def __check_undefined_symbols(
        self, test_expr: ExprABC, is_inte_answer: bool
    ) -> tuple[bool, str] | None:
        """
        Checks if an expression contains undefined symbols.
        Returns a tuple of (is_incorrect?, message) if the expression
        contains undefined symbols, else returns None.
        """
        permitted_symbols = [self.wrt.symbol, "e", "pi"]
        if is_inte_answer:
            permitted_symbols += ["c", "C"]

        variables = VariableChecker.check_variables(test_expr)
        for variable in variables:
            if variable.symbol not in permitted_symbols:
                return False, f"Undefined symbol '{variable.symbol}'"
        return None

    def __evaluate_expr(self, test_expr: ExprABC, wrt_value: float) -> float | None:
        """
        Evaluates an expression on a given value for the wrt.
        Returns a float, or possibly None if an error occurs e.g.
        due to math domain errors.
        """
        try:
            substituted = Substitutor.substitute(
                test_expr, {self.wrt: ConstExpr(wrt_value)}
            )
            value = NumericalEvaluator.evaluate(substituted)
            if isinstance(value, complex):
                # for the purposes of this system, all expressions will
                # only ever be evaluated on values that give real values
                return None
            return float(value)

        except (ZeroDivisionError, OverflowError, ValueError) as _e:
            # possible for exceptions to be raised because of math
            # domain errors e.g. dividing by zero, or taking logarithm
            # or square root of negative numbers
            return None

    def __evaluate_expr_on_domain(
        self,
        target_expr: ExprABC,
        test_expr: ExprABC,
        allow_const_diff: bool,
        domain: tuple[float, float],
    ) -> tuple[bool, str] | None:
        """
        Checks if two expressions are numerically equivalent on a given domain.
        A number of samples over the domain are performed, and the two expressions
        must differ by a relative (proportional) error of less than epsilon (1e-8).
        If any single sample differs by more than this, the expressions are
        considered to not be equivalent.

        Returns a tuple of (is_equivalent?, message). Possibly returns None if
        insufficient samples are performed on the domain due to domain issues,
        indicating the result for the domain was inconclusive.
        """

        num_samples: int = 20
        min_samples: int = 5
        epsilon: float = 0.000_000_01

        const_diff = None
        num_valid_samples = 0
        domain_min, domain_max = domain

        for sample_idx in range(num_samples):
            sample = random.uniform(domain_min, domain_max)
            target_val = self.__evaluate_expr(target_expr, sample)
            test_val = self.__evaluate_expr(test_expr, sample)

            # either values could be None if the expression is undefined
            if not target_val or not test_val:
                continue

            epsilon_abs = abs(epsilon * target_val)
            delta = target_val - test_val

            # if there is no constant difference, and this is the first sample,
            # we can set a constant difference.
            if (
                const_diff is None
                and num_valid_samples == 0
                and abs(delta) > epsilon_abs
            ):
                const_diff = delta
                num_valid_samples += 1
                continue

            # else if there is a constant difference, and delta is sufficiently
            # close to the constant difference, the sample passes.
            elif const_diff is not None and abs(const_diff - delta) < epsilon_abs:
                num_valid_samples += 1
                continue

            # else if there is not a constant difference, and the delta is
            # sufficiently small, the sample passes
            elif const_diff is None and abs(delta) < epsilon_abs:
                num_valid_samples += 1
                continue

            return False, "Not equivalent"

        # we must have at least min_samples samples to reach a conclusion
        if num_valid_samples >= min_samples:
            if const_diff and allow_const_diff:
                return True, "Numerically equivalent (up to constant)"
            elif const_diff:
                # if there is a constant difference, but a constant
                # difference is not allowed, the answer is wrong.
                return False, "Not equivalent"
            else:
                return True, "Numerically equivalent"

        return None

    def check_answer(
        self,
        target_expr: ExprABC,
        test_expr: ExprABC,
        is_inte_answer: bool = False,
    ) -> tuple[bool, str]:
        """
        Checks if two expressions are mathematically equivalent.
        The following steps are performed:
        - Checks for undefined symbols
        - Any constant of integration, c or C is disregarded
        - Both expressions are symbolically simplified
        - The two expressions are symbolically compared
        - The two expressions are numerically evaluated on a range of domains

        If is_inte_answer is True, then the two expressions may differ by an arbitrary
        constant (e.g. the constant of integration).
        """

        num_simplification_rounds: int = 3
        # domains are in decreasing size; any fail on any domain fails
        # the whole answer, so try as large a domain as possible at first.
        domains: list[tuple[float, float]] = [
            (-100.0, 100.0),
            (0.0, 100.0),
            (-100.0, 0.0),
            (-1.0, 1.0),
            (0.0, 1.0),
            (-1.0, 0.0),
            (-0.01, 0.01),
            (0.0, 0.01),
            (-0.01, 0),
        ]

        # check for undefined symbols
        undefined_symbols_out = self.__check_undefined_symbols(
            test_expr, is_inte_answer
        )
        if undefined_symbols_out:
            return undefined_symbols_out

        # for integration answers, check for a constant of integration, and
        # filter out the constants
        if is_inte_answer:
            _, target_expr = self.__check_const_of_inte(target_expr)
            has_const_symbol, without_const = self.__check_const_of_inte(test_expr)
            if has_const_symbol:
                test_expr = without_const
            else:
                return False, "No constant of integration"

        # perform rounds of symbolic simplification
        for _ in range(num_simplification_rounds):
            try:
                target_expr = Simplifier.simplify(target_expr)
                test_expr = Simplifier.simplify(test_expr)
            except (ZeroDivisionError, OverflowError, ValueError) as _e:
                # symbolic simplification may cause errors if the user enters
                # an undefined expression
                return False, "Undefined expression"

        if target_expr == test_expr:
            return True, "Symbolically equivalent"

        for domain in domains:
            domain_result = self.__evaluate_expr_on_domain(
                target_expr, test_expr, is_inte_answer, domain
            )
            if domain_result is not None:
                return domain_result
            # if None is returned the domain was inconclusive
            # so continue to try next domain

        # if every domain was inconclusive, then the answer is wrong by default
        return (
            False,
            f"Not equivalent (too few valid numeric points)",
        )
