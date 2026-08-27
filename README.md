# Calculus Learning Platform

An AQA A-level computer science non-exam assessment (NEA) project. A calculus learning platform with custom-built maths parser, symbolic simplifier, differentiator, and integrator. CLP is built as a desktop application using Python and customtkinter, with a client-server model.

This project is left here mostly as an archive and is not under active development. This project scored 73/75 marks in the Summer 2026 exam series (AQA 7517 A-level).

## Features

The full exam-board writeup, as submitted [^1], is provided under [writeup.pdf](writeup.pdf), and runs to 369 pages [^2]. The main features include:

- **Computer algebra system**: a custom-built parser, simplifier, differentiator, and integrator that accepts equivalent answers in different but mathematically correct forms
- **Dynamic skill level system**: questions are generated procedurally with varying difficulty levels for a range of calculus topics
- **Teacher tools**: create classes with a join code, assign question sets with due dates, view per-student analytics
- **Student tools**: free-practice mode, assignment tracking, leaderboards
- **Client–server architecture**: desktop GUI on the frontend with a Flask REST API backed by MySQL on the backend.

## Demonstration

Some example screenshots are provided in `/screenshots`, e.g. [screenshot6.png](screenshots/screenshot6.png). Most of them aren't very interesting. The writeup contains more information about the interesting parts of this project. Unfortunately, the testing clips (which run to half an hour) are too large to fit in the margins of this repository.

## Footnotes

[^1]: The only changes from the original submitted version have been minor (i.e. < 5 lines total) modifications to `clp/api/server_side.py` and `clp/api/client_side.py` to switch to environment variables (previously these files used hard-coded DB credentials, etc. lol). Also, the centre number, candidate number, and candidate name have been stripped out.

[^2]: For reference, this project is significantly more complex than (probably?) most other A-level NEA projects; such complexity is not needed to score good marks. Apparently the exam board said as much on moderation.
