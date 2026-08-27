from __future__ import annotations

import abc
import math
from fractions import Fraction


MUL_EXPR_RANK = 0
ADD_EXPR_RANK = 1
POW_EXPR_RANK = 2
SYMBOL_EXPR_RANK = 3
LOG_EXPR_RANK = 4
TRIG_EXPR_RANK = 5
SYMBOL_CONST_EXPR_RANK = 6
CONST_EXPR_RANK = 7


class ExprABC(abc.ABC):
    """
    Expression Abstract Base Class

    This ABC describes the interface that Expr subclasses must implement, in particular
    the as_key_tuple() method, which is used for hashing, equality checks, and sorting.
    Full details of key-tuples are in the 'Design' section of the write-up.

    This ABC also provides implementations of utility methods, including __hash__,
    __eq__, __lt__, __repr__, and the is_const(), is_symbol(), ... methods.
    """

    @abc.abstractmethod
    def as_key_tuple(self) -> tuple:
        """Returns a key-tuple."""
        pass

    def __hash__(self):
        """Hashes the key-tuple."""
        return hash(self.as_key_tuple())

    def __eq__(self, other):
        """Checks for equality of the key-tuple."""
        if not isinstance(other, ExprABC):
            return False
        return self.as_key_tuple() == other.as_key_tuple()

    def __lt__(self, other):
        """Makes comparison based on lexicographic ordering of key-tuple."""
        if not isinstance(other, ExprABC):
            return NotImplemented
        return self.as_key_tuple() < other.as_key_tuple()

    def __repr__(self):
        """Returns human-readable string representation of the ExprABC."""
        attributes = []
        for k, v in self.__dict__.items():
            if not k.startswith("__"):
                attributes.append(f"{k}={repr(v)}")
        return f"{self.__class__.__name__}({', '.join(attributes)})"

    def is_const(self):
        return isinstance(self, ConstExpr)

    def is_symbol(self):
        return isinstance(self, SymbolExpr)

    def is_add(self):
        return isinstance(self, AddExpr)

    def is_mul(self):
        return isinstance(self, MulExpr)

    def is_pow(self):
        return isinstance(self, PowExpr)

    def is_log(self):
        return isinstance(self, LogExpr)

    def is_trig(self):
        return isinstance(self, TrigExpr)

    def is_leaf(self):
        return self.is_symbol() or self.is_const()


class ConstExpr(ExprABC):

    def __init__(self, const: int | float | Fraction):
        self.const = Fraction(const)

    def as_key_tuple(self) -> tuple:
        return CONST_EXPR_RANK, self.const

    @classmethod
    def zero(cls):
        return cls(Fraction(0))

    @classmethod
    def one(cls):
        return cls(Fraction(1))


class SymbolExpr(ExprABC):

    def __init__(self, symbol: str):
        self.symbol = symbol

    def as_key_tuple(self) -> tuple:
        return SYMBOL_EXPR_RANK, self.symbol


class SymbolConstExpr(SymbolExpr):

    def __init__(self, symbol: str, const: float | Fraction):
        super().__init__(symbol)
        self.const = const

    @classmethod
    def pi(cls):
        return cls("pi", math.pi)

    @classmethod
    def e(cls):
        return cls("e", math.e)

    def as_key_tuple(self) -> tuple:
        return SYMBOL_CONST_EXPR_RANK, self.symbol


class AddExpr(ExprABC):

    def __init__(self, *terms: ExprABC, sort: bool = True):
        if not terms:
            raise ValueError("No terms to initialise AddExpr.")

        self.terms: list[ExprABC] = []
        for term in terms:
            if isinstance(term, AddExpr):
                self.terms.extend(term.terms)
            else:
                self.terms.append(term)

        if sort:
            self.terms = sorted(self.terms)

    def as_key_tuple(self) -> tuple:
        return ADD_EXPR_RANK, tuple([x.as_key_tuple() for x in self.terms])


class MulExpr(ExprABC):

    def __init__(self, *factors: ExprABC, sort: bool = True):
        if not factors:
            raise ValueError("No factors to initialise MulExpr.")

        self.factors: list[ExprABC] = []
        for factor in factors:
            if isinstance(factor, MulExpr):
                self.factors.extend(factor.factors)
            else:
                self.factors.append(factor)

        if sort:
            self.factors = sorted(self.factors)

    def as_key_tuple(self) -> tuple:
        return MUL_EXPR_RANK, tuple([x.as_key_tuple() for x in self.factors])


class PowExpr(ExprABC):

    def __init__(self, base: ExprABC, power: ExprABC):
        self.base: ExprABC = base
        self.power: ExprABC = power

    def as_key_tuple(self) -> tuple:
        return POW_EXPR_RANK, self.base.as_key_tuple(), self.power.as_key_tuple()


class LogExpr(ExprABC):

    def __init__(self, base: ExprABC, argument: ExprABC, mod_arg: bool = False):
        self.base: ExprABC = base
        self.argument: ExprABC = argument
        self.mod_arg: bool = mod_arg

    def as_key_tuple(self) -> tuple:
        return (
            LOG_EXPR_RANK,
            self.base.as_key_tuple(),
            self.argument.as_key_tuple(),
            self.mod_arg,
        )


class TrigExpr(ExprABC):

    FN_NAMES: list[str] = [
        "sin",
        "cos",
        "tan",
        "sec",
        "csc",
        "cot",
    ]

    def __init__(self, fn_name: str, argument: ExprABC):
        if fn_name not in self.FN_NAMES:
            raise ValueError
        self.fn_name = fn_name
        self.argument = argument

    def as_key_tuple(self) -> tuple:
        # order by list of functions in FN_NAMES, e.g. sin, then sec, instead of
        # purely alphabetically
        fn_name_idx = self.FN_NAMES.index(self.fn_name)
        return TRIG_EXPR_RANK, fn_name_idx, self.argument.as_key_tuple()
