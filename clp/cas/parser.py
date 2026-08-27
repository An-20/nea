from __future__ import annotations

import re
import dataclasses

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


@dataclasses.dataclass
class Token:
    kind: str
    value: str


# tuples of (kind, regex)
TOKEN_SPEC = [
    # numbers: integers or decimals
    ("NUMBER", r"\d+(\.\d+)?"),
    # identifiers: x, y, log, sin
    ("IDENTIFIER", r"[a-zA-Z]+"),
    # operators: +, -, /, *, ^
    ("OPERATOR", r"[+\-*\/^]"),
    # left parenthesis: (
    ("LEFT_PAREN", r"\("),
    # right parenthesis: )
    ("RIGHT_PAREN", r"\)"),
    # pipe: |
    ("PIPE", r"\|"),
    # comma: ,
    ("COMMA", r","),
    # whitespace: not significant
    ("SKIP", r"[ \t]+"),
    # catch bad characters
    ("REJECT", r"."),
]


TOKEN_REGEX = "|".join(f"(?P<{name}>{pattern})" for name, pattern in TOKEN_SPEC)


def tokenise(input_str: str) -> list[Token]:
    """
    Converts an input_str to a list of Tokens.
    Raises SyntaxError if there are unexpected characters in input_str.
    """
    tokens = []
    for match in re.finditer(TOKEN_REGEX, input_str):
        kind = match.lastgroup
        value = match.group()
        if kind == "SKIP":
            continue
        elif kind == "REJECT":
            raise SyntaxError(f"Unexpected character '{value}'")
        tokens.append(Token(kind, value))

    return tokens


class MathsParser:
    """
    A recursive descent parser for the maths mini-language.
    Full BNF description of the language is in the 'Design' section of the write-up.

    MathsParser is a parser object that takes in a list of Tokens, and parses them into
    an expression tree. It is a stateful object, tracking its current tokens and
    position through the input tokens.
    """

    def __init__(self, tokens: list[Token]) -> None:
        self.__tokens: list[Token] = tokens
        self.__pos: int = 0

    @classmethod
    def from_str(cls, input_str: str) -> MathsParser:
        """Creates a MathsParser from tokens by tokenising input_str"""
        tokens = tokenise(input_str)
        return cls(tokens)

    def parse(self) -> ExprABC:
        """
        Parses tokens to an ExprABC.
        Raises a ValueError if there is a syntax error in the input tokens.
        """
        parsed = self.__expr()
        if self.__peek():
            raise ValueError("Malformed expression input.")
        return parsed

    def __peek(self) -> Token | None:
        """Returns the next token, or None if the parser is out of tokens."""
        return self.__tokens[self.__pos] if self.__pos < len(self.__tokens) else None

    def __peek_kind(self, kind: str) -> bool:
        """Checks if the next token has a given kind."""
        return self.__peek() and self.__peek().kind == kind

    def __peek_operators(self, operators: str) -> bool:
        """Checks if the next token is an operator in the string operators."""
        return (
            self.__peek()
            and self.__peek().kind == "OPERATOR"
            and self.__peek().value in operators
        )

    def __consume(self) -> Token:
        """
        Consumes the next token, returning it.
        Raises ValueError if the parser is out of tokens.
        """
        if self.__pos >= len(self.__tokens):
            raise ValueError("Unexpected end of expression.")
        token = self.__tokens[self.__pos]
        self.__pos += 1
        return token

    def __expr(self):
        """Parses an expression."""
        terms = [self.__term()]
        while self.__peek_operators("+-"):
            operator = self.__consume().value
            term = self.__term()

            if operator == "+":
                terms.append(term)
            else:
                # subtraction is implemented by multiplying by -1 and adding
                terms.append(MulExpr(term, ConstExpr(-1), sort=False))

        if len(terms) == 1:
            return terms[0]

        # sort=False is necessary to ensure the previewed expression is exactly
        # identical to the user's expression, down to term ordering.
        return AddExpr(*terms, sort=False)

    def __term(self):
        """Parses a term."""
        factors = [self.__factor()]
        while True:
            token = self.__peek()
            if self.__peek_operators("*/"):
                op = self.__consume().value
                factors.append(
                    self.__factor()
                    if op == "*"
                    else (PowExpr(self.__factor(), ConstExpr(-1)))
                )
            # implicit multiplication by numbers, symbols, or a bracket
            elif token and token.kind in ("NUMBER", "IDENTIFIER", "LEFT_PAREN"):
                factors.append(self.__factor())
            else:
                break

        if len(factors) == 1:
            return factors[0]

        # sort=False is necessary to ensure the previewed expression is exactly
        # identical to the user's expression, down to factor ordering.
        return MulExpr(*factors, sort=False)

    def __factor(self):
        """Parses a factor."""
        unary = self.__unary()
        if self.__peek_operators("^"):
            self.__consume()
            return PowExpr(unary, self.__factor())
        return unary

    def __unary(self):
        """Parses an unary precedence expression."""
        if self.__peek_operators("+-"):
            op = self.__consume().value
            if op == "-":
                return MulExpr(ConstExpr(-1), self.__primary_expr())
        return self.__primary_expr()

    def __primary_expr(self):
        """
        Parses a primary expression (a number, symbol, function call,
        or parenthesised expression).
        """
        if self.__peek_kind("NUMBER"):
            return ConstExpr(float(self.__consume().value))

        elif self.__peek_kind("IDENTIFIER"):
            name = self.__consume().value

            if name == "e":
                return SymbolConstExpr.e()
            elif name == "pi":
                return SymbolConstExpr.pi()
            elif len(name) == 1:
                return SymbolExpr(name)
            elif name in ["alpha", "beta", "gamma", "delta"]:
                return SymbolExpr(name)

            # function call
            elif self.__peek_kind("LEFT_PAREN"):
                # get the function call arguments
                self.__consume()  # consume start LEFT_PAREN
                args = []
                if self.__peek() and self.__peek().kind != "RIGHT_PAREN":
                    args.append(self.__expr())
                    while self.__peek_kind("COMMA"):
                        self.__consume()
                        args.append(self.__expr())
                if not self.__peek():
                    raise ValueError("Unexpected end of expression.")
                self.__consume()  # consume end RIGHT_PAREN

                # special case: log base n
                if name == "log":
                    if len(args) == 2:
                        return LogExpr(args[0], args[1])
                    elif len(args) == 1:  # defaults to base-10
                        return LogExpr(ConstExpr(10), args[0])
                    else:
                        raise ValueError(
                            "Function 'log' takes either one or two arguments."
                        )

                if len(args) != 1 and name in ["ln" + "sqrt"] + TrigExpr.FN_NAMES:
                    raise ValueError(f"Function '{name}' takes one argument.")

                if name == "ln":
                    return LogExpr(SymbolConstExpr.e(), args[0])
                elif name == "sqrt":
                    return PowExpr(args[0], ConstExpr(0.5))
                elif name in TrigExpr.FN_NAMES:
                    return TrigExpr(name, args[0])
                elif name == "x":
                    raise ValueError(
                        f"To multiply a bracket by x, add a '*' in between."
                    )
                raise ValueError(f"Unknown function '{name}'")

            # special case function call for ln with modulus
            elif self.__peek_kind("PIPE"):
                self.__consume()  # consume start PIPE
                arg = self.__expr()
                if name != "ln" or not self.__peek_kind("PIPE"):
                    raise ValueError(
                        "Only function ln(x) supports |x| modulus notation."
                    )
                self.__consume()  # consume end PIPE
                return LogExpr(SymbolConstExpr.e(), arg, mod_arg=True)

            else:
                raise ValueError(f"Unknown identifier '{name}'")

        # parenthesised expression
        elif self.__peek_kind("LEFT_PAREN"):
            self.__consume()  # consume start LEFT_PAREN
            node = self.__expr()
            if self.__peek() and self.__peek().kind != "RIGHT_PAREN":
                raise ValueError(f"Mismatched parenthesis.")
            self.__consume()  # consume end RIGHT_PAREN
            return node

        else:
            if self.__peek() is None:
                raise ValueError("Unexpected end of expression.")
            raise ValueError(f"Unexpected token '{self.__peek().value}'")
