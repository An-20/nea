"""Main entry point for Calculus Learning Platform."""

import os
import sys
import argparse

import matplotlib.figure
import customtkinter as ctk

# add code directory to path
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from clp.ui import App


def main():
    # parse command line arguments, if any
    parser = argparse.ArgumentParser(description="Calculus Learning Platform CLI")
    parser.add_argument(
        "-d",
        "--debug",
        action="store_true",
        help="Enable debug mode for testing.",
    )
    args = parser.parse_args()

    # set default matplotlib font for maths expressions
    matplotlib.rcParams["mathtext.fontset"] = "stix"
    matplotlib.rcParams["font.family"] = "STIXGeneral"
    matplotlib.use("TkAgg")

    # set customtkinter appearance mode and theme
    ctk.set_appearance_mode("light")
    ctk.set_default_color_theme("../assets/default_theme.json")

    app = App(args.debug)
    ctk.set_widget_scaling(1.5)
    app.geometry("1800x900")
    app.mainloop()


if __name__ == "__main__":
    main()
