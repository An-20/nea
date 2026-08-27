from __future__ import annotations

import abc
import string
import typing

import customtkinter as ctk

if typing.TYPE_CHECKING:
    from ui_app import App


class AppFrameABC(ctk.CTkFrame, abc.ABC):
    """ABC for top-level UI frames (and some subframes)."""

    def __init__(
        self, parent: ctk.CTkFrame | ctk.CTk, controller: "App", title: str | None
    ):
        ctk.CTkFrame.__init__(self, parent, fg_color=("#eee7dd", "#7d5d49"))
        self.controller = controller
        self.grid_columnconfigure(0, weight=1)
        if title:
            self.title_label = ctk.CTkLabel(self, text=title, font=("Roboto", 16))
            self.title_label.grid(pady=(10, 5))

    def _make_label(self, label_text: str, grid: bool = True):
        label = ctk.CTkLabel(self, text=label_text)
        if grid:
            label.grid(padx=5, pady=(5, 0))
        return label

    def _make_label_and_entry(self, label_text: str, grid: bool = True):
        label = self._make_label(label_text, grid)
        entry = ctk.CTkEntry(self, width=200)
        if grid:
            entry.grid(padx=5, pady=5)
        return label, entry

    def _make_label_and_combobox(
        self, label_text: str, combobox_values: list[str], grid: bool = True
    ):
        label = self._make_label(label_text, grid)
        combobox = ctk.CTkComboBox(self, values=combobox_values, width=200)
        combobox.set(combobox_values[0])
        combobox.configure(state="readonly")
        if grid:
            combobox.grid(padx=5, pady=5)
        return label, combobox

    @classmethod
    def _validate_given_name(cls, value_name: str, value: str) -> str | None:
        if out := cls._validate_length(value_name, value):
            return out

        permitted_characters = string.ascii_letters + "- "
        if not all(char in permitted_characters for char in value):
            return f"{value_name} must consist only of letters, spaces, and hyphens."
        return None

    @classmethod
    def _validate_name(cls, value_name: str, value: str) -> str | None:
        if out := cls._validate_length(value_name, value):
            return out

        permitted_characters = string.ascii_letters + string.digits + "- "
        if not all(char in permitted_characters for char in value):
            return (
                f"{value_name} must consist only of letters, numbers, spaces, "
                f"and hyphens."
            )
        return None

    @staticmethod
    def _validate_length(
        value_name: str, value: str, min_length: int = 2, max_length: int = 32
    ) -> str | None:
        if len(value) not in range(min_length, max_length + 1):
            msg = "too long" if len(value) > max_length else "too short"
            return (
                f"{value_name} must be between {min_length} - {max_length} "
                f"characters (value was {msg})."
            )
        return None

    @abc.abstractmethod
    def on_load(self):
        pass


class AppTabviewABC(ctk.CTkTabview, abc.ABC):
    """ABC for tabview with polymorphic functions that provide default styling."""

    def __init__(self, parent: ctk.CTkFrame, controller: "App"):
        super().__init__(parent)
        self.controller = controller
        self.grid_columnconfigure(0, weight=1)
        self.configure(fg_color="#eee7dd", border_width=2)
        self.subframes: list[AppFrameABC] = []

    def add(self, name: str) -> ctk.CTkFrame:
        frame = super().add(name)
        frame.grid_columnconfigure(0, weight=1)
        frame.grid_rowconfigure(0, weight=1)
        return frame

    @abc.abstractmethod
    def on_load(self):
        pass


class AppFilterBarABC(ctk.CTkFrame, abc.ABC):
    """
    ABC for a 'filter bar', a horizontal bar of Comboboxes, that provide combobox
    behaviour (multiple-choice, read-only) and default styling.
    """

    def __init__(self, parent: ctk.CTkFrame, controller: "App"):
        super().__init__(parent)
        self.controller: "App" = controller
        self.grid_rowconfigure(0, weight=1)
        self.__num_filters: int = 0
        self.__command: typing.Callable[[], None] | None = None

    def add(
        self, label_text: str, combobox_values: list[str], width: int = 200
    ) -> tuple[ctk.CTkLabel, ctk.CTkComboBox]:
        label = ctk.CTkLabel(self, text=label_text)
        combobox = ctk.CTkComboBox(self, values=combobox_values, width=width)
        combobox.set(combobox_values[0])
        combobox.configure(state="readonly")
        combobox.configure(command=self.on_select)
        if self.__num_filters == 0:
            label_padx = (5, 5)
        else:
            label_padx = (50, 5)
        label.grid(row=0, column=2 * self.__num_filters, padx=label_padx, pady=5)
        combobox.grid(row=0, column=2 * self.__num_filters + 1, padx=5, pady=5)
        self.__num_filters += 1
        return label, combobox

    @abc.abstractmethod
    def on_load(self):
        pass

    def on_select(self, _):
        if self.__command:
            self.__command()

    def add_command(self, command: typing.Callable[[], None]):
        self.__command = command
