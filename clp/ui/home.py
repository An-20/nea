import abc
import typing
import datetime

import customtkinter as ctk

if typing.TYPE_CHECKING:
    from ui_app import App

from clp.skill import SKILLS
from clp.ui.ui_common import AppFrameABC
from clp.ui.ui_common_frames import ItemListFrame
from clp.ui.ui_common_items import AssignmentItem, ClassItem, SkillQuickPracticeItem
from clp.ui.ui_utils import (
    pretty_print_skill_name,
    remove_indentation,
    assignment_is_upcoming,
)


class HomeFrameWidgetABC(AppFrameABC, abc.ABC):
    """ABC for HomeFrame widgets with default styling."""

    def __init__(self, parent: ctk.CTkFrame, controller: "App", title: str):
        super().__init__(parent, controller, title)
        self.grid_rowconfigure(2, weight=1)
        self.configure(border_width=1)


class HomeFrameProgressWidget(HomeFrameWidgetABC):
    """Progress widget with greeting and user statistics."""

    def __init__(self, parent: ctk.CTkFrame, controller: "App"):
        super().__init__(parent, controller, "My Progress")
        self.info_label = ctk.CTkLabel(self, text="")
        self.info_label.grid(pady=2)

    def on_load(self):
        progress = self.controller.api_handler.users_analytics_get()
        if progress is None:
            return

        # list of tuples of (skill_name, is_correct, count)
        by_skill = progress["by_skill_name"]
        by_skill_correct = [(x[0], x[2]) for x in by_skill if x[1]]
        by_skill_correct_sorted = sorted(by_skill_correct, key=lambda x: x[1])
        total_questions = sum(x[1] for x in by_skill_correct)

        if by_skill_correct_sorted:
            top_name, top_num = by_skill_correct_sorted[-1]
            top_name = pretty_print_skill_name(top_name)
            bottom_name, bottom_num = by_skill_correct_sorted[0]
            bottom_name = pretty_print_skill_name(bottom_name)

        else:
            top_name, top_num = bottom_name, bottom_num = ("N/A", "N/A")

        user_firstname = self.controller.api_handler.user_firstname()
        platform_name = "Calculus Learning Platform"  # to minimise code line length
        qc = "questions correct"
        info_label_text = f"""{self.__get_greeting()}, {user_firstname}!\n
        To date, you have completed {total_questions} questions on {platform_name}.\n
        Your most practised skill is '{top_name}', with {top_num} {qc}.\n
        Your least practised skill is '{bottom_name}', with {bottom_num} {qc}.
        """
        self.info_label.configure(text=remove_indentation(info_label_text))

    @staticmethod
    def __get_greeting():
        current_time = datetime.datetime.now()
        if current_time.hour < 12:
            return "Good morning"
        elif current_time.hour < 18:
            return "Good afternoon"
        else:
            return "Good evening"


class HomeFramePracticeWidget(HomeFrameWidgetABC):
    """Progress widget with buttons to quickly practise skills."""

    def __init__(self, parent: ctk.CTkFrame, controller: "App"):
        super().__init__(parent, controller, "My Practice")
        self.info_label = ctk.CTkLabel(
            self, text="Quickly practise calculus skills with the options below."
        )
        self.info_label.grid(pady=2)
        self.skills_items = ItemListFrame(self, controller, SkillQuickPracticeItem)
        self.skills_items.grid(sticky="nsew", padx=10, pady=5)

    def on_load(self):
        self.skills_items.update_data(SKILLS)


class HomeFrameAssignmentsWidget(HomeFrameWidgetABC):
    """Assignments widget with buttons to quickly access upcoming assignments."""

    def __init__(self, parent: ctk.CTkFrame, controller: "App"):
        super().__init__(parent, controller, "My Assignments")
        self.info_label = ctk.CTkLabel(
            self, text="View and complete upcoming assignments below."
        )
        self.info_label.grid(pady=2)
        self.assignment_items = ItemListFrame(self, controller, AssignmentItem)
        self.assignment_items.grid(sticky="nsew", padx=10, pady=(5, 10))

    def on_load(self):
        if self.controller.api_handler.is_teacher():
            self.assignment_items.update_placeholder_text(
                "You have no upcoming assignments "
                "(you are currently signed in as a teacher account)."
            )
            self.assignment_items.update_data([])
        else:
            self.assignment_items.update_placeholder_text(
                "You have no upcoming assignments."
            )
            assignments = self.controller.user_assignments.get()
            filtered_assignments = list(filter(assignment_is_upcoming, assignments))
            self.assignment_items.update_data(filtered_assignments)


class HomeFrameClassesWidget(HomeFrameWidgetABC):
    """Classes widget with buttons to quickly access user classes."""

    def __init__(self, parent: ctk.CTkFrame, controller: "App"):
        super().__init__(parent, controller, "My Classes")
        self.info_label = ctk.CTkLabel(
            self, text="View class assignments and leaderboards with the options below."
        )
        self.info_label.grid(pady=2)
        self.class_items = ItemListFrame(
            self,
            controller,
            ClassItem,
            placeholder_text="You have no classes.",
        )
        self.class_items.grid(sticky="nsew", padx=10, pady=(5, 10))

    def on_load(self):
        self.controller.classes_data_student = (
            self.controller.api_handler.users_classes_get()
        )
        self.class_items.update_data(self.controller.classes_data_student)


class HomeFrame(AppFrameABC):
    """The main frame of the application, composed of four widgets."""

    def __init__(self, parent: ctk.CTkFrame, controller: "App"):
        super().__init__(parent, controller, None)
        self.grid_rowconfigure(0, weight=1)

        self.container = ctk.CTkFrame(self, fg_color=("#eee7dd", "#2e261f"))
        self.container.grid_columnconfigure(0, weight=2)
        self.container.grid_columnconfigure(1, weight=3)
        self.container.grid_rowconfigure(0, weight=1)

        # column 1: progress and practice
        self.left_col = ctk.CTkFrame(self.container, fg_color=("#eee7dd", "#2e261f"))
        self.left_col.grid_columnconfigure(0, weight=1)
        self.left_col.grid_rowconfigure(1, weight=1)
        self.progress_widget = HomeFrameProgressWidget(self.left_col, controller)
        self.progress_widget.grid(row=0, sticky="nsew", padx=(10, 5), pady=(10, 5))
        self.practice_widget = HomeFramePracticeWidget(self.left_col, controller)
        self.practice_widget.grid(row=1, sticky="nsew", padx=(10, 5), pady=(5, 10))

        # column 2: classes and assignments
        self.right_col = ctk.CTkFrame(self.container, fg_color=("#eee7dd", "#2e261f"))
        self.right_col.grid_columnconfigure(0, weight=1)
        self.right_col.grid_rowconfigure(0, weight=1)
        self.assignments_widget = HomeFrameAssignmentsWidget(self.right_col, controller)
        self.assignments_widget.grid(row=0, sticky="nsew", padx=(5, 10), pady=(10, 5))
        self.classes_widget = HomeFrameClassesWidget(self.right_col, controller)
        self.classes_widget.grid(row=1, sticky="nsew", padx=(5, 10), pady=(5, 10))

        self.left_col.grid(row=0, column=0, sticky="nsew")
        self.right_col.grid(row=0, column=1, sticky="nsew")
        self.container.grid(row=0, column=0, sticky="nsew")

    def on_load(self):
        self.progress_widget.on_load()
        self.practice_widget.on_load()
        self.assignments_widget.on_load()
        self.classes_widget.on_load()
