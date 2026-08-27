from __future__ import annotations

import time
import collections
import typing

from clp.api import APIHandler, AttemptWithQuestionDict
from clp.cas import ExprABC, SymbolExpr, LatexFormatter, AnswerChecker
from clp.skill.skill_classes import SkillABC, Question


# The number of past attempts to consider when assigning a strength to each skill
PAST_ATTEMPT_WINDOW: int = 15

# The multiplicative penalty applied to the level of an incorrect answer
ATTEMPT_INCORRECT_PENALTY: float = -0.5
# The multiplicative penalty applied to the absolute value of the level of an answer,
# if a hint is used. i.e. negative levels are further reduced.
ATTEMPT_HINT_PENALITY: float = -0.1

# The weighting of how important a skill's ancestors are
SKILL_ANCESTOR_WEIGHT: float = 0.25
# The number of skill and level pairs to generate in each 'basket'
SKILL_BASKET_SIZE: int = 5

# The number of most recent past attempts to consider when levelling up or down a skill.
# If the number of correct attempts >= SKILL_LEVEL_UP_NUM, the skill is levelled up.
# Else if the number <= SKILL_LEVEL_DOWN_NUM, the skill is levelled down.
SKILL_LEVEL_CHANGE_WINDOW: int = 5
SKILL_LEVEL_UP_NUM: int = 4
SKILL_LEVEL_DOWN_NUM: int = 2


class QuestionResolver:
    """
    A QuestionResolver is an object that lasts for a single session (either an
    assignment or practice session). A QuestionResolver abstracts away the question
    generation and checking process, by:
    - Using an APIHandler to fetch assignment details.
    - Tracking session completion (and updating the server for assignments).
    - Selecting skills and skill levels to test according to a scheduling algorithm,
      described fully in the 'Design' section of the write-up.
    - Generating questions and tracking how long the user takes to answer them,
      whether they have used any hints, etc.
    - Checking question answers and updating the server to register the attempt.
    """

    def __init__(
        self,
        api_handler: APIHandler,
        skills: list[typing.Type[SkillABC]],
        num_questions: int,
        assignment_id: int | None = None,
    ) -> None:
        self.__api_handler: APIHandler = api_handler
        self.__skills: list[typing.Type[SkillABC]] = skills
        self.__num_questions: int = num_questions
        self.__num_completed: int = 0

        self.__last_question: Question | None = None
        self.__last_question_num_attempts: int = 0
        self.__last_attempt_hints_used: bool = False
        self.__last_attempt_ts: float = 0

        self.__assignment_id: int | None = assignment_id
        self.__skill_and_level_queue = collections.deque()

        if self.__assignment_id:
            self.__update_assignment_state()

    @classmethod
    def get_ancestors_skills(
        cls, skill: typing.Type[SkillABC]
    ) -> list[typing.Type[SkillABC]]:
        """Returns a complete list of ancestor skills of a given skill."""
        ancestors = skill.get_ancestors()
        full_ancestors = ancestors
        for ancestor in ancestors:
            full_ancestors.extend(cls.get_ancestors_skills(ancestor))
        return list(set(full_ancestors))

    def __update_assignment_state(self) -> None:
        """
        Updates the QuestionResolver's internal representation of the current
        assignment completion state (i.e. how many questions the user has completed).
        """
        if not self.__assignment_id:
            raise ValueError("Internal error: QuestionResolver has no assignment.")

        assignment_completions = self.__api_handler.users_assignments_get()
        if assignment_completions is None:
            raise ValueError("Internal error: could not fetch assignment completion.")

        for completion in assignment_completions:
            if completion["assignment"]["assignment_id"] == self.__assignment_id:
                self.__num_completed = completion["completion"]["correct_attempts"]
                break
        else:
            raise ValueError("Internal error: could not find assignment completion.")

    @staticmethod
    def __check_skill_level_up(recent_attempts: list[AttemptWithQuestionDict]) -> bool:
        """Checks if a skill should be levelled up, based on the recent attempts."""
        last_skill_level = recent_attempts[0]["question_skill_level"]
        num_correct = 0
        for attempt in recent_attempts[:SKILL_LEVEL_CHANGE_WINDOW]:
            if attempt["question_skill_level"] != last_skill_level:
                return False
            num_correct += attempt["is_correct"]
        return num_correct >= SKILL_LEVEL_UP_NUM

    @staticmethod
    def __check_skill_level_down(
        recent_attempts: list[AttemptWithQuestionDict],
    ) -> bool:
        """Checks if a skill should be levelled down, based on the recent attempts."""
        num_correct = 0
        for attempt in recent_attempts[:SKILL_LEVEL_CHANGE_WINDOW]:
            num_correct += attempt["is_correct"]
        return num_correct <= SKILL_LEVEL_DOWN_NUM

    def __update_skill_and_level_queue(self) -> None:
        """Updates the 'basket' of skills and levels."""
        skill_priorities = {}
        skill_levels = {}

        for skill in self.__skills:
            skill_name = skill.__name__

            # most recent attempts are first
            recent_attempts = self.__api_handler.attempts_get(skill_name=skill_name)
            recent_attempts = recent_attempts[:PAST_ATTEMPT_WINDOW]

            strength_sum = 0
            for attempt in recent_attempts:
                attempt_level = attempt["question_skill_level"]
                if not attempt["is_correct"]:
                    attempt_level *= ATTEMPT_INCORRECT_PENALTY
                if attempt["hints_used"]:
                    attempt_level += ATTEMPT_HINT_PENALITY * abs(attempt_level)
                strength_sum += attempt_level

            if not recent_attempts:
                skill_levels[skill] = 1

            elif self.__check_skill_level_up(recent_attempts):
                skill_levels[skill] = min(
                    4, recent_attempts[0]["question_skill_level"] + 1
                )

            elif self.__check_skill_level_down(recent_attempts):
                skill_levels[skill] = max(
                    1, recent_attempts[0]["question_skill_level"] - 1
                )

            else:
                skill_levels[skill] = recent_attempts[0]["question_skill_level"]

            skill_priorities[skill] = 1 - strength_sum / (2 * PAST_ATTEMPT_WINDOW)

        # adjust skill priorities based on ancestors
        adj_skill_priorities = skill_priorities
        for skill in self.__skills:
            for ancestor_skill in self.get_ancestors_skills(skill):
                if ancestor_skill in adj_skill_priorities:
                    weighted = skill_priorities[skill] * SKILL_ANCESTOR_WEIGHT
                    adj_skill_priorities[ancestor_skill] += weighted

        # dictionary with highest-priority skills first
        adj_skill_priorities = {
            k: v
            for k, v in sorted(
                adj_skill_priorities.items(), key=lambda x: x[1], reverse=True
            )
        }

        skills = list(adj_skill_priorities.keys())
        # pad out skills if needed, with the highest priority skill
        if len(skills) < SKILL_BASKET_SIZE:
            skills.extend([skills[0]] * (SKILL_BASKET_SIZE - len(skills)))
        for skill in skills:
            self.__skill_and_level_queue.append((skill, skill_levels[skill]))

    def check_answer(self, ua_expr: ExprABC):
        """Checks the user's answer."""
        self.__last_question_num_attempts += 1
        time_elapsed_seconds: int = round(time.time() - self.__last_attempt_ts)
        self.__last_attempt_ts = time.time()

        is_correct, msg = AnswerChecker(SymbolExpr("x")).check_answer(
            self.__last_question.answer_expr,
            ua_expr,
            self.__last_question.skill_name.startswith("Inte"),
        )

        feedback_hints_used = (
            "hints used" if self.__last_attempt_hints_used else "no hints used"
        )
        feedback_str = (
            f"{msg}, {feedback_hints_used}, attempt {self.__last_question_num_attempts}"
        )
        completion = self.__api_handler.attempts_post(
            self.__assignment_id,
            self.__last_question.skill_name,
            self.__last_question.skill_level,
            self.__last_question.question_latex,
            self.__last_question.answer_latex,
            LatexFormatter.format(ua_expr),
            is_correct,
            feedback_str,
            self.__last_question.hint_latex if self.__last_attempt_hints_used else "",
            time_elapsed_seconds,
        )
        if self.__assignment_id and completion:
            self.__num_completed = completion["correct_attempts"]
        else:
            self.__num_completed += 1 if is_correct else 0

        return is_correct, msg

    def next_question(self) -> Question:
        """Generates the next question and returns it."""
        if not self.__skill_and_level_queue:
            self.__update_skill_and_level_queue()

        skill, skill_level = self.__skill_and_level_queue.popleft()
        while True:
            question = skill.generate(skill_level)
            break

        self.__last_question = question
        self.__last_question_num_attempts = 0
        self.__last_attempt_hints_used = False
        self.__last_attempt_ts = time.time()
        return question

    def current_question(self) -> Question:
        """Returns the current question."""
        return self.__last_question

    def get_hint(self) -> str:
        """Returns the current question's hint."""
        self.__last_attempt_hints_used = True
        return self.__last_question.hint_latex

    def get_completion(self) -> tuple[float, str]:
        """Returns a tuple of the current session completion."""
        return (
            self.__num_completed / self.__num_questions,
            f"{self.__num_completed}/{self.__num_questions}",
        )
