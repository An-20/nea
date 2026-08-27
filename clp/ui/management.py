from __future__ import annotations

import typing

import customtkinter as ctk

if typing.TYPE_CHECKING:
    from ui_app import App

from clp.api import UserDict
from clp.ui.assignment import AddAssignmentFrame, TeacherAssignmentsViewFrame
from clp.ui.ui_common import AppFrameABC, AppTabviewABC
from clp.ui.ui_common_frames import ItemListFrame
from clp.ui.ui_utils import remove_indentation


class ManageClassUserItem(ctk.CTkFrame):
    """
    Item for a single user in the ManageClassFrame. Displays the user's name, username,
    and account type.
    """

    def __init__(self, parent: ctk.CTkFrame, controller: "App", datum: UserDict):
        super().__init__(parent)
        self.controller = controller
        self.grid_columnconfigure(index=0, weight=1)
        self.username_label = ctk.CTkLabel(self, text=datum["username"], width=100)
        self.name_label = ctk.CTkLabel(
            self, text=f"{datum['firstname']} {datum['lastname']}", width=150
        )
        is_teacher = datum["is_teacher"]
        self.teacher_label = ctk.CTkLabel(
            self,
            text="Teacher" if is_teacher else "Student",
            corner_radius=5,
            fg_color="#ffa58a" if is_teacher else "#e1c9b7",
            width=75,
        )
        self.username_label.grid(row=0, column=0, padx=5, pady=5)
        self.name_label.grid(row=0, column=1, padx=5, pady=5)
        self.teacher_label.grid(row=0, column=2, padx=25, pady=5)


class ManageClassOverviewFrame(AppFrameABC):
    """Overview / user list subframe for class management tabview."""

    def __init__(self, parent: ctk.CTkFrame | ctk.CTk, controller: "App"):
        super().__init__(parent, controller, None)
        self.grid_rowconfigure(index=1, weight=1)
        self.info_label = ctk.CTkLabel(self, text="")
        self.info_label.grid(padx=5, pady=(10, 5))
        self.user_items = ItemListFrame(
            self, controller, ManageClassUserItem, "This class has no users."
        )
        self.user_items.grid(sticky="nsew", padx=20, pady=(0, 20))

    def on_load(self):
        selected_class_id = self.controller.get_frame("ManageClassFrame").class_id
        if selected_class_id is None:
            return

        for class_item in self.controller.user_classes.get(allow_cache=True):
            if class_item["class_id"] != selected_class_id:
                continue
            text = f"""
            Class ID: {class_item['class_id']}
            Class name: {class_item['class_name']}
            Class code: {class_item['class_code']}\n\n
            Class users:
            """
            self.info_label.configure(text=remove_indentation(text).strip())

        class_users = self.controller.teacher_class_users.get(selected_class_id)
        self.user_items.update_data(class_users)


class ManageClassSidebar(AppFrameABC):
    """Sidebar for class management frame."""

    def __init__(self, parent: ctk.CTkFrame, controller: "App"):
        super().__init__(parent, controller, "Manage Classes")
        self.configure(border_width=2)
        self.class_label, self.class_combobox = self._make_label_and_combobox(
            "Select a class", ["No class selected"]
        )
        self.class_combobox.configure(width=150, command=lambda _: self.on_select())

        info_label_text = """
        Join an existing class or
        create a new class
        with the options below.
        """
        self.info_label = ctk.CTkLabel(
            self, text=remove_indentation(info_label_text).strip()
        )
        self.info_label.grid(pady=(20, 5))
        self.join_class_button = ctk.CTkButton(
            self,
            text="Join an existing class",
            command=lambda: controller.navigator_push("ClassesViewFrame"),
            width=150,
        )
        self.join_class_button.grid(padx=10, pady=5)
        self.create_class_button = ctk.CTkButton(
            self,
            text="Create a new class",
            command=lambda: controller.navigator_push("CreateClassFrame"),
            width=150,
        )
        self.create_class_button.grid(padx=10, pady=5)

    def on_load(self):
        class_names = [x["class_name"] for x in self.controller.user_classes.get()]
        self.class_combobox.configure(values=class_names)

    def on_select(self):
        class_id = None
        selected_class_name = self.class_combobox.get()
        if selected_class_name != "No class selected":
            class_id = self.controller.get_class_id_from_name(selected_class_name)
        self.controller.get_frame("ManageClassFrame").class_id = class_id
        self.controller.get_frame("ManageClassFrame").tabview.on_load()


class ManageClassTabview(AppTabviewABC):
    """
    Class management frame. Contains a tabview with tabs:
    - Overview: ManageClassOverviewFrame
    - View Assignments: TeacherAssignmentsViewFrame
    - Add Assignment: AddAssignmentFrame
    """

    def __init__(self, parent: ctk.CTkFrame, controller: "App"):
        super().__init__(parent, controller)
        overview_tab = self.add("Overview")
        view_assignments_tab = self.add("View Assignments")
        add_assignments_tab = self.add("Add Assignment")

        placeholder_msg = "No class selected."
        self.placeholder_labels = [
            ctk.CTkLabel(overview_tab, text=placeholder_msg),
            ctk.CTkLabel(view_assignments_tab, text=placeholder_msg),
            ctk.CTkLabel(add_assignments_tab, text=placeholder_msg),
        ]

        self.overview_frame = ManageClassOverviewFrame(overview_tab, controller)
        self.view_assignment_frame = TeacherAssignmentsViewFrame(
            view_assignments_tab, controller
        )
        self.add_assignment_frame = AddAssignmentFrame(add_assignments_tab, controller)

    def on_load(self):
        self.overview_frame.on_load()
        self.view_assignment_frame.on_load()

        for label in self.placeholder_labels:
            label.grid_forget()

        self.overview_frame.grid_forget()
        self.view_assignment_frame.grid_forget()
        self.add_assignment_frame.grid_forget()

        if self.controller.get_frame("ManageClassFrame").class_id is None:
            for label in self.placeholder_labels:
                label.grid()
            return

        self.overview_frame.grid(sticky="nsew")
        self.view_assignment_frame.grid(sticky="nsew")
        self.add_assignment_frame.grid(sticky="nsew")


class ManageClassFrame(AppFrameABC):

    def __init__(self, parent: ctk.CTkFrame, controller: "App"):
        super().__init__(parent, controller, None)
        self.grid_columnconfigure(0, weight=0)
        self.grid_columnconfigure(1, weight=1)
        self.grid_rowconfigure(0, weight=1)
        self.sidebar = ManageClassSidebar(self, controller)
        self.sidebar.grid(row=0, column=0, padx=10, pady=10, sticky="nsw")
        self.tabview = ManageClassTabview(self, controller)
        self.tabview.grid(row=0, column=1, padx=10, pady=10, sticky="nsew")

        self.class_id: int | None = None

    def on_load(self):
        self.sidebar.on_load()
        self.tabview.on_load()
