from __future__ import annotations

import typing


class UserDict(typing.TypedDict):
    user_id: int
    firstname: str
    lastname: str
    username: str
    is_teacher: bool


class ClassDict(typing.TypedDict):
    class_id: int
    class_name: str
    class_code: str


class AssignmentDict(typing.TypedDict):
    assignment_id: int
    class_id: int
    assignment_name: str
    due_datetime_iso: str
    num_questions: int
    question_set: str


class ClassAssignmentSummaryDict(typing.TypedDict):
    assignment: AssignmentDict
    num_complete: int
    num_total: int


class AssignmentCompletionDict(typing.TypedDict):
    user_id: int
    assignment_id: int
    correct_attempts: int
    incorrect_attempts: int
    is_complete: bool
    complete_datetime_iso: str


class AssignmentWithCompletionDict(typing.TypedDict):
    assignment: AssignmentDict
    completion: AssignmentCompletionDict


class AssignmentAnalyticsDict(typing.TypedDict):
    # tuples of: (skill_name, total_correct_attempts, total_attempts,
    # average_level, average_time_elapsed)
    by_skill_name: list[tuple[str, int, int, float, float]]
    all_skills: tuple[int, int, float, float]


class AttemptWithQuestionDict(typing.TypedDict):
    attempt_id: int
    user_id: int
    assignment_id: int | None
    attempt_datetime_iso: str
    question_skill_name: str
    question_skill_level: int
    question_str: str
    question_true_answer: str
    user_answer: str
    is_correct: bool
    feedback: str
    hints_used: str
    elapsed_time_seconds: int


class LeaderboardItemDict(typing.TypedDict):
    user_id: int
    username: int
    user_firstname: str
    user_lastname: str
    count: int


class UserAnalyticsDict(typing.TypedDict):
    # tuples of (skill_name, is_correct, count)
    by_skill_name: list[tuple[str, bool, int]]

    # tuples of (skill_name, is_correct, count)
    by_skill_level: list[tuple[int, bool, int]]

    # tuples of (iso_datetime, count)
    by_date: list[tuple[str, int]]
