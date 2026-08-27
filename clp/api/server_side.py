from __future__ import annotations

import os
import typing
import random
import secrets
import traceback

import argon2
import MySQLdb
import flask
from flask import Flask, request, jsonify

from server_side_db import (
    get_user,
    get_user_analytics,
    get_user_assignments,
    get_user_classes,
    get_class,
    add_user_to_class,
    get_class_assignments,
    get_class_users,
    add_user_and_assignment,
    get_assignment_analytics,
    get_assignment_completions,
    get_user_attempts,
    create_attempt,
    update_completion,
    get_leaderboard,
)


app = Flask(__name__)

DB_CONFIG = {
    "host": os.environ["DB_HOST"],
    "user": os.environ["DB_USER"],
    "passwd": os.environ["DB_PASSWORD"],
    "db": os.environ["DB_NAME"],
}


def get_data(description: dict, nullable_keys: list[str] | None = None) -> tuple:
    """
    Gets JSON data from request, according to a set description.
    - description is a dictionary of key-value pairs indicating the type of each
      expected key, e.g. {"auth_token": str, "user_id": int}
    - nullable_keys is a list or None of keys that can be null / None when parsed.

    Returns a tuple of the values from the JSON, in order of declaration in description.

    Raises error if:
    - Request does not have JSON
    - The request JSON is missing a key in the description
    - The request JSON has the wrong value type for a value in the description.
    """
    if nullable_keys is None:
        nullable_keys = []

    data = request.get_json()
    if not data:
        raise ValueError("Could not get JSON from request")
    return_vals = []
    for key, expected_type in description.items():
        if key not in data:
            raise ValueError(f"Missing key '{key}'")
        if not isinstance(data[key], expected_type):
            if data[key] is None and key in nullable_keys:
                pass  # this is fine as it can be None if nullable
            else:
                raise ValueError(
                    f"Expected field '{key}' to be type '{expected_type}', "
                    f"got type '{type(data[key])}'"
                )
        return_vals.append(data[key])

    return tuple(return_vals)


def check_authenticated(cursor) -> int:
    """
    Extracts auth_token from request header and ensures that the user is authenticated.
    Raises error if user is not authenticated, else returns a UserID (int).
    """
    auth_token = request.headers.get("Authorization")
    if not auth_token:
        raise ValueError("No authorization token passed in header")
    if not isinstance(auth_token, str) or not auth_token.strip().startswith("Bearer "):
        raise ValueError("No authorization token passed in header")
    auth_token = auth_token.strip().split(" ")[1].strip()

    query = "SELECT UserID, AuthToken FROM User WHERE AuthToken = %s"
    cursor.execute(query, (auth_token,))
    result = cursor.fetchone()
    if not result:
        raise ValueError("Invalid authorization token")
    return result[0]


def check_authenticated_and_user_id_match(cursor, user_id: int) -> None:
    """
    Checks that the user is authenticated, and that the authentication token
    user_id matches the URL-passed user_id.
    """
    token_user_id = check_authenticated(cursor)
    if user_id != token_user_id:
        raise ValueError("user_id mismatch (access to this resource forbidden)")


def check_account_type(cursor, user_id: int, is_teacher: int) -> bool:
    """
    Checks if a given user_id corresponds to an is_teacher value
    of account_type, returning a bool.
    """
    query = "SELECT UserID, IsTeacher FROM User WHERE UserID = %s"
    cursor.execute(query, (user_id,))
    result = cursor.fetchone()
    if not result:
        return False
    return result[1] == is_teacher


def check_teacher(cursor, user_id: int) -> bool:
    """
    Checks if user_id corresponds to a teacher account, returns a bool.
    """
    return check_account_type(cursor, user_id, 1)


def check_password(cursor, user_id: int, input_password: str) -> bool:
    """
    Checks if a user's password matches the hash in the database.
    """
    query = "SELECT PasswordHash FROM User WHERE UserID = %s"
    cursor.execute(query, (user_id,))
    result = cursor.fetchone()
    if not result:
        return False
    password_hash = result[0]

    hasher = argon2.PasswordHasher()
    try:
        matches = hasher.verify(password_hash, input_password)
        return matches
    except (
        argon2.exceptions.VerifyMismatchError,
        argon2.exceptions.VerificationError,
        argon2.exceptions.InvalidHashError,
        Exception,
    ) as _:
        # according to documentation, argon2.PasswordHasher.verify() should only ever
        # raise one of these three exceptions when verification fails. good practice to
        # catch all exceptions (e.g. in case the exceptions get changed in future
        return False


def handle_client_error(error_str: str) -> tuple[flask.Response, int]:
    """Converts a client error string into a tuple of (Response, response_code)."""
    error_str = f"Client error: {error_str}"
    jsonified = jsonify({"success": False, "error": error_str})
    return jsonified, 400


def handle_internal_error() -> tuple[flask.Response, int]:
    """Converts an internal error into a tuple of (Response, response_code)."""
    error_str = f"Internal error: \nTRACEBACK: {traceback.format_exc()}"
    jsonified = jsonify({"success": False, "error": error_str})
    return jsonified, 500


def execute_with_db_and_cursor(fn: typing.Callable, *args, **kwargs):
    """
    Executes a function, passing a MySQLdb connection and cursor to the database.
    The function should return a tuple of (response_data, response_code).
    """
    db = MySQLdb.connect(**DB_CONFIG)
    cursor = db.cursor()
    try:
        return fn(db, cursor, *args, **kwargs)
    except Exception as _:
        return handle_internal_error()
    finally:
        cursor.close()
        db.close()


def register_user(db, cursor) -> tuple[Flask.response_class, int]:
    username, password, firstname, lastname, is_teacher = get_data(
        {
            "username": str,
            "password": str,
            "firstname": str,
            "lastname": str,
            "is_teacher": bool,
        }
    )

    # check that username is not already in use
    query = "SELECT COUNT(*) FROM User WHERE Username = %s"
    cursor.execute(query, (username,))
    exists = cursor.fetchone()[0] > 0
    if exists:
        return handle_client_error(f"Username '{username}' already in use.")

    # hash password and store it
    hasher = argon2.PasswordHasher()
    password_hash = hasher.hash(password)

    query = """
    INSERT INTO User(
        Username, PasswordHash, Firstname, Lastname, IsTeacher
    ) VALUES (%s, %s, %s, %s, %s)
    """
    cursor.execute(
        query, (username, password_hash, firstname, lastname, int(is_teacher))
    )
    db.commit()
    return jsonify({"success": True}), 200


def login_user(db, cursor) -> tuple[Flask.response_class, int]:
    username, password = get_data({"username": str, "password": str})
    query = "SELECT UserID FROM User WHERE Username = %s"
    cursor.execute(query, (username,))
    result = cursor.fetchone()
    if not result:
        return handle_client_error(f"No user with username '{username}'.")
    user_id = result[0]

    if not check_password(cursor, user_id, password):
        return handle_client_error("Incorrect password.")

    # if token is not unique, then the SQL will error out (because of constraints)
    # and the user can just try to log in again (there are 2^128 tokens; we'll be fine)
    token = secrets.token_hex(32)
    query = "UPDATE User SET AuthToken = %s WHERE UserID = %s"
    cursor.execute(query, (token, user_id))
    db.commit()

    data = {
        "success": True,
        "auth_token": str(token),
        "user": get_user(cursor, user_id),
    }
    return jsonify(data), 200


def logout_user(db, cursor) -> tuple[Flask.response_class, int]:
    user_id = check_authenticated(cursor)
    query = "UPDATE User SET AuthToken = null WHERE UserID = %s"
    cursor.execute(query, (user_id,))
    db.commit()
    return jsonify({"success": True}), 200


def get_user_info(_db, cursor, user_id: int) -> tuple[flask.Response, int]:
    check_authenticated(cursor)
    jsonified = jsonify({"success": True, "user": get_user(cursor, user_id)})
    return jsonified, 200


def delete_user(db, cursor, user_id) -> tuple[Flask.response_class, int]:
    check_authenticated_and_user_id_match(cursor, user_id)
    (password,) = get_data({"password": str})

    if not check_password(cursor, user_id, password):
        return handle_client_error("Incorrect password.")

    if check_teacher(cursor, user_id):
        # if user is a teacher, ensure their classes all have at least one
        # other teacher to prevent classes without teachers
        user_classes = get_user_classes(cursor, user_id)
        for user_class in user_classes:
            query = """
            SELECT COUNT(*)
            FROM User, UserAndClass
            WHERE User.UserID = UserAndClass.UserID
            AND User.IsTeacher
            AND UserAndClass.ClassID = %s
            """
            cursor.execute(query, (user_class["class_id"],))
            num_teachers = cursor.fetchone()[0]
            if num_teachers <= 1:
                msg = (
                    f"Class '{user_class['class_name']}' only has one teacher. "
                    f"This account cannot be deleted without first adding another "
                    f"teacher to that class, to avoid classes without teachers."
                )
                return handle_client_error(msg)

    # delete all user data
    query = "DELETE FROM Attempt WHERE UserId = %s"
    cursor.execute(query, (user_id,))
    query = "DELETE FROM UserAndAssignment WHERE UserId = %s"
    cursor.execute(query, (user_id,))
    query = "DELETE FROM UserAndClass WHERE UserId = %s"
    cursor.execute(query, (user_id,))
    query = "DELETE FROM User WHERE UserId = %s"
    cursor.execute(query, (user_id,))
    db.commit()

    return jsonify({"success": True}), 200


def get_user_analytics_(_db, cursor, user_id: int) -> tuple[Flask.response_class, int]:
    check_authenticated_and_user_id_match(cursor, user_id)
    jsonified = jsonify(
        {"success": True, "analytics": get_user_analytics(cursor, user_id)}
    )
    return jsonified, 200


def get_user_assignments_(
    _db, cursor, user_id: int
) -> tuple[Flask.response_class, int]:
    check_authenticated_and_user_id_match(cursor, user_id)
    user_assignments = get_user_assignments(cursor, user_id)
    return jsonify({"success": True, "assignments": user_assignments}), 200


def get_user_classes_(_db, cursor, user_id: int) -> tuple[Flask.response_class, int]:
    check_authenticated_and_user_id_match(cursor, user_id)
    classes = get_user_classes(cursor, user_id)
    return jsonify({"success": True, "classes": classes}), 200


def update_user_password(db, cursor, user_id: int) -> tuple[Flask.response_class, int]:
    check_authenticated_and_user_id_match(cursor, user_id)
    old_password, new_password = get_data({"old_password": str, "new_password": str})
    if not check_password(cursor, user_id, old_password):
        return handle_client_error("Incorrect password.")

    # hash new password and store it
    hasher = argon2.PasswordHasher()
    password_hash = hasher.hash(new_password)

    query = "UPDATE User SET PasswordHash = %s WHERE UserID = %s"
    cursor.execute(query, (password_hash, user_id))
    db.commit()
    return jsonify({"success": True}), 200


def create_class(db, cursor) -> tuple[Flask.response_class, int]:
    user_id = check_authenticated(cursor)
    is_teacher = check_teacher(cursor, user_id)
    if not is_teacher:
        return handle_client_error("user is not a teacher")

    (class_name,) = get_data({"class_name": str})
    for class_item in get_user_classes(cursor, user_id):
        if class_name == class_item["class_name"]:
            return handle_client_error(
                f"Class with name '{class_name}' already exist for this account."
            )

    # the UNIQUE constraint ensures that the class code is globally unique
    # if it isn't, the SQL query will error out and the user can just try again
    class_code = random.randint(1000_0000, 9999_9999)
    query = "INSERT INTO Class(ClassName, ClassCode) VALUES (%s, %s)"
    cursor.execute(query, (class_name, class_code))
    class_id = cursor.lastrowid
    add_user_to_class(cursor, user_id, class_id)
    db.commit()

    return jsonify({"success": True, "class": get_class(cursor, class_id)}), 200


def join_class(db, cursor) -> tuple[Flask.response_class, int]:
    user_id = check_authenticated(cursor)
    (class_code,) = get_data({"class_code": str})
    query = "SELECT ClassID, ClassCode FROM Class WHERE Class.ClassCode = %s"
    cursor.execute(query, (class_code,))
    result = cursor.fetchone()
    if not result:
        return handle_client_error(f"No class with class code '{class_code}'.")
    class_id = result[0]

    # check that user has not already joined this class
    for class_item in get_user_classes(cursor, user_id):
        if class_id == class_item["class_id"]:
            return handle_client_error(
                f"Already joined class '{class_item['class_name']}'."
            )
    add_user_to_class(cursor, user_id, class_id)
    db.commit()

    return jsonify({"success": True, "class": get_class(cursor, class_id)}), 200


def get_class_assignments_(
    _db, cursor, class_id: int
) -> tuple[Flask.response_class, int]:
    _user_id = check_authenticated(cursor)
    class_assignments = get_class_assignments(cursor, class_id)
    return jsonify({"success": True, "assignments": class_assignments}), 200


def get_class_users_(_db, cursor, class_id: int) -> tuple[Flask.response_class, int]:
    _user_id = check_authenticated(cursor)
    class_users = get_class_users(cursor, class_id)
    return jsonify({"success": True, "users": class_users}), 200


def create_assignment_(db, cursor) -> tuple[Flask.response_class, int]:
    user_id = check_authenticated(cursor)
    is_teacher = check_teacher(cursor, user_id)
    if not is_teacher:
        return handle_client_error("user is not a teacher")

    class_id, assignment_name, due_datetime_iso, num_questions, question_set = get_data(
        {
            "class_id": int,
            "assignment_name": str,
            "due_datetime_iso": str,
            "num_questions": int,
            "question_set": str,
        }
    )
    for assignment_item in get_class_assignments(cursor, class_id):
        assignment_item_name = assignment_item["assignment"]["assignment_name"]
        if assignment_name == assignment_item_name:
            return handle_client_error(
                f"Assignment with name '{assignment_name}' "
                f"already exists for this class."
            )

    # create Assignment
    query = """
    INSERT INTO Assignment(ClassID, AssignmentName, DueDatetime,
      NumQuestions, QuestionSet) 
    VALUES (%s, %s, %s, %s, %s)
    """
    cursor.execute(
        query,
        (
            class_id,
            assignment_name,
            due_datetime_iso,
            num_questions,
            question_set,
        ),
    )
    assignment_id = cursor.lastrowid

    # create UserAndAssignments for each student in the class
    for class_user in get_class_users(cursor, class_id):
        if class_user["is_teacher"]:
            continue
        add_user_and_assignment(cursor, class_user["user_id"], assignment_id)

    db.commit()
    return jsonify({"success": True}), 200


def get_assignment_analytics_(
    _db, cursor, assignment_id: int
) -> tuple[Flask.response_class, int]:
    _user_id = check_authenticated(cursor)
    analytics = get_assignment_analytics(cursor, assignment_id)
    return jsonify({"success": True, "analytics": analytics}), 200


def get_assignment_completions_(
    _db, cursor, assignment_id: int
) -> tuple[Flask.response_class, int]:
    _user_id = check_authenticated(cursor)
    completions = get_assignment_completions(cursor, assignment_id)
    return jsonify({"success": True, "completions": completions}), 200


def get_attempts(_db, cursor) -> tuple[Flask.response_class, int]:
    _user_id = check_authenticated(cursor)
    # here, the user_id being requested can be different from the auth_token's user id
    # e.g. a teacher getting their students' attempts
    user_id_param, assignment_id, skill_name = get_data(
        {"user_id": int, "assignment_id": int, "skill_name": str},
        nullable_keys=["assignment_id", "skill_name"],
    )
    attempts = get_user_attempts(cursor, user_id_param, assignment_id, skill_name)
    return jsonify({"success": True, "attempts": attempts}), 200


def create_attempt_(db, cursor) -> tuple[Flask.response_class, int]:
    user_id = check_authenticated(cursor)
    params: tuple = get_data(
        {
            "assignment_id": int,
            "question_skill_name": str,
            "question_skill_level": int,
            "question_str": str,
            "question_true_answer": str,
            "user_answer": str,
            "is_correct": bool,
            "feedback": str,
            "hints_used": str,
            "elapsed_time_seconds": int,
        },
        nullable_keys=["assignment_id"],
    )
    assignment_id = params[0]
    is_correct = params[6]
    create_attempt(cursor, user_id, *params)

    # if the attempt was part of an assignment, we need to update the assignment
    # completion for the user, and return the updated completion.
    if assignment_id:
        completion = update_completion(cursor, user_id, assignment_id, is_correct)
    else:
        completion = None
    db.commit()
    return jsonify({"success": True, "completion": completion}), 200


def get_leaderboard_(_db, cursor) -> tuple[Flask.response_class, int]:
    _ = check_authenticated(cursor)
    class_id, skills = get_data(
        {"class_id": int, "skills": list}, nullable_keys=["class_id", "skills"]
    )
    if skills and not all(isinstance(x, str) for x in skills):
        raise ValueError("get_leaderboard skills must be a list of strings")
    leaderboard_items = get_leaderboard(cursor, class_id, skills)
    return jsonify({"success": True, "leaderboard": leaderboard_items}), 200


@app.route("/users", methods=["POST"])
def users_post():
    return execute_with_db_and_cursor(register_user)


@app.route("/users/login", methods=["POST"])
def users_login_post():
    return execute_with_db_and_cursor(login_user)


@app.route("/users/logout", methods=["POST"])
def users_logout_post():
    return execute_with_db_and_cursor(logout_user)


@app.route("/users/<int:user_id>", methods=["GET"])
def users_get(user_id):
    return execute_with_db_and_cursor(get_user_info, user_id)


@app.route("/users/<int:user_id>", methods=["DELETE"])
def users_delete(user_id):
    return execute_with_db_and_cursor(delete_user, user_id)


@app.route("/users/<int:user_id>/analytics", methods=["GET"])
def users_analytics_get(user_id):
    return execute_with_db_and_cursor(get_user_analytics_, user_id)


@app.route("/users/<int:user_id>/assignments", methods=["GET"])
def users_assignments_get(user_id):
    return execute_with_db_and_cursor(get_user_assignments_, user_id)


@app.route("/users/<int:user_id>/classes", methods=["GET"])
def users_classes_get(user_id):
    return execute_with_db_and_cursor(get_user_classes_, user_id)


@app.route("/users/<int:user_id>/password", methods=["PATCH"])
def users_password_patch(user_id):
    return execute_with_db_and_cursor(update_user_password, user_id)


@app.route("/classes", methods=["POST"])
def classes_post():
    return execute_with_db_and_cursor(create_class)


@app.route("/classes/by-code", methods=["POST"])
def classes_by_code_post():
    return execute_with_db_and_cursor(join_class)


@app.route("/classes/<int:class_id>/assignments", methods=["GET"])
def classes_assignments_get(class_id: int):
    return execute_with_db_and_cursor(get_class_assignments_, class_id)


@app.route("/classes/<int:class_id>/users", methods=["GET"])
def classes_users_get(class_id: int):
    return execute_with_db_and_cursor(get_class_users_, class_id)


@app.route("/assignments", methods=["POST"])
def assignments_post():
    return execute_with_db_and_cursor(create_assignment_)


@app.route("/assignments/<int:assignment_id>/analytics", methods=["GET"])
def assignments_analytics_get(assignment_id: int):
    return execute_with_db_and_cursor(get_assignment_analytics_, assignment_id)


@app.route("/assignments/<int:assignment_id>/completions", methods=["GET"])
def assignments_completions_get(assignment_id: int):
    return execute_with_db_and_cursor(get_assignment_completions_, assignment_id)


@app.route("/attempts", methods=["GET"])
def attempts_get():
    return execute_with_db_and_cursor(get_attempts)


@app.route("/attempts", methods=["POST"])
def attempts_post():
    return execute_with_db_and_cursor(create_attempt_)


@app.route("/leaderboards", methods=["GET"])
def leaderboards_get():
    return execute_with_db_and_cursor(get_leaderboard_)


if __name__ == "__main__":
    app.run(debug=True)
