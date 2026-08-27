import json
import typing

import customtkinter as ctk

if typing.TYPE_CHECKING:
    from ui_app import App

from clp.api import ClassDict, AssignmentWithCompletionDict
from clp.skill import QuestionResolver, SkillABC, SKILLS
from clp.ui.ui_utils import (
    pretty_print_datetime_from_iso,
    pretty_print_skill_name,
    pretty_print_assignment_skills,
)


class AssignmentItem(ctk.CTkFrame):
    """Item for a single assignment."""

    def __init__(
        self,
        parent: ctk.CTkFrame,
        controller: "App",
        datum: AssignmentWithCompletionDict,
    ):
        super().__init__(parent)
        self.controller = controller
        self.grid_columnconfigure(0, weight=0)
        self.grid_columnconfigure(1, weight=1)
        self.grid_rowconfigure(0, weight=1)

        assignment_id = datum["assignment"]["assignment_id"]
        assignment_name = datum["assignment"]["assignment_name"]
        assignment_numq = datum["assignment"]["num_questions"]
        assignment_due_date_iso = datum["assignment"]["due_datetime_iso"]

        skills_obj = json.loads(datum["assignment"]["question_set"])
        skills_pretty = pretty_print_assignment_skills(datum["assignment"])
        due_datetime_pretty = pretty_print_datetime_from_iso(assignment_due_date_iso)

        self.name_label = ctk.CTkLabel(self, text=f"{assignment_name}", width=300)
        self.info_label = ctk.CTkLabel(
            self,
            text=f"Due: {due_datetime_pretty}\nQuestions: {assignment_numq}\n"
            f"Skills: {skills_pretty}",
            width=300,
            justify="left",
        )

        def practise():
            practice_frame = self.controller.get_frame("PracticeFrame")
            question_resolver = QuestionResolver(
                self.controller.api_handler,
                [x for x in SKILLS if x.__name__ in skills_obj["skills"]],
                assignment_numq,
                assignment_id,
            )
            practice_frame.set_resolver(question_resolver)
            practice_frame.begin_session()
            self.controller.navigator_push("PracticeFrame")

        def view_answers():
            account_frame = self.controller.get_frame("AccountFrame")
            history_subframe = account_frame.tabview.history_frame
            history_subframe.filter_bar.assignment_combobox.set(assignment_name)
            history_subframe.filter_bar.skill_combobox.set("All skills")
            account_frame.tabview.set("My History")
            self.controller.navigator_push("AccountFrame")

        if datum["completion"]["is_complete"]:
            self.button = ctk.CTkButton(self, text="View answers", command=view_answers)
        else:
            self.button = ctk.CTkButton(self, text="Practise", command=practise)
        self.name_label.grid(column=0, row=0, padx=5, pady=5)
        self.info_label.grid(column=0, row=1, padx=5, pady=5)
        self.button.grid(column=1, row=1, padx=5, pady=5)


class ClassItem(ctk.CTkFrame):
    """
    Item for a single class. Changes between 'View assignment' and 'Manage Class'
    buttons depending on if user is a teacher.
    """

    def __init__(self, parent, controller: "App", datum: ClassDict):
        super().__init__(parent)
        self.grid_columnconfigure(0, weight=1)
        self.grid_rowconfigure(0, weight=1)
        self.controller = controller

        self.text_label = ctk.CTkLabel(self, text=f"{datum['class_name']}", width=200)
        self.text_label.grid(column=0, row=0, padx=5, pady=5)

        def manage_class():
            frame = self.controller.get_frame("ManageClassFrame")
            frame.sidebar.class_combobox.set(datum["class_name"])
            frame.class_id = datum["class_id"]
            self.controller.navigator_push("ManageClassFrame")

        def view_assignments():
            frame = self.controller.get_frame("StudentAssignmentsViewFrame")
            frame.filter_bar.class_combobox.set(datum["class_name"])
            frame.filter_bar.status_combobox.set("All assignments")
            self.controller.navigator_push("StudentAssignmentsViewFrame")

        def view_leaderboard():
            frame = self.controller.get_frame("LeaderboardFrame")
            frame.filter_bar.class_combobox.set(datum["class_name"])
            frame.filter_bar.skill_combobox.set("All skills")
            self.controller.navigator_push("LeaderboardFrame")

        self.button_area = ctk.CTkFrame(self)
        if self.controller.api_handler.is_teacher():
            self.top_button = ctk.CTkButton(
                self.button_area, text="Manage class", command=manage_class
            )
        else:
            self.top_button = ctk.CTkButton(
                self.button_area, text="View assignments", command=view_assignments
            )
        self.bottom_button = ctk.CTkButton(
            self.button_area, text="View leaderboard", command=view_leaderboard
        )
        self.top_button.grid(row=0, padx=5, pady=(5, 2.5))
        self.bottom_button.grid(row=1, padx=5, pady=(5, 2.5))
        self.button_area.grid(column=1, row=0, padx=5, pady=5)


class SkillQuickPracticeItem(ctk.CTkFrame):
    """Item with button to start a practise session for a given skill."""

    def __init__(
        self,
        parent: ctk.CTkFrame,
        controller: "App",
        datum: typing.Type[SkillABC],
    ):
        super().__init__(parent)
        self.controller = controller
        self.grid_columnconfigure(0, weight=0)
        self.grid_columnconfigure(1, weight=1)
        self.grid_rowconfigure(0, weight=1)

        def practise():
            frame = self.controller.get_frame("PracticeFrame")
            question_resolver = QuestionResolver(
                self.controller.api_handler,
                [datum],
                10,
            )
            frame.set_resolver(question_resolver)
            frame.begin_session()
            self.controller.navigator_push("PracticeFrame")

        pretty_skill_name = pretty_print_skill_name(datum.__name__)
        self.label = ctk.CTkLabel(self, text=f"Practise {pretty_skill_name}", width=300)
        self.practice_button = ctk.CTkButton(self, text="Practise", command=practise)
        self.label.grid(column=0, row=0, padx=5, pady=5)
        self.practice_button.grid(column=1, row=0, padx=5, pady=5)
