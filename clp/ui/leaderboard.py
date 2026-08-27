import typing
import customtkinter as ctk

if typing.TYPE_CHECKING:
    from ui_app import App

from clp.ui.ui_common import AppFrameABC, AppFilterBarABC
from clp.ui.ui_common_frames import ItemListFrame
from clp.ui.ui_utils import SKILL_NAMES_PRETTY, skill_pretty_name_to_skill


class LeaderboardFilterBar(AppFilterBarABC):
    """FilterBar for leaderboard that allows users to filter by class and skill."""

    def __init__(self, parent: ctk.CTkFrame, controller: "App"):
        super().__init__(parent, controller)
        self.class_label, self.class_combobox = self.add(
            "Class:", ["Global leaderboard"]
        )
        self.skill_label, self.skill_combobox = self.add(
            "Skill:", ["All skills"] + SKILL_NAMES_PRETTY, width=250
        )

    def on_load(self):
        class_names = [x["class_name"] for x in self.controller.user_classes.get()]
        self.class_combobox.configure(values=["Global leaderboard"] + class_names)


class LeaderboardItem(ctk.CTkFrame):
    """A single item on the leaderboard."""

    def __init__(self, parent: ctk.CTkFrame, controller: "App", datum: dict):
        super().__init__(parent)
        self.controller = controller
        firstname = datum["user_firstname"]
        lastname = datum["user_lastname"]
        num_questions = datum["count"]
        self.grid_columnconfigure(1, weight=1)
        self.place_label = ctk.CTkLabel(
            self,
            text=str(datum["idx"] + 1),
            font=("Roboto", 13),
            fg_color="#ffa58a",
            corner_radius=5,
            width=25,
        )
        self.name_label = ctk.CTkLabel(self, text=f"{firstname} {lastname}", width=200)
        self.num_questions_label = ctk.CTkLabel(self, text=f"{num_questions}", width=25)
        self.place_label.grid(row=0, column=0, padx=10, pady=10)
        self.name_label.grid(row=0, column=1, padx=10, sticky="w")
        self.num_questions_label.grid(row=0, column=2, padx=10)


class LeaderboardFrame(AppFrameABC):
    """
    Leaderboard frame that allows users to view rankings based on number of correct
    question attempts, by class, and by skill.
    """

    def __init__(self, parent: ctk.CTkFrame, controller: "App"):
        super().__init__(parent, controller, "Leaderboards")
        self.grid_columnconfigure(0, weight=1)
        self.grid_rowconfigure(0, weight=0)
        self.grid_rowconfigure(3, weight=1)

        self.filter_bar = LeaderboardFilterBar(self, controller)
        self.filter_bar.add_command(lambda: self.on_select())

        self.leaderboard_label = ctk.CTkLabel(
            self, text="Leaderboard (placement, name, number of questions)"
        )
        self.leaderboard_items = ItemListFrame(
            self,
            controller,
            LeaderboardItem,
            placeholder_text="Empty leaderboard.",
        )
        self.filter_bar.grid()
        self.leaderboard_label.grid(pady=(10, 5))
        self.leaderboard_items.grid(sticky="nsew", padx=20, pady=(0, 20))

    def on_select(self):
        class_id_param = None
        selected_class_name = self.filter_bar.class_combobox.get()
        if selected_class_name != "Global leaderboard":
            class_id_param = self.controller.get_class_id_from_name(selected_class_name)

        skill_param = None
        selected_skill = self.filter_bar.skill_combobox.get()
        if selected_skill != "All skills":
            skill_param = [skill_pretty_name_to_skill(selected_skill)]

        leaderboard_data = self.controller.api_handler.leaderboards_get(
            class_id_param, skill_param
        )
        # add index (user placement on the leaderboard)
        leaderboard_data = [
            {"idx": idx, **val} for idx, val in enumerate(leaderboard_data)
        ]
        self.leaderboard_items.update_data(leaderboard_data)

    def on_load(self):
        self.filter_bar.on_load()
        self.on_select()
