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
from clp.cas.visitor import VisitorABC, Substitutor, VariableChecker
from clp.cas.simplifier import Simplifier
from clp.cas.differentiator import Differentiator
from clp.cas.factor_checker import FactorChecker
from clp.cas.matrices import Matrix2, Matrix3


MAX_INTEGRATION_DEPTH: int = 4


class Integrator(VisitorABC):
    """
    Stateful visitor that attempts to integrate expressions with respect to a given
    variable (the wrt). In general, integration may fail, causing None to be returned.

    A complete set of mathematical manipulations this visitor performs is  described in
    the 'Design' section of the write-up.
    """

    @classmethod
    def inte(cls, expr: ExprABC, wrt: SymbolExpr) -> ExprABC | None:
        instance = cls(wrt)
        return instance.visit(expr)

    def __init__(self, wrt: SymbolExpr):
        self.wrt: SymbolExpr = wrt
        self.__depth: int = 0

    def visit_const(self, expr: ConstExpr):
        return self.try_inte_term(expr)

    def visit_symbol(self, expr: SymbolExpr):
        return self.try_inte_term(expr)

    def visit_add(self, expr: AddExpr):
        integrated_terms = []
        for term in expr.terms:
            integrated = self.try_inte_term(term)
            if not integrated:
                return None
            integrated_terms.append(integrated)
        return AddExpr(*integrated_terms)

    def visit_mul(self, expr: MulExpr):
        if out := self.try_inte_term(expr):
            return out
        return None

    def visit_pow(self, expr: PowExpr):
        return self.try_inte_term(expr)

    def visit_log(self, expr: LogExpr):
        return self.try_inte_term(expr)

    def visit_trig(self, expr: TrigExpr):
        return self.try_inte_term(expr)

    @staticmethod
    def __get_factors(expr: MulExpr, reverse_factors: bool) -> tuple[ExprABC, ExprABC]:
        if len(expr.factors) != 2:
            raise ValueError("Unreachable!")
        left, right = expr.factors
        if reverse_factors:
            return right, left
        return left, right

    def __check_monomial(self, expr: ExprABC) -> int | None:
        """
        Checks if a term is a monomial. Returns the degree of the monomial, else if not
        monomial, returns None.
        A monomial is any of the following forms:
        - b, for a constant b
        - x, for a symbol x
        - ax, for a constant a
        - x^n, for a non-negative integer n
        - ax^n, for a constant a and non-negative integer n
        """

        def is_valid_power(p: ExprABC):
            return p.is_const() and p.const.denominator == 1 and p.const < 0

        if isinstance(expr, ConstExpr):
            return 0
        elif expr == self.wrt:
            return 1

        elif isinstance(expr, PowExpr):
            if expr.base != self.wrt:
                return None
            if not is_valid_power(expr.power):
                return None
            return expr.power.const

        elif isinstance(expr, MulExpr):
            if len(expr.factors) != 2:
                return None
            # check that the second factor is a constant
            if not expr.factors[1].is_const():
                return None
            # check that the first factor is x, or x^n
            if expr.factors[0] == self.wrt:
                return 1
            elif expr.factors[0].is_pow() and expr.factors[0].base == self.wrt:
                if is_valid_power(expr.factors[0].power):
                    return expr.factors[0].power

        return None

    def __check_simple_polynomial(self, expr: ExprABC, degree: int) -> bool:
        """
        Checks if a term is a simple polynomial of given degree. Returns a bool.
        A simple polynomial is:
        - formed of monomial(s)
        - has zero or more terms for each degree from 0 to degree
        - has no terms with a degree higher than degree
        """
        if isinstance(expr, (ConstExpr, SymbolExpr, PowExpr, MulExpr)):
            monomial_degree = self.__check_monomial(expr)
            if not monomial_degree:
                return False
            return monomial_degree <= degree

        elif isinstance(expr, AddExpr):
            monomial_degrees = []
            for term in expr.terms:
                monomial_degree = self.__check_monomial(term)
                if monomial_degree is None or monomial_degree > degree:
                    return False
                monomial_degrees.append(monomial_degree)
            return len(set(monomial_degrees)) == len(monomial_degrees)

        return False

    def __check_linear_factor(self, expr: ExprABC) -> bool:
        """
        Checks if a term is a linear factor (a polynomial of degree 1). Returns a bool.
        """
        return self.__check_simple_polynomial(expr, 1)

    @staticmethod
    def __get_coefficient_on(expr: ExprABC, symbol: SymbolExpr) -> Fraction | None:
        """
        Given an expression, gets the coefficient on the symbol. Returns a Fraction or
        None on failure. This function works for simple expressions, e.g. those used
        when using partial fractions. Specifically, it works for:
        - SymbolExprs
        - MulExprs of the form ax (for some constant a)
        - AddExprs where one (and only one) term is of the form x or ax
        """

        def get_coeff_on_mul(mul: MulExpr) -> Fraction | None:
            if len(mul.factors) != 2:
                return None
            if mul.factors[0] == symbol and mul.factors[1].is_const():
                return mul.factors[1].const
            return None

        if expr == symbol:
            return Fraction(1)
        elif isinstance(expr, MulExpr):
            return get_coeff_on_mul(expr)
        elif isinstance(expr, AddExpr):
            for term in expr.terms:
                if term == symbol:
                    return Fraction(1)
                if isinstance(term, MulExpr) and (out := get_coeff_on_mul(term)):
                    return out
        return Fraction(0)

    def __remove_constant_terms(self, expr: ExprABC):
        """
        Removes trailing constant terms from an integration result e.g. x + 5 would
        become just x. If the whole expression is constant, returns ConstExpr.zero().
        """
        expr = Simplifier.simplify(expr)
        if expr.is_add():
            filtered_terms = [
                t for t in expr.terms if not VariableChecker.check_const(t, self.wrt)
            ]
            if not filtered_terms:
                return ConstExpr.zero()
            return AddExpr(*filtered_terms)

        if VariableChecker.check_const(expr, self.wrt):
            return ConstExpr.zero()
        return expr

    def try_inte_term(self, expr: ExprABC) -> ExprABC | None:
        """Tries to integrate a term."""
        # constant-reduce the term
        factor: ExprABC = ConstExpr.one()
        term: ExprABC = expr
        if isinstance(expr, MulExpr):
            if expr.factors[-1].is_const():
                factor = expr.factors[-1]
                term = Simplifier.simplify(MulExpr(*expr.factors[:-1]))

        if out := self.try_inte_reduced_term(term, False):
            return MulExpr(factor, self.__remove_constant_terms(out))
        if isinstance(term, MulExpr):
            # try reversing the order of factors
            if out := self.try_inte_reduced_term(term, True):
                return MulExpr(factor, self.__remove_constant_terms(out))
        return None

    def try_inte_reduced_term(self, expr: ExprABC, reverse_factors: bool):
        """
        Tries to integrate a constant-reduced term.
        - reverse_factors is passed through to each integration method to control
          factor ordering in methods that support it.
        """

        if self.__depth >= MAX_INTEGRATION_DEPTH:
            return None

        self.__depth += 1
        try:
            if out := self.try_inte_const(expr):
                return out
            if out := self.try_inte_by_partial_fractions(expr):
                return out
            if isinstance(expr, MulExpr) and len(expr.factors) != 2:
                # all other methods require MulExpr with exactly 2 terms; give up
                return None

            if out := self.try_inte_reverse_power_rule(expr, reverse_factors):
                return out
            if out := self.try_inte_reverse_exponential(expr, reverse_factors):
                return out
            if out := self.try_inte_trig_fn(expr, reverse_factors):
                return out
            if out := self.try_inte_by_parts(expr, reverse_factors):
                return out
            return None

        finally:
            self.__depth -= 1

    def try_inte_const(self, expr: ExprABC) -> ExprABC | None:
        """
        Tries to integrate an expression of any form, by identifying
        if it constant with respect to the variable to be integrated.
        """
        if VariableChecker.check_const(expr, self.wrt):
            return MulExpr(expr, self.wrt)
        return None

    def try_inte_reverse_power_rule(
        self, expr: ExprABC, reverse_factors: bool
    ) -> ExprABC | None:
        """
        Tries to integrate an expression of the form f'(x) (f(x))^n.
        The input expression must be constant-reduced.
        Accepts the following forms:
        - MulExpr with factors [f'(x), (f(x))^n]
        - PowExpr of (f(x))^n where f'(x) is a constant
        - SymbolExpr
        - ConstExpr
        """
        left: ExprABC
        base: ExprABC
        power: ExprABC

        if isinstance(expr, MulExpr):
            left, right = self.__get_factors(expr, reverse_factors)
            if isinstance(right, PowExpr):
                base = right.base
                power = right.power
            else:
                base = right
                power = ConstExpr.one()

        elif isinstance(expr, PowExpr):
            left = ConstExpr.one()
            base = expr.base
            power = expr.power

        elif isinstance(expr, SymbolExpr):
            if expr != self.wrt:
                return None
            left = ConstExpr.one()
            base = self.wrt
            power = ConstExpr.one()

        elif isinstance(expr, ConstExpr):
            left = expr
            base = self.wrt
            power = ConstExpr.zero()

        else:
            return None

        if not isinstance(power, ConstExpr):
            return None

        base_diffed = Simplifier.simplify(Differentiator.diff(base, self.wrt))
        factor = FactorChecker.is_multiple(left, base_diffed)
        if not factor:
            return None
        if power.const == -1:
            return MulExpr(
                ConstExpr(factor), LogExpr(SymbolConstExpr.e(), base, mod_arg=True)
            )
        else:
            new_power = AddExpr(power, ConstExpr.one())
            return MulExpr(
                ConstExpr(factor),
                PowExpr(new_power, ConstExpr(-1)),
                PowExpr(base, new_power),
            )

    def try_inte_reverse_exponential(
        self, expr: ExprABC, reverse_factors: bool
    ) -> ExprABC | None:
        """
        Tries to integrate an expression of the form f'(x) e^(f(x)).
        The input expression must be constant-reduced.
        Accepts the following forms:
        - MulExpr with factors [f'(x), e^(f(x))]
        - PowExpr of e^(f(x)) where f'(x) is a constant
        """
        left: ExprABC
        right: PowExpr

        if isinstance(expr, MulExpr):
            left, right = self.__get_factors(expr, reverse_factors)
            if not isinstance(right, PowExpr):
                return None
        elif isinstance(expr, PowExpr):
            left = ConstExpr.one()
            right = expr
        else:
            return None
        if right.base != SymbolConstExpr.e():
            return None

        inner_diffed = Simplifier.simplify(Differentiator.diff(right.power, self.wrt))
        factor = FactorChecker.is_multiple(left, inner_diffed)
        if not factor:
            return None
        return MulExpr(ConstExpr(factor), PowExpr(SymbolConstExpr.e(), right.power))

    def try_inte_trig_fn(self, expr: ExprABC, reverse_factors: bool) -> ExprABC | None:
        """
        Tries to integrate an expression of the form g'(x) f(g(x)) for a trig function
        derivative f(x). The input expression must be constant-reduced.
        Accepts the following forms:
        - MulExpr with factors [g'(x), f(g(x))]
        - TrigExpr of f(g(x)) where g'(x) is a constant
        - PowExpr of f(g(x)) (for some trig function derivatives like
          d/dx(tan x) = sec^2 x)
        """
        right: ExprABC
        inner: ExprABC

        if isinstance(expr, MulExpr):
            _left, right = self.__get_factors(expr, reverse_factors)
        elif isinstance(expr, (TrigExpr, PowExpr)):
            right = expr
        else:
            return None

        if isinstance(right, TrigExpr):
            inner = right.argument
        elif isinstance(right, PowExpr):
            if not right.power.is_const():
                return None
            if not isinstance(right.base, TrigExpr):
                return None
            inner = right.base.argument
        else:
            return None

        # try all trig fns
        for trig_fn_name in TrigExpr.FN_NAMES:
            potential = TrigExpr(trig_fn_name, inner)
            potential_diff = Simplifier.simplify(
                Differentiator.diff(potential, self.wrt)
            )
            factor = FactorChecker.is_multiple(expr, potential_diff)
            if factor:
                return MulExpr(ConstExpr(factor), potential)
        return None

    def try_inte_by_parts(self, expr: ExprABC, reverse_factors: bool) -> ExprABC | None:
        """
        Tries to integrate an expression of the form f(x) g(x) by parts.
        The input expression must be constant-reduced.
        Accepts the following forms:
        - MulExpr with factors [f(x), g(x)]
        """
        if not isinstance(expr, MulExpr):
            return None
        left, right = self.__get_factors(expr, reverse_factors)
        left_diff = Differentiator.diff(left, self.wrt)
        if not left_diff:
            return None
        left_diff = Simplifier.simplify(left_diff)

        right_int = self.visit(right)
        if not right_int:
            return None
        right_int = Simplifier.simplify(right_int)

        to_integrate = Simplifier.simplify(MulExpr(left_diff, right_int))
        integrated = self.visit(to_integrate)
        if not integrated:
            return None
        return AddExpr(MulExpr(left, right_int), MulExpr(ConstExpr(-1), integrated))

    def try_inte_by_partial_fractions(self, expr: ExprABC) -> ExprABC | None:
        """
        Tries to integrate an expression of the form f(x)g(x)h(x)... by partial
        fractions. The input expression must be constant-reduced.
        Accepts the following forms:
        - MulExpr with factors [f(x), g(x), ...]

        This function will attempt to rewrite the expression using partial fractions,
        where:
         - the numerator is at most a linear polynomial
         - the denominator is a product of linear factors, with total powers summing
           to <= 3
        This function accepts repeated linear factors in the denominator, up to a power
        of 2.
        """
        if not isinstance(expr, MulExpr):
            return None
        numerator_factor = None
        denom_factors: list[PowExpr] = []
        repeated_denom_factors: list[PowExpr] = []
        for factor in expr.factors:
            if factor.is_pow():
                if not self.__check_linear_factor(factor.base):
                    return None
                if not factor.power.is_const() or factor.power.const.denominator != 1:
                    return None
                power = factor.power.const
                if power == -1:
                    denom_factors.append(factor)
                elif power == -2:
                    repeated_denom_factors.append(factor)
                else:
                    return None
                continue

            if self.__check_linear_factor(factor):
                if numerator_factor:
                    return None
                numerator_factor = factor
                continue

            return None

        # set up partial fractions
        if numerator_factor is None:
            numerator_factor = ConstExpr.one()
        lhs = numerator_factor

        denominator_power_total = len(denom_factors) + 2 * len(repeated_denom_factors)
        if denominator_power_total not in [2, 3]:
            return None
        denominator = MulExpr(
            *[
                PowExpr(x.base, ConstExpr(-x.power.const))
                for x in denom_factors + repeated_denom_factors
            ]
        )

        a_sym, b_sym, c_sym = SymbolExpr("A"), SymbolExpr("B"), SymbolExpr("C")
        symbols = [c_sym, b_sym, a_sym]
        rhs_terms = []
        form_terms = []

        if repeated_denom_factors:
            factor = repeated_denom_factors[0]
            factor_single = PowExpr(factor.base, ConstExpr(-1))
            # for repeated factor (px + q)^2, fraction is A/(px + q) + B/(px + q)^2
            # generate only the single factor term with A first
            numerator = symbols.pop()
            rhs_terms.append(MulExpr(numerator, factor_single, denominator))
            form_terms.append(MulExpr(numerator, factor_single))

        # now the rest of the have a form K / f(x) where f(x) is single or repeated.
        for factor in denom_factors + repeated_denom_factors:
            # for single factor (px + q), fraction is A/(px + q)
            # or for repeated factor (px + q)^2, here we add the fraction B/(px + q)^2
            numerator = symbols.pop()
            rhs_terms.append(MulExpr(numerator, factor, denominator))
            form_terms.append(MulExpr(numerator, factor))

        rhs = AddExpr(*rhs_terms)
        rhs = Simplifier.simplify(rhs)
        form = AddExpr(*form_terms)

        # now we have two sides of an equation, with 2 or 3 unknowns
        # we can substitute in values of x to find equations in A, B, (and possibly C)
        symbols_used = 3 - len(symbols)
        equations: list[tuple[ExprABC, ConstExpr]] = []
        for x in range(symbols_used):
            substitutor = Substitutor({self.wrt: ConstExpr(x)})
            lhs_eval = Simplifier.simplify(substitutor.visit(lhs))
            rhs_eval = Simplifier.simplify(substitutor.visit(rhs))
            # additional simplification needed to distribute constants
            rhs_eval = Simplifier.simplify(rhs_eval)

            # the left hand side must be a single numerical constant
            if not lhs_eval.is_const():
                return None

            equations.append((lhs_eval, rhs_eval))

        if symbols_used == 2:
            matrix_rows = []
            vec2_rows = []
            for lhs_eval, rhs_eval in equations:
                matrix_row = []
                for symbol in [a_sym, b_sym]:
                    matrix_row.append(self.__get_coefficient_on(rhs_eval, symbol))
                matrix_rows.append(matrix_row)
                vec2_rows.append(lhs_eval.const)
            mat2 = Matrix2(matrix_rows)
            if mat2.det() == 0:
                return None
            a_val, b_val = mat2.inverse().left_mul_vec2(vec2_rows)
            substitute_values = {a_sym: a_val, b_sym: b_val}

        elif symbols_used == 3:
            matrix_rows = []
            vec3_rows = []
            for lhs_eval, rhs_eval in equations:
                matrix_row = []
                for symbol in [a_sym, b_sym, c_sym]:
                    matrix_row.append(self.__get_coefficient_on(rhs_eval, symbol))
                matrix_rows.append(matrix_row)
                vec3_rows.append(lhs_eval.const)
            mat3 = Matrix3(matrix_rows)
            if mat3.det() == 0:
                return None
            a_val, b_val, c_val = mat3.inverse().left_mul_vec3(vec3_rows)
            substitute_values = {a_sym: a_val, b_sym: b_val, c_sym: c_val}

        else:
            raise ValueError("unreachable - already checked for max 3 coefficients")

        substitute_values = {k: ConstExpr(v) for k, v in substitute_values.items()}
        form = Substitutor.substitute(form, substitute_values)
        form = Simplifier.simplify(form)
        return self.visit(form)
