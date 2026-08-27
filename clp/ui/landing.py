import typing
import customtkinter as ctk

if typing.TYPE_CHECKING:
    from ui_app import App

from clp.ui.ui_common import AppFrameABC


class LandingFrame(AppFrameABC):
    """First frame shown when app is initialised."""

    def __init__(self, parent: ctk.CTkFrame, controller: "App"):
        super().__init__(
            parent, controller, "Welcome to CLP (Calculus Learning Platform)."
        )
        self.login_button = ctk.CTkButton(
            self, text="Login", command=lambda: controller.navigator_push("LoginFrame")
        )
        self.login_button.grid(pady=(5, 10))
        self.register_button = ctk.CTkButton(
            self,
            text="Register",
            command=lambda: controller.navigator_push("RegisterFrame"),
        )
        self.register_button.grid(pady=10)

    def on_load(self):
        pass


class RegisterFrame(AppFrameABC):
    """Frame for registering new user accounts."""

    def __init__(self, parent: ctk.CTkFrame, controller: "App"):
        super().__init__(parent, controller, "Register")
        self.firstname_label, self.firstname_entry = self._make_label_and_entry(
            "First name:"
        )
        self.lastname_label, self.lastname_entry = self._make_label_and_entry(
            "Last name:"
        )
        self.username_label, self.username_entry = self._make_label_and_entry(
            "Username:"
        )
        self.password_label, self.password_entry = self._make_label_and_entry(
            "Password:"
        )
        self.account_label, self.account_combobox = self._make_label_and_combobox(
            "Account type:", ["Teacher account", "Student account"]
        )

        self.register_button = ctk.CTkButton(
            self, text="Register", command=self.on_register
        )
        self.register_button.grid(pady=5)

        self.status_label = ctk.CTkLabel(self, text="")
        self.status_label.grid(pady=5)

    def on_register(self):
        validate_message = self._validate()
        if validate_message:
            self.status_label.configure(text=validate_message)
            return
        is_success, message = self.controller.api_handler.users_post(
            self.firstname_entry.get(),
            self.lastname_entry.get(),
            self.username_entry.get(),
            self.password_entry.get(),
            self.account_combobox.get() == "Teacher account",
        )
        self.status_label.configure(text=message)

    def _validate(self):
        if out := self._validate_given_name("First name", self.firstname_entry.get()):
            return out
        if out := self._validate_given_name("Last name", self.lastname_entry.get()):
            return out
        if out := self._validate_name("Username", self.username_entry.get()):
            return out
        if out := self._validate_length(
            "Password", self.password_entry.get(), min_length=8
        ):
            return out
        return None

    def on_load(self):
        self.firstname_entry.delete(0, ctk.END)
        self.lastname_entry.delete(0, ctk.END)
        self.username_entry.delete(0, ctk.END)
        self.password_entry.delete(0, ctk.END)
        self.account_combobox.set("Student account")
        self.status_label.configure(text="")
        self.firstname_entry.focus()


class LoginFrame(AppFrameABC):
    """Frame for logging into existing user accounts."""

    def __init__(self, parent: ctk.CTkFrame, controller: "App"):
        super().__init__(parent, controller, "Login")
        self.username_label, self.username_entry = self._make_label_and_entry(
            "Username:"
        )
        self.password_label, self.password_entry = self._make_label_and_entry(
            "Password:"
        )

        self.login_button = ctk.CTkButton(self, text="Login", command=self.on_login)
        self.login_button.grid(pady=5)

        self.status_label = ctk.CTkLabel(self, text="")
        self.status_label.grid(pady=5)

    def on_login(self):
        is_success, message = self.controller.api_handler.users_login_post(
            self.username_entry.get(), self.password_entry.get()
        )
        self.status_label.configure(text=message)
        if is_success:
            self.controller.navigator_push("HomeFrame", origin="HomeFrame")

    def on_load(self):
        self.username_entry.delete(0, ctk.END)
        self.password_entry.delete(0, ctk.END)
        self.status_label.configure(text="")
        self.username_entry.focus()
