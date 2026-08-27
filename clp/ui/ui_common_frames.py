from __future__ import annotations

import typing

import customtkinter as ctk
import matplotlib
import matplotlib.figure
import matplotlib.pyplot as plt
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg

from clp.skill import SKILLS, SkillABC
from clp.ui.ui_utils import pretty_print_skill_name


class LatexCanvasFrame(ctk.CTkFrame):
    """Frame for displaying LaTeX-formatted strings using matplotlib."""

    def __init__(
        self,
        parent: ctk.CTkFrame,
        label_text: str,
        figure_size: tuple[float, float] = (10, 1.5),
        figure_origin: tuple[float, float] = (0.0, 0.6),
    ):
        super().__init__(parent)
        self.columnconfigure(0, weight=1)
        self.configure(fg_color="#eee7dd")
        self.figure_origin: tuple[float, float] = figure_origin

        self.label = ctk.CTkLabel(self, text=label_text)
        self.label.grid(pady=0)
        self.__figure = matplotlib.figure.Figure(figsize=figure_size, dpi=100)
        self.__figure.patch.set_facecolor("#eee7dd")
        self.__canvas = FigureCanvasTkAgg(self.__figure, master=self.label)
        self.__canvas.get_tk_widget().grid(pady=0)
        self.__canvas._tkcanvas.grid(pady=0)
        self.__axes: plt.Axes | None = None

        self.draw("$\\quad$")

    def set_label_text(self, label_text: str) -> None:
        self.label.configure(text=label_text)

    def set_origin(self, figure_origin: tuple[float, float]) -> None:
        self.figure_origin = figure_origin

    def draw(self, latex_str: str) -> None:
        if self.__axes:
            self.__axes.remove()

        lines = latex_str.strip().splitlines()
        reformatted = "\n".join(f"  {x}" for x in lines)

        self.__axes = self.__figure.add_subplot(111)
        self.__axes.set_facecolor("#eee7dd")
        self.__axes.get_xaxis().set_visible(False)
        self.__axes.get_yaxis().set_visible(False)
        self.__axes.clear()
        self.__axes.text(
            self.figure_origin[0], self.figure_origin[1], reformatted, fontsize=25
        )
        self.__canvas.draw()

    def clear(self) -> None:
        if self.__axes:
            self.__axes.clear()
        self.__canvas.draw()


class GraphFrame(ctk.CTkFrame):
    """Frame for displaying graphs using matplotlib."""

    def __init__(self, parent):
        super().__init__(parent)
        self.__figure = matplotlib.figure.Figure(figsize=(8, 5), dpi=100)
        self.__figure.set_facecolor("#eee7dd")
        self.__axes = self.__figure.add_subplot()
        self.__axes.set_facecolor("#eee7dd")
        canvas = FigureCanvasTkAgg(self.__figure, master=self)
        canvas.draw()
        canvas.get_tk_widget().grid()

    def plot_stacked_hbar(self, data: list[tuple[str, int, int]], title: str) -> None:
        self.__figure.clear()
        self.__axes = self.__figure.add_subplot()
        self.__axes.set_facecolor("#eee7dd")
        self.__axes.set_xlabel(title, fontfamily="sans-serif", fontsize=12)

        labels = [x[0] for x in data]
        max_val = max(x[1] + x[2] for x in data) if data else 0

        self.__axes.set_xlim(0, max_val)
        rects = self.__axes.barh(
            labels,
            [x[1] for x in data],
            height=0.5,
            color="#ffb48a",
            label="Correct",
        )
        self.__axes.bar_label(
            rects,
            label_type="center",
            color="black",
            fmt=lambda x: f"{round(x)}" if x else "",
            fontfamily="sans-serif",
        )
        rects = self.__axes.barh(
            labels,
            [x[2] for x in data],
            left=[x[1] for x in data],
            height=0.5,
            color="#7b4843",
            label="Incorrect",
        )
        self.__axes.bar_label(
            rects,
            label_type="center",
            color="white",
            fmt=lambda x: f"{round(x)}" if x else "",
            fontfamily="sans-serif",
        )
        legend = self.__axes.legend(ncols=2, loc="lower left", bbox_to_anchor=(0, 1))
        plt.setp(legend.texts, family="sans-serif")
        for tick in self.__axes.get_yticklabels():
            tick.set_fontfamily("sans-serif")
        self.__axes.set_xticks([])
        self.__figure.tight_layout()


class ItemListFrame(ctk.CTkScrollableFrame):
    """
    Frame for displaying a list of items, instantiated dynamically according to some
    underlying data.
    """

    def __init__(
        self,
        parent,
        controller,
        item_widget_class,
        placeholder_text: str | None = None,
    ):
        """
        A class for a list of items
        """
        super().__init__(parent)
        self.controller = controller
        self.grid_columnconfigure(0, weight=1)
        self.grid_rowconfigure(0, weight=1)
        self.configure(fg_color="#eee7dd", border_color="#cbb5ac", border_width=1)

        # https://github.com/TomSchimansky/CustomTkinter/issues/2542
        # temp fix, bug is fixed in latest commits on upstream repo but
        # not yet updated in latest release
        scrollbar = self._scrollbar
        padding = self.cget("border_width") * 2
        ctk.CTkScrollbar.grid_configure(scrollbar, padx=padding)

        self.__items: list = []
        self.__data: list = []
        self.__item_widget_class = item_widget_class
        self.__placeholder_text: str | None = placeholder_text

        self.placeholder_label = ctk.CTkLabel(
            self, text=placeholder_text if placeholder_text else ""
        )
        self.draw()

    def update_data(self, data: list) -> None:
        if data and self.__data == data:
            return
        self.__data = data
        self.draw()

    def update_placeholder_text(self, placeholder_text: str) -> None:
        self.__placeholder_text = placeholder_text
        self.placeholder_label.configure(text=placeholder_text)

    def draw(self) -> None:
        for item in self.__items:
            item.grid_forget()
        self.placeholder_label.grid_forget()
        self.grid_columnconfigure(0, weight=1)
        self.__items = []
        if self.__placeholder_text and not self.__data:
            self.placeholder_label.grid(pady=5)
        for datum in self.__data:
            item = self.__item_widget_class(self, self.controller, datum)
            item.grid(pady=5)
            self.__items.append(item)


class SkillSelectionFrame(ctk.CTkScrollableFrame):
    """Frame for selecting skills to practise or set in assignment."""

    def __init__(self, parent):
        super().__init__(parent)
        self.grid_columnconfigure(0, weight=1)
        self.selected_label = ctk.CTkLabel(self, width=150)
        self.selected_label.grid(pady=(5, 0))
        self.unselected_label = ctk.CTkLabel(self, width=150)
        self.unselected_label.grid(pady=(5, 0))
        self.__selected_buttons = []
        self.__unselected_buttons = []

        for skill in SKILLS:
            button = ctk.CTkButton(
                self,
                text=f"{pretty_print_skill_name(skill.__name__)}",
                width=250,
            )
            button.configure(command=lambda b=button: self.toggle_select(b))
            button.skill = skill
            self.__unselected_buttons.append(button)
        self.draw()

    def draw(self) -> None:
        for b in self.__selected_buttons + self.__unselected_buttons:
            b.grid_forget()
        self.selected_label.grid_forget()
        self.unselected_label.grid_forget()

        if self.__selected_buttons:
            self.selected_label.configure(text="Selected skills:")
        else:
            self.selected_label.configure(text="Selected skills:\nNone selected.")
        self.selected_label.grid()
        for b in self.__selected_buttons:
            b.grid(pady=5)

        if self.__unselected_buttons:
            self.unselected_label.configure(text="Unselected skills:")
        else:
            self.unselected_label.configure(text="Unselected skills:\nNone unselected.")
        self.unselected_label.grid(pady=(5, 0))
        for b in self.__unselected_buttons:
            b.grid(pady=5)

    def select_where(self, f) -> None:
        new_selected = []
        new_unselected = []
        for b in self.__selected_buttons + self.__unselected_buttons:
            if f(b.skill):
                new_selected.append(b)
            else:
                new_unselected.append(b)
        self.__selected_buttons = new_selected
        self.__unselected_buttons = new_unselected
        self.draw()

    def toggle_select(self, button) -> None:
        if button in self.__selected_buttons:
            self.__selected_buttons.remove(button)
            self.__unselected_buttons.append(button)
        else:
            self.__unselected_buttons.remove(button)
            self.__selected_buttons.append(button)
        self.draw()

    def get_selected_skills(self) -> list[typing.Type[SkillABC]]:
        return [x.skill for x in self.__selected_buttons]
