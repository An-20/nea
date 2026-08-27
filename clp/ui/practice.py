import typing
import customtkinter as ctk

if typing.TYPE_CHECKING:
    from ui_app import App

from clp.cas import LatexFormatter, MathsParser
from clp.skill import QuestionResolver, SKILLS
from clp.ui.ui_common import AppFrameABC
from clp.ui.ui_common_frames import LatexCanvasFrame, SkillSelectionFrame


class PracticeFrame(AppFrameABC):
    """
    Main frame for practising calculus skills. Question resolution and processing is
    handled by QuestionResolver, which is set before each practice session with the
    set_resolver() method.
    """

    def __init__(self, parent: ctk.CTkFrame, controller: "App"):
        super().__init__(parent, controller, "Practice")

        self.progress_bar = ctk.CTkProgressBar(self, orientation="horizontal")
        self.progress_bar.grid()
        self.progress_label = ctk.CTkLabel(self, text="")
        self.progress_label.grid(pady=(0, 5))
        self.progress_bar.set(0)

        self.question_canvas = LatexCanvasFrame(
            self, "Question:", figure_size=(10, 1.6), figure_origin=(0.0, 0.8)
        )
        self.question_canvas.grid()

        self.text_entry = ctk.CTkEntry(
            self, width=250, placeholder_text="Enter your answer here!"
        )
        self.text_entry.grid(pady=10)
        self.text_entry.bind("<KeyRelease>", self._preview)

        self.answer_canvas = LatexCanvasFrame(
            self, "Answer:", figure_size=(10, 1.2), figure_origin=(0.0, 0.5)
        )
        self.answer_canvas.grid()
        self.info_label = ctk.CTkLabel(self, text="")
        self.info_label.grid(pady=(0, 5))

        self.hint_button = ctk.CTkButton(self, text="Hint", command=self._hint)
        self.hint_button.grid(pady=5)
        self.action_button = ctk.CTkButton(self, text="Check", command=self._action)
        self.action_button.grid(pady=5)

        self.status_label = ctk.CTkLabel(self, text="")
        self.status_label.grid()

        self.user_answer = None
        self.correct = False
        self.complete = False

        self.resolver = QuestionResolver(self.controller.api_handler, SKILLS, 100000)
        self.bind("<Tab>", self._next)

    def set_resolver(self, resolver: QuestionResolver):
        self.resolver = resolver

    def begin_session(self):
        self.status_label.configure(text="")
        self._next()
        self._update_progress_bar()

    def _update_progress_bar(self):
        progress_float, progress_str = self.resolver.get_completion()
        self.progress_bar.set(progress_float)
        self.progress_label.configure(text=progress_str)

    def _preview(self, _event):
        if not self.correct:
            # when user begins typing a new answer after getting
            # an attempt incorrect, clear the status label.
            self.status_label.configure(text="")

        input_str = self.text_entry.get()
        try:
            parser = MathsParser.from_str(input_str)
            expr = parser.parse()
            self.user_answer = expr
            previewed = LatexFormatter.format(expr, reorder=False)

            self.answer_canvas.draw(f"${previewed}$")
            self.info_label.configure(text="")
        except Exception as e:
            self.info_label.configure(text=str(e))
            return

    def _hint(self):
        hint_str = self.resolver.get_hint()
        question_str = self.resolver.current_question().question_latex
        formatted = f"${question_str}$\nHint: {hint_str}"
        self.question_canvas.set_origin((0.0, 0.2))
        self.question_canvas.draw(formatted)

    def _action(self):
        if self.complete:
            self.controller.navigator_push("HomeFrame", "HomeFrame")
        elif not self.correct:
            self._check()
        else:
            self._next()

    def _check(self):
        if self.user_answer is None:
            self.status_label.configure(text="No answer.")
            return

        is_correct, msg = self.resolver.check_answer(self.user_answer)
        self.status_label.configure(
            text=("Correct" if is_correct else "Incorrect") + f" ({msg})"
        )
        self._update_progress_bar()
        if is_correct:
            self.correct = True
            self.action_button.configure(text="Next")

        if self.resolver.get_completion()[0] == 1:
            # assignment complete
            self.action_button.configure(text="Finish")
            self.complete = True

    def _next(self):
        question = self.resolver.next_question()
        self.question_canvas.set_origin((0.0, 0.5))
        self.question_canvas.draw(f"${question.question_latex}$")
        self.question_canvas.set_label_text(f"Question (level {question.skill_level}):")

        # clear text entry and reset focus
        self.text_entry.delete(0, "end")
        self.text_entry._activate_placeholder()
        self.text_entry.master.focus()

        # reset answer, labels, and buttons
        self.answer_canvas.clear()
        self.info_label.configure(text="")
        self.action_button.configure(text="Check")
        self.status_label.configure(text="")

        self.user_answer = None
        self.correct = False
        self.complete = False
        self._update_progress_bar()

    def on_load(self):
        self._next()


class PracticeSetupFrame(AppFrameABC):
    """
    Frame for configuring practice session information in Practice Mode, including
    number of questions, and skills to test.
    """

    def __init__(self, parent: ctk.CTkFrame, controller: "App"):
        super().__init__(parent, controller, "My Practice")

        self.num_q_label, self.num_q_entry = self._make_label_and_entry(
            "Number of questions:"
        )
        self.skills_label, self.skills_combobox = self._make_label_and_combobox(
            "Select skills to test:",
            ["Custom", "All differentiation", "All integration", "All"],
        )
        self.skills_combobox.configure(command=lambda _: self.update_skills())

        self.skill_selection = SkillSelectionFrame(self)
        self.skill_selection.grid(sticky="ns", pady=5)
        self.practise_button = ctk.CTkButton(
            self, text="Practise", command=self.on_practise
        )
        self.practise_button.grid(pady=5)

        self.status_label = ctk.CTkLabel(self, text="")
        self.status_label.grid(pady=5)

    def update_skills(self):
        skill_set = self.skills_combobox.get()
        if skill_set == "All differentiation":
            f = lambda x: x.__name__.startswith("Diff")
        elif skill_set == "All integration":
            f = lambda x: x.__name__.startswith("Int")
        elif skill_set == "All":
            f = lambda x: True
        else:
            f = lambda x: False
        self.skill_selection.select_where(f)

    def on_practise(self):
        self.status_label.configure(text="")
        validate_message = self._validate()
        if validate_message:
            self.status_label.configure(text=validate_message)
            return
        skills = self.skill_selection.get_selected_skills()
        resolver = QuestionResolver(
            self.controller.api_handler, skills, int(self.num_q_entry.get())
        )
        self.controller.get_frame("PracticeFrame").set_resolver(resolver)
        self.controller.get_frame("PracticeFrame").begin_session()
        self.controller.navigator_push("PracticeFrame")

    def _validate(self):
        numq = self.num_q_entry.get()
        if not numq.isdigit() or int(numq) not in range(2, 32):
            return "Number of questions must be an integer between 2 and 32."
        skills = self.skill_selection.get_selected_skills()
        if not skills:
            return "Must select one or more skills to practice."
        return None

    def on_load(self):
        pass
