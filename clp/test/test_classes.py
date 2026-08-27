from __future__ import annotations

import os
import abc
import time
import typing
import datetime

from clp.cas import (
    LatexFormatter,
    Simplifier,
    Differentiator,
    Integrator,
    MathsParser,
    ExprABC,
    SymbolExpr,
    AnswerChecker,
)


COLOUR_ENABLED: bool = True

if COLOUR_ENABLED:
    # enables ansi escape characters in terminal
    os.system("")


def colourise(s: str, colour: str) -> str:
    """Colourises a string using ANSI escape codes."""
    ansi_colours = {
        "HEADER": "\033[95m",
        "BLUE": "\033[94m",
        "GREEN": "\033[92m",
        "RED": "\033[91m",
        "YELLOW": "\033[0;33m",
        "ENDC": "\033[0m",
    }

    if not COLOUR_ENABLED:
        return s
    colour = colour.upper()
    if colour not in ansi_colours:
        raise ValueError(f"colour '{colour}' not in ANSI_COLOURS")
    return f"{ansi_colours[colour]}{s}{ansi_colours['ENDC']}"


class TestOutcome(typing.TypedDict):
    """Dictionary for an outcome of a single test."""

    test_ref: str  # test reference
    test_input_str: str
    expected_output_str: str
    test_output_str: str
    is_pass: bool
    test_feedback: str
    test_elapsed_time_ns: int
    test_datetime: datetime.datetime


class TestABC(abc.ABC):

    def __init__(self, test_ref: str):
        self.test_ref: str = test_ref

    def run(self) -> TestOutcome:
        start_time = time.perf_counter_ns()
        (
            test_input_str,
            test_output_str,
            expected_output_str,
            is_pass,
            test_feedback,
        ) = self._run()
        end_time = time.perf_counter_ns()

        pass_fail = (
            colourise("[PASS]", "GREEN") if is_pass else colourise("[FAIL]", "RED")
        )
        print(
            f"{pass_fail} on [{self.test_ref}] ${test_input_str}$: "
            f"expected {expected_output_str}, got {test_output_str} ({test_feedback})"
        )

        return {
            "test_ref": self.test_ref,
            "test_input_str": test_input_str,
            "expected_output_str": expected_output_str,
            "test_output_str": test_output_str,
            "is_pass": is_pass,
            "test_feedback": test_feedback,
            "test_elapsed_time_ns": end_time - start_time,
            "test_datetime": datetime.datetime.now(),
        }

    @abc.abstractmethod
    def _run(self) -> tuple[str, str, str, bool, str]:
        """
        Underlying abstract method to actually run the test.
        Returns a tuple of (test_input_str, test_output_str,
            expected_output_str, is_pass, test_feedback).
        """

    @staticmethod
    def str_to_expr(input_str: str) -> ExprABC:
        parser = MathsParser.from_str(input_str)
        expr = parser.parse()
        expr = Simplifier.simplify(expr)
        return expr

    @staticmethod
    def fmt_expr(expr: ExprABC) -> str:
        return LatexFormatter.format(expr)

    @staticmethod
    def _symbol():
        return SymbolExpr("x")


class ParserTest(TestABC):

    def __init__(self, test_ref: str, test_input: str, expected_output: ExprABC):
        super().__init__(test_ref)
        self.test_input = test_input
        self.expected_output = expected_output

    def _run(self) -> tuple[str, str, str, bool, str]:
        test_output = self.str_to_expr(self.test_input)
        test_input_fmt = f'\\,$"{self.test_input}"$\\,'
        expected_output_fmt = self.fmt_expr(self.expected_output)
        test_output_fmt = self.fmt_expr(test_output)
        is_eq = self.expected_output == test_output
        return test_input_fmt, expected_output_fmt, test_output_fmt, is_eq, str(is_eq)


class AnswerCheckerTest(TestABC):

    def __init__(
        self,
        test_ref: str,
        actual_answer: str,
        user_answer: str,
        is_inte_answer: bool,
        expected_output: tuple[bool, str],
    ):
        super().__init__(test_ref)
        self.actual_answer: ExprABC = self.str_to_expr(actual_answer)
        self.user_answer: ExprABC = self.str_to_expr(user_answer)
        self.is_inte_answer: bool = is_inte_answer
        self.expected_output: tuple[bool, str] = expected_output

    def _run(self) -> tuple[str, str, str, bool, str]:
        test_output = AnswerChecker(SymbolExpr("x")).check_answer(
            self.actual_answer, self.user_answer, self.is_inte_answer
        )
        test_input_fmt = (
            f"A=\\,{self.fmt_expr(self.user_answer)}\\,$\n"
            f"$B=\\,{self.fmt_expr(self.actual_answer)}\\,;A=B?\\,"
        )
        is_eq = self.expected_output == test_output
        return (
            test_input_fmt,
            f'\\,$"{test_output}"$\\,',
            f'\\,$"{self.expected_output}"$\\,',
            is_eq,
            str(is_eq),
        )


class SymbolicTestABC(TestABC):

    def __init__(self, test_ref: str, test_input: str, expected_output: str):
        super().__init__(test_ref)
        self.test_input: ExprABC = self.str_to_expr(test_input)
        self.expected_output: ExprABC = self.str_to_expr(expected_output)

    def _run(self) -> tuple[str, str, str, bool, str]:
        test_input, expected_output, test_output = self._run_symbolic()
        test_output = Simplifier.simplify(test_output)

        test_input_fmt = self.fmt_expr(test_input)
        expected_output_fmt = self.fmt_expr(expected_output)
        test_output_fmt = self.fmt_expr(test_output)

        is_eq = AnswerChecker(self._symbol()).check_answer(expected_output, test_output)

        return test_input_fmt, test_output_fmt, expected_output_fmt, is_eq[0], is_eq[1]

    @abc.abstractmethod
    def _run_symbolic(self) -> tuple[ExprABC, ExprABC, ExprABC]:
        """Returns a tuple of (test_input, expected_output, test_output)"""


class DiffTest(SymbolicTestABC):

    def _run_symbolic(self) -> tuple[ExprABC, ExprABC, ExprABC]:
        diffed = Differentiator.diff(self.test_input, self._symbol())
        diffed = Simplifier.simplify(diffed)
        return self.test_input, self.expected_output, diffed


class InteTest(SymbolicTestABC):

    def _run_symbolic(self) -> tuple[ExprABC, ExprABC, ExprABC]:
        inted = Integrator.inte(self.test_input, self._symbol())
        inted = Simplifier.simplify(inted)
        return self.test_input, self.expected_output, inted
