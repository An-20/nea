from __future__ import annotations

import json
import typing

import customtkinter as ctk

if typing.TYPE_CHECKING:
    from ui_app import App

from clp.api import ClassAssignmentSummaryDict, AssignmentCompletionDict
from clp.ui.ui_common import AppFrameABC, AppFilterBarABC
from clp.ui.ui_common_frames import ItemListFrame
from clp.ui.ui_common_review import AttemptReviewFrame
from clp.ui.ui_utils import (
    pretty_print_datetime_from_iso,
    remove_indentation,
    SKILL_NAMES_PRETTY,
    skill_pretty_name_to_skill,
)


class AssignmentResponseUserItem(ctk.CTkFrame):
    """Item with student name and button to view their responses."""

    def __init__(self, parent: ctk.CTkFrame, controller: "App", datum: dict):
        super().__init__(parent)
        self.controller = controller
        name_formatted = datum["name_formatted"]

        def on_view():
            frame = self.controller.get_frame("AssignmentResponseFrame")
            frame.filter_bar.student_combobox.set(name_formatted)
            frame.on_student_selection()

        self.name_label = ctk.CTkLabel(self, text=name_formatted, width=150)
        self.view_button = ctk.CTkButton(self, text="View", command=on_view, width=75)
        self.name_label.grid(row=0, column=0, padx=5, pady=5)
        self.view_button.grid(row=0, column=1, padx=5, pady=5)


class AssignmentResponseAnalyticsFrame(ctk.CTkScrollableFrame):
    """Scrollable container frame for assignment analytics."""

    def __init__(self, parent: ctk.CTkFrame, controller: "App"):
        super().__init__(parent)
        self.controller: "App" = controller
        self.configure(width=250)
        self.grid_columnconfigure(index=0, weight=1)
        self.analytics_label = ctk.CTkLabel(self, text="", width=200)
        self.analytics_label.grid(padx=5, pady=5)

    def on_load(self):
        pass


class AssignmentResponseSidebar(AppFrameABC):
    """Sidebar for assignment response frame."""

    def __init__(self, parent: ctk.CTkFrame, controller: "App"):
        super().__init__(parent, controller, "View Assignment Responses")
        self.grid_rowconfigure(6, weight=1)
        self.configure(border_width=2)

        self.analytics_frame = AssignmentResponseAnalyticsFrame(self, controller)
        self.analytics_frame.grid(padx=10, pady=10, sticky="nsew")
        self.filter_label, self.filter_combobox = self._make_label_and_combobox(
            "Filter by completion status:", ["Complete", "Not complete"]
        )
        self.filter_combobox.configure(
            command=lambda _: controller.get_frame(
                "AssignmentResponseFrame"
            ).on_completion_status_selection()
        )
        self.user_items = ItemListFrame(
            self, controller, AssignmentResponseUserItem, "No students."
        )
        self.user_items.grid(padx=10, pady=10, sticky="nsew")

    def on_load(self):
        pass

    def update_analytics(self, assignment_summary: ClassAssignmentSummaryDict):
        assignment = assignment_summary["assignment"]
        assignment_id = assignment_summary["assignment"]["assignment_id"]
        num_complete = assignment_summary["num_complete"]
        num_students = assignment_summary["num_total"]
        skills = json.loads(assignment["question_set"])["skills"]
        skills_pretty = "".join(f"- {x}\n" for x in skills)

        class_item = self.controller.get_class_by_id(assignment["class_id"])
        analytics = self.controller.api_handler.assignments_analytics_get(assignment_id)
        by_skill_name = analytics["by_skill_name"]
        all_skills = analytics["all_skills"]

        text = f"""
        Assignment details
        Assignment: {assignment["assignment_name"]}
        Class: {class_item['class_name']}
        Due: {pretty_print_datetime_from_iso(assignment['due_datetime_iso'])}
        Number of questions: {assignment['num_questions']}
        Number of students complete: {num_complete}/{num_students}
        
        Skills tested:\n{skills_pretty}
        Assignment analytics (all skills):
        Average correct attempts: {all_skills[0] / num_students:.2f}
        Average total attempts: {all_skills[1] / num_students:.2f}
        Average skill level: {all_skills[2]:.2f}
        Average time elapsed (s): {all_skills[3]:.2f}

        Assignment analytics (by skill):
        """
        for skill_name, num_correct, num_attempts, avg_level, avg_time in by_skill_name:
            text += f"""
            Skill '{skill_name}':
            Average correct attempts: {num_correct / num_students:.2f}
            Average total attempts: {num_attempts / num_students:.2f}
            Average skill level: {avg_level:.2f}
            Average time elapsed (s): {avg_time:.2f}
            """

        self.analytics_frame.analytics_label.configure(
            text=remove_indentation(text).strip()
        )

    def update_user_items(self, completions: list[AssignmentCompletionDict]):
        self.user_items.update_data(completions)


class AssignmentResponseFilterBar(AppFilterBarABC):
    """
    FilterBar for assignment response, that allows teachers to filter attempts by
    student and skill.
    """

    def __init__(self, parent: ctk.CTkFrame, controller: "App"):
        super().__init__(parent, controller)
        self.student_label, self.student_combobox = self.add(
            "Student:", ["No student selected"]
        )
        self.skill_label, self.skill_combobox = self.add(
            "Skill:", ["All skills"] + SKILL_NAMES_PRETTY, width=250
        )

    def on_load(self):
        pass


class AssignmentResponseFrame(AppFrameABC):
    """
    Assignment response frame that allows teachers to view responses to their
    assignments.
    """

    def __init__(self, parent: ctk.CTkFrame, controller: "App"):
        super().__init__(parent, controller, None)
        self.grid_rowconfigure(1, weight=1)
        self.grid_columnconfigure(0, weight=0)
        self.grid_columnconfigure(1, weight=1)

        self.sidebar = AssignmentResponseSidebar(self, controller)
        self.sidebar.filter_combobox.configure(
            command=lambda _: self.on_completion_status_selection()
        )
        self.filter_bar = AssignmentResponseFilterBar(self, controller)
        self.filter_bar.add_command(lambda: self.on_student_selection())
        self.review_frame = AttemptReviewFrame(self, controller)

        self.sidebar.grid(row=0, column=0, rowspan=2, padx=10, pady=10, sticky="nsw")
        self.filter_bar.grid(row=0, column=1, padx=5, pady=5)
        self.review_frame.grid(row=1, column=1, padx=5, pady=5, sticky="nsew")

        self.__assignment_summary: ClassAssignmentSummaryDict | None = None
        self.__users_by_name: dict | None = None

    def update_assignment(self, assignment_summary: ClassAssignmentSummaryDict):
        self.__assignment_summary = assignment_summary
        assignment = assignment_summary["assignment"]
        class_users = self.controller.teacher_class_users.get(assignment["class_id"])
        class_users = {x["user_id"]: x for x in class_users}
        completions = self.controller.api_handler.assignments_completions_get(
            assignment["assignment_id"]
        )
        if completions is None:
            raise ValueError

        self.__users_by_name = {}
        for completion in completions:
            user_id = completion["user_id"]
            user = class_users[user_id]
            firstname, lastname = user["firstname"], user["lastname"]
            name_formatted = f"{firstname} {lastname} ({user['username']})"
            self.__users_by_name[name_formatted] = {
                "name_formatted": name_formatted,
                "user": user,
                "completion": completion,
            }

        user_names_formatted = list(sorted(self.__users_by_name.keys()))
        self.filter_bar.student_combobox.configure(values=user_names_formatted)

        self.sidebar.update_analytics(assignment_summary)
        self.on_completion_status_selection()

    def on_student_selection(self):
        student_name = self.filter_bar.student_combobox.get()
        if student_name == "No student selected":
            return
        user_id = self.__users_by_name[student_name]["user"]["user_id"]

        skill_name = None
        if self.filter_bar.skill_combobox.get() != "All skills":
            skill_name = skill_pretty_name_to_skill(
                self.filter_bar.skill_combobox.get()
            )

        attempts = self.controller.api_handler.attempts_get(
            user_id=user_id,
            assignment_id=self.__assignment_summary["assignment"]["assignment_id"],
            skill_name=skill_name,
        )
        self.review_frame.update_attempts(attempts)

    def on_completion_status_selection(self):
        filter_status = self.sidebar.filter_combobox.get()
        is_complete = filter_status == "Complete"
        filtered_users = [
            x
            for x in self.__users_by_name.values()
            if x["completion"]["is_complete"] == is_complete
        ]
        self.sidebar.update_user_items(filtered_users)

    def on_load(self):
        pass
