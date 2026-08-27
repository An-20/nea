from __future__ import annotations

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
from clp.cas.visitor import VisitorABC, Substitutor
from clp.cas.simplifier import Simplifier


class Differentiator(VisitorABC):
    """
    Stateful visitor that differentiates expressions with respect to a given variable
    (the wrt). A complete set of mathematical manipulations this visitor performs is
    described in the 'Design' section of the write-up.
    """

    @classmethod
    def diff(cls, expr: ExprABC, wrt: SymbolExpr) -> ExprABC:
        instance = cls(wrt)
        return instance.visit(expr)

    def __init__(self, wrt: SymbolExpr):
        self.wrt: SymbolExpr = wrt

    def visit(self, expr: ExprABC):
        expr = Simplifier.simplify(expr)
        return super().visit(expr)

    def visit_const(self, expr: ConstExpr):
        return ConstExpr.zero()

    def visit_symbol(self, expr: SymbolExpr):
        if expr.symbol == self.wrt.symbol:
            return ConstExpr.one()
        return ConstExpr.zero()

    def visit_add(self, expr: AddExpr):
        return AddExpr(*[self.visit(x) for x in expr.terms])

    def visit_mul(self, m: MulExpr):
        if not m.factors:
            return ConstExpr.zero()

        # apply general product rule
        terms = []
        for idx, factor in enumerate(m.factors):
            term_factors = [self.visit(factor)]
            for jdx in range(len(m.factors)):
                # add only the factors that aren't the factor at idx
                if idx == jdx:
                    continue
                term_factors.append(m.factors[jdx])
            terms.append(MulExpr(*term_factors))

        return AddExpr(*terms)

    def visit_pow(self, p: PowExpr):
        # handle base^const
        if p.power.is_const():
            n = p.power.const
            return MulExpr(
                p.power, self.visit(p.base), PowExpr(p.base, ConstExpr(n - 1))
            )

        # handle const^power
        elif p.base.is_const():
            return MulExpr(LogExpr(SymbolConstExpr.e(), p.base), self.visit(p.power), p)

        # handle base^power using chain rule
        return MulExpr(
            self.visit(MulExpr(LogExpr(SymbolConstExpr.e(), p.base), p.power)), p
        )

    def visit_log(self, expr: LogExpr):
        # handle log_const of f(x) using chain rule
        if isinstance(expr.base, (ConstExpr, SymbolConstExpr)):
            return MulExpr(
                PowExpr(LogExpr(SymbolConstExpr.e(), expr.base), ConstExpr(-1)),
                PowExpr(expr.argument, ConstExpr(-1)),
                self.visit(expr.argument),
            )

        # handle log_f(x)(g(x)) using chain rule
        return self.visit(
            MulExpr(
                LogExpr(SymbolConstExpr.e(), expr.argument),
                PowExpr(LogExpr(SymbolConstExpr.e(), expr.base), ConstExpr(-1)),
            )
        )

    def visit_trig(self, expr: TrigExpr):
        # apply well-known derivatives
        symbol = SymbolExpr("ILLEGAL SYMBOL NAME")
        known_derivatives = {
            "sin": TrigExpr("cos", symbol),
            "cos": MulExpr(ConstExpr(-1), TrigExpr("sin", symbol)),
            "tan": PowExpr(TrigExpr("sec", symbol), ConstExpr(2)),
            "sec": MulExpr(TrigExpr("sec", symbol), TrigExpr("tan", symbol)),
            "csc": MulExpr(
                ConstExpr(-1), TrigExpr("csc", symbol), TrigExpr("cot", symbol)
            ),
            "cot": MulExpr(
                ConstExpr(-1), PowExpr(TrigExpr("csc", symbol), ConstExpr(2))
            ),
        }
        if expr.fn_name in known_derivatives:
            # apply chain rule
            substitutor = Substitutor({symbol: expr.argument})
            return MulExpr(
                self.visit(expr.argument),
                substitutor.visit(known_derivatives[expr.fn_name]),
            )

        raise ValueError(f"Unknown trig_fn '{expr.fn_name}'")
