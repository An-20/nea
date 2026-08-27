from __future__ import annotations

import typing

import customtkinter as ctk

from clp.api import APIHandler, CachedResource, ParameterisedCachedResource, ClassDict

from clp.ui.ui_common import AppFrameABC
from clp.ui.account import AccountFrame, AccountDeleteFrame, AccountUpdatePasswordFrame
from clp.ui.assignment import StudentAssignmentsViewFrame
from clp.ui.assignment_response import AssignmentResponseFrame
from clp.ui.classes import ClassesViewFrame, CreateClassFrame
from clp.ui.home import HomeFrame
from clp.ui.landing import LandingFrame, LoginFrame, RegisterFrame
from clp.ui.leaderboard import LeaderboardFrame
from clp.ui.management import ManageClassFrame
from clp.ui.practice import PracticeFrame, PracticeSetupFrame
from clp.test.test_ui import (
    TestMenuFrame,
    MathsInputTestFrame,
    CASTestFrame,
    SkillTestFrame,
)


DEBUG: bool = True


class TopBar(ctk.CTkFrame):
    """TopBar for UI, consisting of navbar (centred button cluster) and back button."""

    def __init__(self, parent, controller: "App"):
        super().__init__(parent, fg_color="#eee7dd")
        self.controller: App = controller
        self.grid_columnconfigure(index=0, weight=1)

        self.navbar_container = ctk.CTkFrame(self, fg_color="#e1c9b7")
        self.buttons: list[ctk.CTkButton] = []
        self.back_button = ctk.CTkButton(
            self,
            text="Back",
            width=100,
            command=lambda: controller.navigator_pop(),
        )
        self.navbar_placeholder = ctk.CTkLabel(self, text="")
        self.draw()

    def draw(self):
        self.draw_navbar()
        self.draw_back_button()

    def draw_navbar(self):
        self.navbar_placeholder.grid_forget()
        self.navbar_container.grid_forget()
        for x in self.buttons:
            x.grid_forget()

        self.buttons = []
        if not self.controller.api_handler.is_authenticated():
            self.navbar_placeholder.grid(pady=5)
            return

        self.navbar_container.grid()

        # change buttons depending on if the user is teacher or student
        if self.controller.api_handler.is_teacher():
            frames = {
                "Home": "HomeFrame",
                "Practice": "PracticeSetupFrame",
                "Classes": "ClassesViewFrame",
                "Manage": "ManageClassFrame",
                "Account": "AccountFrame",
            }
        else:
            frames = {
                "Home": "HomeFrame",
                "Practice": "PracticeSetupFrame",
                "Assignments": "StudentAssignmentsViewFrame",
                "Classes": "ClassesViewFrame",
                "Account": "AccountFrame",
            }

        for idx, (frame_name, frame) in enumerate(frames.items()):
            # add extra padding if on the ends
            padx_left = 2.5
            padx_right = 2.5
            if idx == 0:
                padx_left += 2.5
            if idx == (len(frames) - 1):
                padx_right += 2.5

            button = ctk.CTkButton(
                self.navbar_container,
                text=frame_name,
                command=lambda f=frame: self.controller.navigator_push(
                    f, origin="HomeFrame"
                ),
                width=100,
            )
            button.grid(row=0, column=idx, pady=5, padx=(padx_left, padx_right))
            self.buttons.append(button)

    def draw_back_button(self):
        self.back_button.place_forget()
        if not self.controller.navigator_at_origin():
            self.back_button.place(x=10, y=5, anchor="nw")


class App(ctk.CTk):
    """
    Main App class. Subclasses ctk.CTk, and is passed as a 'controller' to most app
    frames. Acts as an abstraction layer for the frame-based UI model, handling
    navigation between frames with the navigator_ methods. Also acts as a common point
    of application state, with an APIHandler and cached data.
    """

    def __init__(self, debug: bool = True):
        super().__init__()

        self.debug = debug

        # set window title and icon
        self.wm_title("CLP - Calculus Learning Platform")
        self.wm_iconbitmap("../assets/favicon.ico")

        self.api_handler: APIHandler = APIHandler(debug=debug)

        self.grid_rowconfigure(0, weight=0)
        self.grid_rowconfigure(1, weight=1)
        self.grid_columnconfigure(0, weight=1)

        self.__navigator_stack: list[str] = ["LandingFrame"]
        self.__top_bar = TopBar(self, self)
        self.__top_bar.grid(row=0, pady=(10, 0), sticky="nsew")

        self.__frame_classes: list = [
            LandingFrame,
            PracticeFrame,
            PracticeSetupFrame,
            LoginFrame,
            RegisterFrame,
            AccountFrame,
            AccountDeleteFrame,
            AccountUpdatePasswordFrame,
            ClassesViewFrame,
            CreateClassFrame,
            ManageClassFrame,
            StudentAssignmentsViewFrame,
            LeaderboardFrame,
            AssignmentResponseFrame,
            HomeFrame,
        ]
        if self.debug:
            debug_frames = [
                TestMenuFrame,
                MathsInputTestFrame,
                CASTestFrame,
                SkillTestFrame,
            ]
            self.__frame_classes.extend(debug_frames)

        self.__frames: dict[str, AppFrameABC] = {}
        self.__init_frames()
        self.__show_frame("LandingFrame")

        # cached frequently-accessed application data
        self.user_classes = CachedResource(self.api_handler.users_classes_get)
        self.user_assignments = CachedResource(self.api_handler.users_assignments_get)
        self.teacher_class_users = ParameterisedCachedResource(
            self.api_handler.classes_users_get
        )
        self.teacher_class_assignments = ParameterisedCachedResource(
            self.api_handler.classes_assignments_get
        )

    def __init_frames(self) -> None:
        """Initiates all frames."""
        for frame_class in self.__frame_classes:
            frame = frame_class(self, self)
            self.__frames[frame_class.__name__] = frame
            frame.grid(row=1, column=0, sticky="nsew")
            # when resetting we want LandingFrame on top
            self.__frames["LandingFrame"].tkraise()

    def __show_frame(self, frame_name: str) -> None:
        """Private method to show a frame and call its on_load() method."""
        frame = self.get_frame(frame_name)
        frame.on_load()
        frame.tkraise()

    def get_frame(self, frame_name: str) -> typing.Any:
        """Public method for frames to get and interact with each other."""
        if frame_name not in self.__frames:
            raise ValueError(f"Internal error: frame '{frame_name}' does not exist")
        return self.__frames[frame_name]

    def navigator_redraw(self) -> None:
        self.__top_bar.draw()

    def navigator_at_origin(self) -> bool:
        """Returns a bool indicating if the app navigator stack is of length 1."""
        return len(self.__navigator_stack) <= 1

    def navigator_push(self, frame_name: str, origin: str | None = None) -> None:
        """
        Navigates to the next frame with frame_name, adding it to the navigator stack.
        If origin is not None, the navigator stack will be reset to have origin
        as the bottom frame.
        """
        if frame_name == self.__navigator_stack[-1] and not origin:
            return

        if origin:
            if origin == frame_name:
                self.__navigator_stack = [origin]
            else:
                self.__navigator_stack = [origin, frame_name]
            self.__top_bar.draw_navbar()
        else:
            self.__navigator_stack.append(frame_name)
        self.__top_bar.draw_back_button()
        self.__show_frame(frame_name)

    def navigator_pop(self) -> None:
        """
        Navigates to the previous frame, popping the top frame off the frame stack.
        """
        if len(self.__navigator_stack) <= 1:
            raise ValueError(
                f"Internal error: frame stack must always have at least one frame"
            )
        self.__navigator_stack.pop()
        self.__top_bar.draw_back_button()
        self.__show_frame(self.__navigator_stack[-1])

    def navigator_reset(self, origin: str) -> None:
        """
        Resets all app state and resets navigator stack to just frame_name.
        Used on logout.
        """
        self.__reset()
        self.navigator_push(origin, origin)

    def __reset(self) -> None:
        """Resets all application frames and state e.g. after logout."""
        self.user_classes.invalidate()
        self.user_assignments.invalidate()
        self.teacher_class_users.invalidate_all()
        self.teacher_class_assignments.invalidate_all()
        for frame in self.__frames.values():
            frame.grid_forget()
        self.__frames = {}
        self.__init_frames()

    # Application state accessible by other frames
    def get_class_by_id(self, class_id: int) -> ClassDict:
        for item in self.user_classes.get(allow_cache=True):
            if item["class_id"] == class_id:
                return item
        raise ValueError(f"Could not find class with id '{class_id}'")

    def get_class_id_from_name(self, class_name: str) -> int:
        for item in self.user_classes.get(allow_cache=True):
            if item["class_name"] == class_name:
                return item["class_id"]
        raise ValueError(f"Could not find class with name '{class_name}'")

    def get_assignment_id_from_name(self, assignment_name: str) -> int:
        for item in self.user_assignments.get(allow_cache=True):
            if item["assignment"]["assignment_name"] == assignment_name:
                return item["assignment"]["assignment_id"]
        raise ValueError(f"Could not find assignment with name '{assignment_name}'")
