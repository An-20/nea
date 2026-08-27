from __future__ import annotations

from api_types import (
    UserDict,
    ClassDict,
    AssignmentDict,
    ClassAssignmentSummaryDict,
    AssignmentCompletionDict,
    AssignmentWithCompletionDict,
    AssignmentAnalyticsDict,
    AttemptWithQuestionDict,
    LeaderboardItemDict,
    UserAnalyticsDict,
)


def get_user(cursor, user_id: int) -> UserDict:
    """
    For a given user_id, returns a UserDict of the user's information.
    """
    query = """
    SELECT Firstname, Lastname, Username, IsTeacher
    FROM User
    WHERE User.UserID = %s
    """
    cursor.execute(query, (user_id,))
    result = cursor.fetchone()
    return {
        "user_id": user_id,
        "firstname": result[0],
        "lastname": result[1],
        "username": result[2],
        "is_teacher": result[3],
    }


def get_user_analytics(cursor, user_id: int) -> UserAnalyticsDict:
    """
    For a given user_id, returns a UserAnalyticsDict of the user's analytics.
    """
    query = f"""
    SELECT SkillName, IsCorrect, COUNT(*) AS NumQuestions
    FROM Attempt, Question
    WHERE Attempt.QuestionID = Question.QuestionID
    AND UserID = %s
    GROUP BY SkillName, IsCorrect
    """
    cursor.execute(query, (user_id,))
    by_skill_name = cursor.fetchall()

    query = f"""
    SELECT SkillLevel, IsCorrect, COUNT(*) AS NumQuestions
    FROM Attempt, Question
    WHERE Attempt.QuestionID = Question.QuestionID
    AND UserID = %s
    GROUP BY SkillLevel, IsCorrect
    """
    cursor.execute(query, (user_id,))
    by_skill_level = cursor.fetchall()

    query = f"""
    SELECT DATE_FORMAT(AttemptDatetime, '%%Y-%%m-%%d') as AttemptDate, COUNT(*)
    FROM Attempt
    WHERE UserID = %s
    GROUP BY AttemptDate
    """
    cursor.execute(query, (user_id,))
    by_date = cursor.fetchall()

    return {
        "by_skill_name": by_skill_name,
        "by_skill_level": by_skill_level,
        "by_date": by_date,
    }


def get_user_assignments(cursor, user_id: int) -> list[AssignmentWithCompletionDict]:
    """
    For a given user_id, returns a list of AssignmentWithCompletionDict of assignments
    for that user.
    """
    query = f"""
    SELECT Assignment.AssignmentID, ClassID, AssignmentName, DueDatetime, NumQuestions, 
    QuestionSet, CorrectAttempts, IncorrectAttempts, IsComplete, CompleteDatetime
    FROM Assignment, UserAndAssignment
    WHERE Assignment.AssignmentID = UserAndAssignment.AssignmentID
    AND UserID = %s
    """
    cursor.execute(query, (user_id,))
    results = cursor.fetchall()

    def result_to_dict(x: tuple) -> AssignmentWithCompletionDict:
        assignment_dict: AssignmentDict = {
            "assignment_id": x[0],
            "class_id": x[1],
            "assignment_name": x[2],
            "due_datetime_iso": x[3].isoformat(),
            "num_questions": x[4],
            "question_set": x[5],
        }
        completion_dict: AssignmentCompletionDict = {
            "user_id": user_id,
            "assignment_id": x[0],
            "correct_attempts": x[6],
            "incorrect_attempts": x[7],
            "is_complete": x[8],
            "complete_datetime_iso": x[9].isoformat() if x[9] is not None else "",
        }
        return {"assignment": assignment_dict, "completion": completion_dict}

    return list(map(result_to_dict, results))


def get_user_classes(cursor, user_id: int) -> list[ClassDict]:
    """
    For a given user_id, returns a list of ClassDict of classes the user has joined.
    """
    query = """
    SELECT Class.ClassID, ClassName, ClassCode
    FROM Class, UserAndClass
    WHERE Class.ClassID = UserAndClass.ClassID AND UserID = %s
    """
    cursor.execute(query, (user_id,))
    results = cursor.fetchall()
    return [{"class_id": x[0], "class_name": x[1], "class_code": x[2]} for x in results]


def get_class(cursor, class_id: int) -> ClassDict:
    """
    For a given class_id, returns a ClassDict of that class.
    """
    query = """
    SELECT Class.ClassID, ClassName, ClassCode
    FROM Class, UserAndClass
    WHERE Class.ClassID = %s
    """
    cursor.execute(query, (class_id,))
    result = cursor.fetchone()
    return {"class_id": result[0], "class_name": result[1], "class_code": result[2]}


def add_user_to_class(cursor, user_id: int, class_id: int):
    """
    Adds a given user with user_id to the class with class_id.
    """
    query = """INSERT INTO UserAndClass(UserID, ClassID) VALUES(%s, %s)"""
    cursor.execute(query, (user_id, class_id))


def get_class_assignments(cursor, class_id: int) -> list[ClassAssignmentSummaryDict]:
    """
    For a given class_id, returns a list of ClassAssignmentSummaryDict
    for assignments set to that class and their completion status.
    """
    query = """
    SELECT Assignment.AssignmentID, ClassID, AssignmentName, DueDatetime, NumQuestions, 
    QuestionSet, SUM(IsComplete) AS NumComplete, COUNT(*) AS NumTotal
    FROM Assignment, UserAndAssignment
    WHERE Assignment.AssignmentID = UserAndAssignment.AssignmentID
    AND ClassID = %s
    GROUP BY Assignment.AssignmentID
    """
    cursor.execute(query, (class_id,))
    results = cursor.fetchall()
    return [
        {
            "assignment": {
                "assignment_id": x[0],
                "class_id": x[1],
                "assignment_name": x[2],
                "due_datetime_iso": x[3].isoformat(),
                "num_questions": x[4],
                "question_set": x[5],
            },
            "num_complete": int(x[6]),  # SUM() returns a string to python
            "num_total": x[7],
        }
        for x in results
    ]


def get_class_users(cursor, class_id: int) -> list[UserDict]:
    """
    For a given class_id, returns a list of UserDict of users in that class.
    Returns teachers then students, ordered by firstname, then lastname.
    """
    query = """
    SELECT User.UserID, Firstname, Lastname, Username, IsTeacher
    FROM User, UserAndClass
    WHERE User.UserID = UserAndClass.UserID AND ClassID = %s
    ORDER BY IsTeacher DESC, Firstname ASC, Lastname ASC
    """
    cursor.execute(query, (class_id,))
    results = cursor.fetchall()
    return [
        {
            "user_id": x[0],
            "firstname": x[1],
            "lastname": x[2],
            "username": x[3],
            "is_teacher": x[4],
        }
        for x in results
    ]


def add_user_and_assignment(cursor, user_id: int, assignment_id: int):
    """
    Adds a given assignment with assignment_id to the user with user_id.
    """
    query = """
    INSERT INTO UserAndAssignment(UserID, AssignmentID, CorrectAttempts, 
      IncorrectAttempts, IsComplete) 
    VALUES(%s, %s, 0, 0, false)
    """
    cursor.execute(query, (user_id, assignment_id))


def get_assignment_analytics(cursor, assignment_id: int) -> AssignmentAnalyticsDict:
    """
    For a given assignment_id, returns a AssignmentAnalyticsDict
    for that assignment's analytics, broken down by skill.
    """
    query = """
    SELECT SUM(IsCorrect), COUNT(*), AVG(SkillLevel), AVG(ElapsedTimeSeconds)
    FROM Attempt, Question
    WHERE Attempt.QuestionID = Question.QuestionID
    AND Attempt.AssignmentID = %s
    """
    cursor.execute(query, (assignment_id,))
    all_skills = cursor.fetchone()
    # could return None if no students have attempted the assignment
    if not all_skills:
        all_skills = (0, 0, 0.0, 0.0)

    query = """
    SELECT SkillName, SUM(IsCorrect), COUNT(*), AVG(SkillLevel), AVG(ElapsedTimeSeconds)
    FROM Attempt, Question
    WHERE Attempt.QuestionID = Question.QuestionID
    AND Attempt.AssignmentID = %s
    GROUP BY SkillName
    """
    cursor.execute(query, (assignment_id,))
    by_skill_name = cursor.fetchall()
    # noinspection PyTypeChecker
    # MySQL SUM and AVG return string values to Python, so cast is needed
    return {
        "by_skill_name": [
            (x[0], int(x[1]), x[2], float(x[3]), float(x[4])) for x in by_skill_name
        ],
        "all_skills": (
            int(all_skills[0]),
            int(all_skills[1]),
            float(all_skills[2]),
            float(all_skills[3]),
        ),
    }


def get_assignment_completions(
    cursor, assignment_id: int
) -> list[AssignmentCompletionDict]:
    """
    For a given assignment_id, returns a list of AssignmentCompletionDict
    of assignment details for each user with that assignment.
    """
    query = """
    SELECT UserID, CorrectAttempts, IncorrectAttempts, IsComplete, CompleteDatetime
    FROM UserAndAssignment
    WHERE AssignmentID = %s
    """
    cursor.execute(query, (assignment_id,))
    results = cursor.fetchall()
    return [
        {
            "user_id": x[0],
            "assignment_id": assignment_id,
            "correct_attempts": x[1],
            "incorrect_attempts": x[2],
            "is_complete": x[3],
            "complete_datetime_iso": x[4],
        }
        for x in results
    ]


def get_user_attempts(
    cursor,
    user_id: int,
    assignment_id: int | None,
    skill_name: str | None,
    limit: int = 100,
    offset: int = 0,
) -> list[AttemptWithQuestionDict]:
    """
    For a given user_id, returns a list of AttemptWithQuestionDict of their attempts
    at questions, filtering by assignment_id or skill_name if provided
    (both can optionally be None).

    By default, this function only returns the most recent 100 attempts (limiting
    to the limit parameter). This behaviour can be controlled with limit and offset:
    - limit (int) is the number of records to return
    - offset (int) is the number of records to skip

    This function is the only one to offer limits and offsets, because attempts are
    the most frequently generated item of data in the whole application.
    """
    if not 1 <= limit <= 1000:
        raise ValueError("Internal error: limit must be integer between 1 and 1000")
    if offset < 0:
        raise ValueError("Internal error: offset must be non-negative integer")

    parameters = []

    if assignment_id is None:
        opt_assignment_condition = ""
    else:
        opt_assignment_condition = f"AND AssignmentID = %s"
        parameters.append(assignment_id)

    if skill_name is None:
        opt_skill_name_condition = ""
    else:
        opt_skill_name_condition = f"AND SkillName = %s"
        parameters.append(skill_name)

    query = f"""
    SELECT AttemptID, AssignmentID, AttemptDatetime, SkillName, SkillLevel, 
      QuestionStr, TrueAnswer, UserAnswer, IsCorrect, Feedback, HintsUsed, 
      ElapsedTimeSeconds
    FROM Attempt, Question
    WHERE UserID = %s
    AND Attempt.QuestionID = Question.QuestionID 
    {opt_assignment_condition}
    {opt_skill_name_condition}
    ORDER BY AttemptDatetime DESC
    LIMIT %s OFFSET %s
    """
    cursor.execute(query, (user_id, *parameters, limit, offset))
    results = cursor.fetchall()

    def result_to_dict(x: tuple) -> AttemptWithQuestionDict:
        return {
            "attempt_id": x[0],
            "user_id": user_id,
            "assignment_id": x[1],
            "attempt_datetime_iso": x[2].isoformat(),
            "question_skill_name": x[3],
            "question_skill_level": x[4],
            "question_str": x[5],
            "question_true_answer": x[6],
            "user_answer": x[7],
            "is_correct": x[8],
            "feedback": x[9],
            "hints_used": x[10],
            "elapsed_time_seconds": x[11],
        }

    return list(map(result_to_dict, results))


def create_question_if_not_exists(
    cursor,
    skill_name: str,
    skill_level: int,
    question_str: str,
    true_answer: str,
) -> int:
    """
    For a given question, returns a QuestionID, either finding the QuestionID
    of the existing question, or inserting a new question.
    """

    params = (skill_name, skill_level, question_str, true_answer)
    query = """
    SELECT QuestionID
    FROM Question
    WHERE SkillName = %s AND SkillLevel = %s
    AND QuestionStr = %s AND TrueAnswer = %s
    """
    cursor.execute(query, params)
    result = cursor.fetchone()
    if result:
        return result[0]

    query = """
    INSERT INTO Question(SkillName, SkillLevel, QuestionStr, TrueAnswer)
    VALUES(%s, %s, %s, %s)
    """
    cursor.execute(query, params)
    question_id = cursor.lastrowid
    return question_id


def create_attempt(
    cursor,
    user_id: int,
    assignment_id: int,
    question_skill_name: str,
    question_skill_level: int,
    question_str: str,
    question_true_answer: str,
    user_answer: str,
    is_correct: bool,
    feedback: str,
    hints_used: str,
    elapsed_time_seconds: int,
) -> None:
    """
    Creates a new attempt with the given parameters.
    """
    question_id = create_question_if_not_exists(
        cursor,
        question_skill_name,
        question_skill_level,
        question_str,
        question_true_answer,
    )

    query = """
    INSERT INTO Attempt(
        UserID, QuestionID, AssignmentID, AttemptDatetime,
        UserAnswer, IsCorrect, Feedback, HintsUsed, ElapsedTimeSeconds
    )
    VALUES (%s, %s, %s, now(), %s, %s, %s, %s, %s)
    """
    cursor.execute(
        query,
        (
            user_id,
            question_id,
            assignment_id,
            user_answer,
            is_correct,
            feedback,
            hints_used,
            elapsed_time_seconds,
        ),
    )


def update_completion(
    cursor,
    user_id: int,
    assignment_id: int,
    is_correct: bool,
) -> AssignmentCompletionDict:
    """
    Updates an assignment completion (a UserAndAssignment entry) if necessary, and
    returns the updated AssignmentCompletionDict.
    """
    if is_correct:
        query = """
        UPDATE UserAndAssignment SET CorrectAttempts = CorrectAttempts + 1
        WHERE UserID = %s and AssignmentID = %s
        """
    else:
        query = """
        UPDATE UserAndAssignment SET IncorrectAttempts = IncorrectAttempts + 1
        WHERE UserID = %s and AssignmentID = %s
        """
    cursor.execute(query, (user_id, assignment_id))

    # check if assignment is complete
    query = """
    UPDATE UserAndAssignment
    SET CompleteDatetime = now(), IsComplete = true
    WHERE UserID = %s AND AssignmentID = %s
    AND CorrectAttempts >= (
        SELECT NumQuestions FROM Assignment WHERE AssignmentID = %s
    )
    """
    cursor.execute(query, (user_id, assignment_id, assignment_id))

    query = """
    SELECT AssignmentID, CorrectAttempts, IncorrectAttempts, IsComplete, 
      CompleteDatetime
    FROM UserAndAssignment
    WHERE UserID = %s and AssignmentID = %s
    """
    cursor.execute(query, (user_id, assignment_id))
    result = cursor.fetchone()
    return {
        "user_id": user_id,
        "assignment_id": result[0],
        "correct_attempts": result[1],
        "incorrect_attempts": result[2],
        "is_complete": result[3],
        "complete_datetime_iso": result[4].isoformat() if result[4] is not None else "",
    }


def get_leaderboard(
    cursor, class_id: int | None, skill_names: list[str] | None
) -> list[LeaderboardItemDict]:
    """
    Returns a list of LeaderboardItemDict for a leaderboard with the given class_id and
    skill_names, with leaderboard position in ascending order (i.e. first place at
    results[0]).
    - If class_id is None, then a global leaderboard is returned, else only users in the
    class will be considered.
    - If skill_names is None, then a leaderboard with all skills is returned, else if it
    is a list of strings, then only correct answers to questions from those skills will
    be considered.
    """
    parameters = []
    if skill_names is None:
        opt_question_table = ""
        opt_question_condition = ""
        opt_skill_condition = ""
    else:
        opt_question_table = ", Question"
        opt_question_condition = "AND Attempt.QuestionID = Question.QuestionID"
        parameters.extend(skill_names)
        skills_parameters = ", ".join("%s" for _ in skill_names)
        opt_skill_condition = f"AND Question.SkillName IN ({skills_parameters})"

    if class_id is None:
        query = f"""
        SELECT User.UserID, Username, Firstname, Lastname, COUNT(*) AS NumQuestions
        FROM User, Attempt {opt_question_table}
        WHERE Attempt.UserID = User.UserID
        AND IsCorrect = true
        {opt_question_condition}
        {opt_skill_condition}
        GROUP BY UserID
        ORDER BY NumQuestions DESC
        """
    else:
        query = f"""
        SELECT User.UserID, Username, Firstname, Lastname, COUNT(*) AS NumQuestions
        FROM User, Attempt, UserAndClass {opt_question_table}
        WHERE Attempt.UserID = User.UserID
        AND UserAndClass.UserID = User.UserID
        AND IsCorrect = true
        {opt_question_condition}
        {opt_skill_condition}
        AND ClassID = %s
        GROUP BY UserID
        ORDER BY NumQuestions DESC
        """
        parameters.append(str(class_id))

    cursor.execute(query, tuple(parameters))
    results = cursor.fetchall()
    return [
        {
            "user_id": x[0],
            "username": x[1],
            "user_firstname": x[2],
            "user_lastname": x[3],
            "count": x[4],
        }
        for x in results
    ]
