from __future__ import annotations

import typing

import customtkinter as ctk

if typing.TYPE_CHECKING:
    from ui_app import App

from clp.api import AttemptWithQuestionDict
from clp.ui.ui_common import AppFrameABC
from clp.ui.ui_common_frames import LatexCanvasFrame
from clp.ui.ui_utils import (
    pretty_print_datetime_from_iso,
    pretty_print_skill_name,
    remove_indentation,
)


class AttemptReviewFrame(AppFrameABC):
    """
    Frame used for reviewing user attempts. Used for reviewing personal user question
    history, and when reviewing assignments.
    """

    def __init__(self, parent: ctk.CTkFrame, controller: "App"):
        super().__init__(parent, controller, None)

        self.info_label = ctk.CTkLabel(self, text="")
        self.info_label.grid(pady=5)

        self.question_canvas = LatexCanvasFrame(
            self, "Question:", figure_size=(10, 1.6), figure_origin=(0.0, 0.15)
        )
        self.true_answer_canvas = LatexCanvasFrame(
            self, "Actual answer:", figure_size=(10, 1.2), figure_origin=(0.0, 0.5)
        )
        self.user_answer_canvas = LatexCanvasFrame(
            self, "User answer:", figure_size=(10, 1.2), figure_origin=(0.0, 0.5)
        )
        self.question_canvas.grid()
        self.true_answer_canvas.grid()
        self.user_answer_canvas.grid()

        self.feedback_label = ctk.CTkLabel(self, text="")
        self.feedback_label.grid(pady=5)

        self.button_area = ctk.CTkFrame(self)
        self.button_area.grid_rowconfigure(0, weight=1)
        self.prev_button = ctk.CTkButton(
            self.button_area, text="Previous", command=self._prev, width=75
        )
        self.question_number_label = ctk.CTkLabel(self.button_area, text="")
        self.next_button = ctk.CTkButton(
            self.button_area, text="Next", command=self._next, width=75
        )
        self.prev_button.grid(row=0, column=0, padx=10, pady=5)
        self.question_number_label.grid(row=0, column=1, padx=10, pady=5)
        self.next_button.grid(row=0, column=2, padx=10, pady=5)
        self.button_area.grid(padx=5, pady=5)

        self.__attempts: list = []
        self.__attempt_idx: int = 0

    def update_attempts(self, attempts: list):
        self.__attempts = attempts
        self.__attempt_idx = 0
        self.draw()

    def _next(self):
        if self.__attempt_idx >= len(self.__attempts) - 1:
            return
        self.__attempt_idx += 1
        self.draw()

    def _prev(self):
        if self.__attempt_idx <= 0:
            return
        self.__attempt_idx -= 1
        self.draw()

    def draw(self):
        if not self.__attempts:
            self.info_label.configure(text="No submissions to show.")
            self.question_canvas.clear()
            self.true_answer_canvas.clear()
            self.user_answer_canvas.clear()
            self.feedback_label.configure(text="")
            self.question_number_label.configure(text="No questions to show.")
            return

        attempt: AttemptWithQuestionDict = self.__attempts[self.__attempt_idx]
        datetime_pretty = pretty_print_datetime_from_iso(
            attempt["attempt_datetime_iso"], include_seconds=True
        )
        skill_name_pretty = pretty_print_skill_name(attempt["question_skill_name"])
        elapsed_time_seconds = attempt["elapsed_time_seconds"]
        info_text = f"""
        Skill: '{skill_name_pretty}' (level {attempt['question_skill_level']})
        Submitted on {datetime_pretty}, {elapsed_time_seconds} seconds elapsed.
        """
        self.info_label.configure(text=remove_indentation(info_text).strip())

        # handle hint drawing
        if attempt["hints_used"]:
            formatted = f"${attempt['question_str']}$\nHint: {attempt['hints_used']}"
            self.question_canvas.set_origin((0.0, 0.2))
            self.question_canvas.draw(formatted)
        else:
            self.question_canvas.set_origin((0.0, 0.5))
            self.question_canvas.draw(f"${attempt['question_str']}$")

        self.true_answer_canvas.draw(f"${attempt['question_true_answer']}$")
        self.user_answer_canvas.draw(f"${attempt['user_answer']}$")
        correct = "Correct" if attempt["is_correct"] else "Incorrect"
        self.feedback_label.configure(
            text=f"Feedback: {correct} ({attempt['feedback']})"
        )
        question_num_of = f"{self.__attempt_idx + 1} of {len(self.__attempts)}"
        self.question_number_label.configure(
            text=f"Showing question number {question_num_of}."
        )

    def on_load(self):
        pass
