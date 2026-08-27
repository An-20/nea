from __future__ import annotations

import abc
import math
import functools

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


class VisitorABC(abc.ABC):
    """
    Visitor Abstract Base Class

    This ABC describes the interface that Visitor subclasses must implement, and
    also provides a default implementation for visit() that dispatches to the correct
    visit_node function for any expression tree node.
    """

    def visit(self, expr: ExprABC):
        if isinstance(expr, ConstExpr):
            return self.visit_const(expr)
        elif isinstance(expr, SymbolExpr):
            return self.visit_symbol(expr)
        elif isinstance(expr, AddExpr):
            return self.visit_add(expr)
        elif isinstance(expr, MulExpr):
            return self.visit_mul(expr)
        elif isinstance(expr, PowExpr):
            return self.visit_pow(expr)
        elif isinstance(expr, LogExpr):
            return self.visit_log(expr)
        elif isinstance(expr, TrigExpr):
            return self.visit_trig(expr)
        raise ValueError(f"Unknown expression node type '{type(expr)}'")

    @abc.abstractmethod
    def visit_const(self, expr: ConstExpr):
        pass

    @abc.abstractmethod
    def visit_symbol(self, expr: SymbolExpr):
        pass

    @abc.abstractmethod
    def visit_add(self, expr: AddExpr):
        pass

    @abc.abstractmethod
    def visit_mul(self, expr: MulExpr):
        pass

    @abc.abstractmethod
    def visit_pow(self, expr: PowExpr):
        pass

    @abc.abstractmethod
    def visit_log(self, expr: LogExpr):
        pass

    @abc.abstractmethod
    def visit_trig(self, expr: TrigExpr):
        pass


class NumericalEvaluator(VisitorABC):
    """
    Stateless visitor that numerically evaluates an expression using floating-point
    numbers, producing an approximate result for the value of an expression. Any
    SymbolExprs in the expression will cause an error to be raised.
    """

    @classmethod
    def evaluate(cls, expr: ExprABC) -> float:
        """Evaluate a given expression, returning a float."""
        instance = cls()
        return instance.visit(expr)

    def visit_const(self, expr: ConstExpr):
        return float(expr.const)

    def visit_symbol(self, expr: SymbolExpr):
        if isinstance(expr, SymbolConstExpr):
            return float(expr.const)
        raise ValueError("NumericEvaluator requires ExprABCs without SymbolExprs")

    def visit_add(self, expr: AddExpr):
        return sum(self.visit(x) for x in expr.terms)

    def visit_mul(self, expr: MulExpr):
        return functools.reduce(lambda x, y: x * self.visit(y), expr.factors, 1)

    def visit_pow(self, expr: PowExpr):
        return self.visit(expr.base) ** self.visit(expr.power)

    def visit_log(self, expr: LogExpr):
        return math.log(self.visit(expr.argument), self.visit(expr.base))

    def visit_trig(self, expr: TrigExpr):
        trig_fn = {
            "sin": math.sin,
            "cos": math.cos,
            "tan": math.tan,
            "sec": lambda x: 1 / math.cos(x),
            "csc": lambda x: 1 / math.sin(x),
            "cot": lambda x: 1 / math.tan(x),
        }[expr.fn_name]
        return trig_fn(self.visit(expr.argument))


class Substitutor(VisitorABC):
    """
    Stateful visitor that symbolically substitutes in a new expression for certain
    symbols. This is controlled by the values dict, which is a dictionary of
    {symbol: expr}, e.g. {SymbolExpr("x"): ConstExpr(2)} to substitute all instances of
    x with 2.
    """

    @classmethod
    def substitute(cls, expr: ExprABC, values: dict[SymbolExpr, ExprABC]) -> ExprABC:
        """
        Substitutes in the substitutions in values into the input expr,
        returning an ExprABC.
        """
        instance = cls(values)
        return instance.visit(expr)

    def __init__(self, values: dict[SymbolExpr, ExprABC]) -> None:
        self.values: dict[SymbolExpr, ExprABC] = values

    def visit_const(self, expr: ConstExpr):
        return expr

    def visit_symbol(self, expr: SymbolExpr):
        if expr in self.values:
            return self.values[expr]
        return expr

    def visit_add(self, expr: AddExpr):
        return AddExpr(*[self.visit(x) for x in expr.terms])

    def visit_mul(self, expr: MulExpr):
        return MulExpr(*[self.visit(x) for x in expr.factors])

    def visit_pow(self, expr: PowExpr):
        return PowExpr(self.visit(expr.base), self.visit(expr.power))

    def visit_log(self, expr: LogExpr):
        return LogExpr(self.visit(expr.base), self.visit(expr.argument))

    def visit_trig(self, expr: TrigExpr):
        return TrigExpr(expr.fn_name, self.visit(expr.argument))


class VariableChecker(VisitorABC):
    """
    Stateless visitor that returns a set of variables that an expression varies with.
    """

    @classmethod
    def check_const(cls, expr: ExprABC, wrt: SymbolExpr) -> bool:
        """
        Returns a bool indicating if an expression is constant with respect to a given
        symbol wrt.
        """
        variables = cls.check_variables(expr)
        # if wrt is not in variables, then the expression is constant
        # with respect to wrt
        return wrt not in variables

    @classmethod
    def check_variables(cls, expr: ExprABC) -> set[SymbolExpr]:
        """Returns a set of SymbolExprs of variables in the expression."""
        instance = cls()
        return instance.visit(expr)

    def visit_const(self, expr: ConstExpr):
        return set()

    def visit_symbol(self, expr: SymbolExpr):
        return {expr}

    def visit_add(self, expr: AddExpr):
        return set().union(*[self.visit(x) for x in expr.terms])

    def visit_mul(self, expr: MulExpr):
        return set().union(*[self.visit(x) for x in expr.factors])

    def visit_pow(self, expr: PowExpr):
        return self.visit(expr.base) | self.visit(expr.power)

    def visit_log(self, expr: LogExpr):
        return self.visit(expr.argument) | self.visit(expr.base)

    def visit_trig(self, expr: TrigExpr):
        return self.visit(expr.argument)
