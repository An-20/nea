import json
import typing
import datetime

import customtkinter as ctk

if typing.TYPE_CHECKING:
    from ui_app import App

from clp.api import ClassAssignmentSummaryDict
from clp.ui.ui_common import AppFrameABC, AppFilterBarABC
from clp.ui.ui_common_frames import (
    ItemListFrame,
    SkillSelectionFrame,
)
from clp.ui.ui_common_items import AssignmentItem as StudentAssignmentItem
from clp.ui.ui_utils import (
    pretty_print_assignment_skills,
    pretty_print_datetime_from_iso,
    assignment_is_complete,
    assignment_is_overdue,
    assignment_is_upcoming,
    remove_indentation,
)


class StudentAssignmentsViewFilterBar(AppFilterBarABC):
    """
    FilterBar for student assignment view frame, which allows students to filter their
    assignments by class and by completion status.
    """

    def __init__(self, parent: ctk.CTkFrame, controller: "App"):
        super().__init__(parent, controller)
        self.class_label, self.class_combobox = self.add("Class:", ["All classes"])
        self.status_label, self.status_combobox = self.add(
            "Status:", ["All assignments", "Upcoming", "Overdue", "Complete"]
        )

    def on_load(self):
        classes = self.controller.user_classes.get()
        self.class_combobox.configure(
            values=["All classes"] + [x["class_name"] for x in classes]
        )


class StudentAssignmentsViewFrame(AppFrameABC):
    """
    Student assignment view frame. Allows users to view and practice their assignments,
    filtering by class and by completion status.
    """

    def __init__(self, parent: ctk.CTkFrame, controller: "App"):
        super().__init__(parent, controller, "My Assignments")
        self.grid_rowconfigure(2, weight=1)
        self.filter_bar = StudentAssignmentsViewFilterBar(self, controller)
        self.filter_bar.add_command(self.on_select)
        self.filter_bar.grid(pady=5)
        self.assignment_items = ItemListFrame(self, controller, StudentAssignmentItem)
        self.assignment_items.grid(sticky="nsew", padx=20, pady=20)

    def on_load(self):
        self.filter_bar.on_load()
        if self.controller.api_handler.is_teacher():
            self.assignment_items.update_placeholder_text(
                "No assignments (you are currently signed in as a teacher account)."
            )
            self.assignment_items.update_data([])
        else:
            self.assignment_items.update_placeholder_text("No assignments.")
            self.on_select()

    def on_select(self):
        selected_class_name = self.filter_bar.class_combobox.get()
        if selected_class_name == "All classes":
            class_filtered_assignments = self.controller.user_assignments.get()
        else:
            class_id = self.controller.get_class_id_from_name(selected_class_name)
            class_filtered_assignments = filter(
                lambda x: x["assignment"]["class_id"] == class_id,
                self.controller.user_assignments.get(),
            )
            class_filtered_assignments = list(class_filtered_assignments)

        status_filter = self.filter_bar.status_combobox.get()
        # by default, if status is "All assignments", filter_lambda just returns True
        filter_function = {
            "Upcoming": assignment_is_upcoming,
            "Overdue": assignment_is_overdue,
            "Complete": assignment_is_complete,
        }.get(status_filter, lambda x: True)
        status_filtered_assignments = filter(
            filter_function, class_filtered_assignments
        )
        self.assignment_items.update_data(list(status_filtered_assignments))


class TeacherAssignmentItem(ctk.CTkFrame):
    """
    Item for assignment in teacher assignment view frame.
    Shows the number of students that have completed a given assignment, and has a
    button to view the assignment responses.
    """

    def __init__(
        self,
        parent: ctk.CTkFrame,
        controller: "App",
        datum: ClassAssignmentSummaryDict,
    ):
        super().__init__(parent)
        self.grid_rowconfigure(0, weight=1)
        self.controller = controller

        assignment = datum["assignment"]
        assignment_name = assignment["assignment_name"]
        due_date_iso = assignment["due_datetime_iso"]
        numq = assignment["num_questions"]
        skills_pretty = pretty_print_assignment_skills(datum["assignment"])
        due_datetime_pretty = pretty_print_datetime_from_iso(due_date_iso)

        num_complete = datum["num_complete"]
        num_total = datum["num_total"]

        self.name_label = ctk.CTkLabel(self, text=f"{assignment_name}", width=400)
        label_text = f"""
        Due: {due_datetime_pretty}
        Questions: {numq}
        Skills: {skills_pretty}
        Completed: {num_complete} / {num_total} students
        """
        self.details_label = ctk.CTkLabel(
            self,
            text=remove_indentation(label_text).strip(),
            width=400,
        )

        def view():
            self.controller.get_frame("AssignmentResponseFrame").update_assignment(
                datum
            )
            self.controller.navigator_push("AssignmentResponseFrame")

        self.view_button = ctk.CTkButton(self, text="View", command=view)
        self.name_label.grid(pady=5)
        self.details_label.grid(pady=5)
        self.view_button.grid(pady=5)


class TeacherAssignmentsViewFrame(AppFrameABC):
    """
    Teacher assignment view subframe in the manage class tabview.
    Shows users the assignments that they have set to a specific class.
    """

    def __init__(self, parent: ctk.CTkFrame, controller: "App"):
        super().__init__(parent, controller, None)
        self.grid_rowconfigure(0, weight=1)
        self.assignment_items = ItemListFrame(
            self,
            controller,
            TeacherAssignmentItem,
            placeholder_text="This class has no assignments.",
        )
        self.assignment_items.grid(sticky="nsew", padx=20, pady=20)

    def on_load(self):
        selected_class_id = self.controller.get_frame("ManageClassFrame").class_id
        if selected_class_id is None:
            return
        assignments = self.controller.teacher_class_assignments.get(selected_class_id)
        if assignments is None:
            return
        self.assignment_items.update_data(assignments)


class AddAssignmentFrame(AppFrameABC):
    """
    Add assignment subframe in the manage class tabview.
    Allows teachers to add assignments to a class.
    """

    def __init__(self, parent: ctk.CTkFrame, controller: "App"):
        super().__init__(parent, controller, None)
        self.name_label, self.name_entry = self._make_label_and_entry(
            "Assignment name:"
        )
        self.date_label, self.date_entry = self._make_label_and_entry(
            "Assignment due date (DD/MM/YYYY):"
        )
        self.numq_label, self.numq_entry = self._make_label_and_entry(
            "Number of questions:"
        )
        self.skill_selection = SkillSelectionFrame(self)
        self.skill_selection.grid(sticky="ns")
        self.create_button = ctk.CTkButton(
            self,
            text="Create",
            command=self.on_create,
        )
        self.create_button.grid()
        self.status_label = ctk.CTkLabel(self, text="")
        self.status_label.grid()

    def _validate(self):
        if not self.controller.get_frame("ManageClassFrame").class_id:
            return "No class selected."
        if out := self._validate_name("Assignment name", self.name_entry.get()):
            return out
        try:
            due_date = datetime.datetime.strptime(self.date_entry.get(), "%d/%m/%Y")
            if due_date < datetime.datetime.now():
                return "Due date must be in the future."
        except Exception:
            return "Due date must be a valid date in the format DD/MM/YYYY."
        numq = self.numq_entry.get()
        if not numq.isdigit() or int(numq) not in range(2, 32):
            return "Number of questions must be an integer between 2 and 32."
        if not self.skill_selection.get_selected_skills():
            return "Must select one or more skills for assignment."
        return None

    def on_create(self):
        validate_message = self._validate()
        if validate_message:
            self.status_label.configure(text=validate_message)
            return

        question_set = {
            "skills": [x.__name__ for x in self.skill_selection.get_selected_skills()]
        }
        question_set_json = json.dumps(question_set)

        _is_success, message = self.controller.api_handler.assignments_post(
            self.controller.get_frame("ManageClassFrame").class_id,
            self.name_entry.get(),
            datetime.datetime.strptime(self.date_entry.get(), "%d/%m/%Y").strftime(
                "%Y-%m-%dT%H:%M:%S"
            ),
            int(self.numq_entry.get()),
            question_set_json,
        )
        self.status_label.configure(text=message)

    def on_load(self):
        self.status_label.configure(text="Successfully created assignment.")
