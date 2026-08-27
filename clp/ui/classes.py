import typing

import customtkinter as ctk

if typing.TYPE_CHECKING:
    from ui_app import App

from clp.ui.ui_common import AppFrameABC
from clp.ui.ui_common_frames import ItemListFrame
from clp.ui.ui_common_items import ClassItem


class CreateClassFrame(AppFrameABC):
    """Frame for teachers to create new classes."""

    def __init__(self, parent: ctk.CTkFrame, controller: "App"):
        super().__init__(parent, controller, "Create Class")
        self.class_name_label, self.class_name_entry = self._make_label_and_entry(
            "Class name:"
        )
        self.help_label = ctk.CTkLabel(
            self, text="You can add other teachers to this class later."
        )
        self.help_label.grid()
        self.create_button = ctk.CTkButton(
            self, text="Create Class", command=self.on_create
        )
        self.create_button.grid()
        self.status_label = ctk.CTkLabel(self, text="")
        self.status_label.grid()

    def _validate(self):
        if out := self._validate_name("Class name", self.class_name_entry.get()):
            return out
        return None

    def on_create(self):
        validate_message = self._validate()
        if validate_message:
            self.status_label.configure(text=validate_message)
            return
        is_success, message = self.controller.api_handler.classes_post(
            self.class_name_entry.get()
        )
        self.status_label.configure(text=message)

    def on_load(self):
        self.class_name_entry.delete(0, ctk.END)
        self.status_label.configure(text="")
        self.class_name_entry.focus()


class ClassesViewFrame(AppFrameABC):
    """Frame for users to view their classes and join new classes."""

    def __init__(self, parent: ctk.CTkFrame, controller: "App"):
        super().__init__(parent, controller, "My Classes")
        self.class_code_label, self.class_code_entry = self._make_label_and_entry(
            "Class code:"
        )
        self.class_list_label = ctk.CTkLabel(self, text="Joined classes:")
        self.join_button = ctk.CTkButton(self, text="Join class", command=self.on_join)
        self.join_button.grid(pady=5)
        self.status_label = ctk.CTkLabel(self, text="")
        self.status_label.grid(pady=5)
        self.class_items = ItemListFrame(
            self,
            controller,
            ClassItem,
            placeholder_text="You have no classes.",
        )
        self.class_list_label.grid(pady=5)
        self.class_items.grid(sticky="nsew", padx=400)

    def _validate(self):
        class_code = self.class_code_entry.get()
        if len(class_code) != 8 or not class_code.isdigit():
            return "Class code must be an 8-digit number."
        return None

    def on_join(self):
        validate_message = self._validate()
        if validate_message:
            self.status_label.configure(text=validate_message)
            return
        is_success, message = self.controller.api_handler.classes_by_code_post(
            self.class_code_entry.get()
        )
        self.status_label.configure(text=message)
        self.update_class_items()

    def update_class_items(self):
        self.controller.classes_data_student = (
            self.controller.api_handler.users_classes_get()
        )
        self.class_items.update_data(self.controller.classes_data_student)

    def on_load(self):
        self.update_class_items()
        self.class_code_entry.delete(0, ctk.END)
        self.status_label.configure(text="")
