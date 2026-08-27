import typing
import customtkinter as ctk

from clp.ui.ui_common import AppFrameABC, AppTabviewABC, AppFilterBarABC
from clp.ui.ui_common_frames import GraphFrame
from clp.ui.ui_common_review import AttemptReviewFrame
from clp.ui.ui_utils import (
    remove_indentation,
    pretty_print_skill_name,
    skill_pretty_name_to_skill,
    SKILL_NAMES_PRETTY,
)

if typing.TYPE_CHECKING:
    from clp.ui.ui_app import App


class AccountDeleteFrame(AppFrameABC):
    """Frame for account deletion."""

    def __init__(self, parent: ctk.CTkFrame, controller: "App"):
        super().__init__(parent, controller, "Delete Account")
        info_label_text = """
        Use this menu to delete your account. Note that all user data, including any 
        assignment submissions and answer history associated with your account, will
        be permanently lost. 
        If you are a teacher, ensure all your classes have at least one other teacher
        member before deleting your account.
        """
        self.info_label = ctk.CTkLabel(self, text=remove_indentation(info_label_text))
        self.info_label.grid()
        self.password_label, self.password_entry = self._make_label_and_entry(
            "Password:"
        )
        self.delete_button = ctk.CTkButton(
            self, text="Delete account", command=self.on_delete
        )
        self.delete_button.grid()
        self.status_label = ctk.CTkLabel(self, text="")
        self.status_label.grid()
        self.return_button = ctk.CTkButton(
            self, text="Return to main menu", command=self.on_return
        )

        self.__deleted: bool = False

    def on_delete(self):
        is_success, message = self.controller.api_handler.users_delete(
            self.password_entry.get()
        )
        self.status_label.configure(text=message)
        if is_success:
            self.__deleted = True
            self.delete_button.grid_forget()
            self.return_button.grid()
            self.controller.navigator_push("AccountDeleteFrame", "AccountDeleteFrame")

    def on_return(self):
        self.controller.navigator_reset("LandingFrame")

    def on_load(self):
        self.password_entry.delete(0, ctk.END)
        self.status_label.configure(text="")
        if self.__deleted:
            self.status_label.configure(text="Successfully deleted account.")


class AccountUpdatePasswordFrame(AppFrameABC):
    """Frame for updating password."""

    def __init__(self, parent: ctk.CTkFrame, controller: "App"):
        super().__init__(parent, controller, "Update Password")
        self.old_password_label, self.old_password_entry = self._make_label_and_entry(
            "Old password:"
        )
        self.new_password_label, self.new_password_entry = self._make_label_and_entry(
            "New password:"
        )
        self.update_button = ctk.CTkButton(
            self, text="Change password", command=self.on_update
        )
        self.update_button.grid()
        self.status_label = ctk.CTkLabel(self, text="")
        self.status_label.grid(pady=5)

    def on_update(self):
        validate_message = self._validate()
        if validate_message:
            self.status_label.configure(text=validate_message)
            return
        is_success, message = self.controller.api_handler.users_password_patch(
            self.old_password_entry.get(),
            self.new_password_entry.get(),
        )
        self.status_label.configure(text=message)

    def _validate(self):
        if out := self._validate_length(
            "New password", self.new_password_entry.get(), min_length=8
        ):
            return out
        return None

    def on_load(self):
        self.status_label.configure(text="")


class AccountSettingsFrame(AppFrameABC):
    """
    Account settings subframe in account frame tabview.
    This subframe allows the user to view their details, logout, change their password,
    and delete their account.
    """

    def __init__(self, parent: ctk.CTkFrame, controller: "App"):
        super().__init__(parent, controller, None)
        self.info_label = ctk.CTkLabel(self, text="")
        self.info_label.grid(pady=5)
        self.logout_button = ctk.CTkButton(self, text="Logout", command=self.on_logout)
        self.logout_button.grid(pady=10)

        button_frames = {
            "Open 'Change Password' menu": "AccountUpdatePasswordFrame",
            "Open 'Delete Account' menu": "AccountDeleteFrame",
        }
        if self.controller.debug:
            button_frames.update({"Open 'DEBUG TESTS' menu": "TestMenuFrame"})

        self.buttons = []
        for frame_name_pretty, frame_name in button_frames.items():
            button = ctk.CTkButton(
                self,
                text=frame_name_pretty,
                command=lambda f=frame_name: controller.navigator_push(f),
                width=250,
            )
            button.grid(pady=10)
            self.buttons.append(button)

    def on_logout(self):
        successful, msg = self.controller.api_handler.users_logout_post()
        if successful:
            self.controller.navigator_reset("LandingFrame")

    def on_load(self):
        info = self.controller.api_handler.users_get()
        info_formatted = f"""
        Account information:
        First name: {info['firstname']}
        Last name: {info['lastname']}
        Username: {info['username']}
        User ID: {info['user_id']}
        Account type: {'Teacher' if info['is_teacher'] else 'Student'} account\n\n
        Use the buttons below to logout or to access the 
        password updating and account deletion menus.
        """
        self.info_label.configure(text=remove_indentation(info_formatted))


class AccountProgressFrame(AppFrameABC):
    """
    Account progress subframe in account frame tabview.
    This subframe allows the user to view their past question analytics, with bar graphs
    showing the number of correct and incorrect question attempts, by skill and by skill
    level.
    """

    def __init__(self, parent: ctk.CTkFrame, controller: "App"):
        super().__init__(parent, controller, None)
        self.grid_columnconfigure(0, weight=1)
        self.grid_columnconfigure(1, weight=1)
        self.grid_rowconfigure(0, weight=1)
        self.graph_by_skill_name = GraphFrame(self)
        self.graph_by_skill_name.grid(row=0, column=0)
        self.graph_by_skill_level = GraphFrame(self)
        self.graph_by_skill_level.grid(row=0, column=1)

    @staticmethod
    def __associate_analytics(data: list[tuple]) -> dict[typing.Any, tuple[int, int]]:
        """
        Associated tuples of (group_by, is_correct, num_attempts) by their common
        group_by elements, returning a dict of {group_by: (num_correct, num_incorrect)}.
        """
        by_data = {}
        for by, is_correct, num in data:
            if by in by_data:
                num_correct, num_incorrect = by_data[by]
            else:
                num_correct, num_incorrect = 0, 0
            if is_correct:
                num_correct = num
            else:
                num_incorrect = num
            by_data[by] = num_correct, num_incorrect
        return by_data

    def on_load(self):
        data = self.controller.api_handler.users_analytics_get()
        by_skill_name = self.__associate_analytics(data["by_skill_name"])
        self.graph_by_skill_name.plot_stacked_hbar(
            [
                (pretty_print_skill_name(k), v[0], v[1])
                for k, v in by_skill_name.items()
            ],
            "Attempt breakdown by skill",
        )
        by_skill_level = self.__associate_analytics(data["by_skill_level"])
        self.graph_by_skill_level.plot_stacked_hbar(
            [(f"Level {k}", v[0], v[1]) for k, v in by_skill_level.items()],
            "Attempt breakdown by skill level",
        )


class AccountHistoryFilterBar(AppFilterBarABC):
    """
    FilterBar for account history subframe, which allows users to filter by assignment
    and by skill.
    """

    def __init__(self, parent: ctk.CTkFrame, controller: "App"):
        super().__init__(parent, controller)
        self.assignment_label, self.assignment_combobox = self.add(
            "Assignment:", ["All assignments"]
        )
        self.skill_label, self.skill_combobox = self.add(
            "Skill:", ["All skills"] + SKILL_NAMES_PRETTY, width=250
        )

    def on_load(self):
        assignment_names = [
            x["assignment"]["assignment_name"]
            for x in self.controller.user_assignments.get()
        ]
        self.assignment_combobox.configure(
            values=["All assignments"] + assignment_names
        )


class AccountHistoryFrame(AppFrameABC):
    """
    Account history subframe in account frame tabview. Allows users to view their past
    question attempt history, and filter by assignment and skill.
    """

    def __init__(self, parent: ctk.CTkFrame, controller: "App"):
        super().__init__(parent, controller, None)
        self.grid_rowconfigure(2, weight=1)
        self.filter_bar = AccountHistoryFilterBar(self, controller)
        self.filter_bar.add_command(lambda: self.on_select())
        self.filter_bar.grid(row=1, pady=5)
        self.review_frame = AttemptReviewFrame(self, controller)
        self.review_frame.grid(row=2)

    def on_load(self):
        self.filter_bar.on_load()
        self.on_select()

    def on_select(self):
        assignment_id_param = None
        selected_assignment_name = self.filter_bar.assignment_combobox.get()
        if selected_assignment_name != "All assignments":
            assignment_id_param = self.controller.get_assignment_id_from_name(
                selected_assignment_name
            )

        skill_param = None
        selected_skill = self.filter_bar.skill_combobox.get()
        if selected_skill != "All skills":
            skill_param = skill_pretty_name_to_skill(selected_skill)

        data = self.controller.api_handler.attempts_get(
            assignment_id=assignment_id_param, skill_name=skill_param
        )
        self.review_frame.update_attempts(data)


class AccountMenuTabview(AppTabviewABC):
    """Tabview for the account frame."""

    def __init__(self, parent: ctk.CTkFrame, controller: "App"):
        super().__init__(parent, controller)
        history_tab = self.add("My History")
        progress_tab = self.add("My Progress")
        settings_tab = self.add("My Settings")
        self.history_frame = AccountHistoryFrame(history_tab, controller)
        self.history_frame.grid(sticky="nsew")
        self.progress_frame = AccountProgressFrame(progress_tab, controller)
        self.progress_frame.grid(sticky="nsew")
        self.settings_frame = AccountSettingsFrame(settings_tab, controller)
        self.settings_frame.grid(sticky="nsew")

    def on_load(self):
        self.history_frame.on_load()
        self.progress_frame.on_load()
        self.settings_frame.on_load()


class AccountFrame(AppFrameABC):
    """
    Account frame. Contains a tabview with tabs:
    - My History: AccountHistoryFrame
    - My Progress: AccountProgressFrame
    - My Settings: AccountSettingsFrame
    """

    def __init__(self, parent, controller):
        super().__init__(parent, controller, None)
        self.grid_rowconfigure(0, weight=1)
        self.tabview = AccountMenuTabview(self, controller)
        self.tabview.grid(padx=10, pady=10, sticky="nsew")

    def on_load(self):
        self.tabview.on_load()
