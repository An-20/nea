from __future__ import annotations

import os

import requests

from clp.api.api_types import (
    UserDict,
    ClassDict,
    ClassAssignmentSummaryDict,
    AssignmentCompletionDict,
    AssignmentWithCompletionDict,
    AssignmentAnalyticsDict,
    AttemptWithQuestionDict,
    LeaderboardItemDict,
    UserAnalyticsDict,
)


BASE_API_URL: str = os.environ.get("CLP_API_URL", "http://localhost:5000")
BASE_INTERNAL_ERROR_MSG: str = "Internal error occurred - please try again later."


class APIHandler:

    def __init__(self, debug: bool = False) -> None:
        """
        Creates a new APIHandler instance.
        debug: bool is a parameter that controls whether the APIHandler will print
        out error messages. If debug is True, error messages will be printed from
        unsuccessful requests, possibly including server-side error tracebacks.
        """
        self.__auth_token: str | None = None
        # user will be a UserDict if logged in, or None otherwise
        self.__user: UserDict | None = None
        self.__debug: bool = debug

    def is_authenticated(self) -> bool:
        """Returns bool indicating if the user is authenticated."""
        return self.__user is not None

    def is_teacher(self) -> bool:
        """
        Returns bool indicating if the user is a teacher,
        default False if not authenticated.
        """
        if not self.is_authenticated():
            return False
        return self.__user["is_teacher"]

    def user_firstname(self) -> str:
        """
        Returns the user firstname if the user is authenticated,
        else an empty string.
        """
        if self.is_authenticated():
            return self.__user["firstname"]
        return ""

    def __user_id(self) -> int:
        """Gets user_id, raising exception if the user is not authenticated."""
        if not self.is_authenticated():
            raise ValueError(
                "Internal error: attempting authenticated actions when unauthenticated"
            )
        return self.__user["user_id"]

    def __request(
        self, method: str, suffix: str, json_data: dict, authenticate: bool = False
    ) -> dict | None:
        """
        Make an HTTPS request to the API, for the resource at suffix.
        - method is one of "GET", "POST", "PATCH", "DELETE"
        - suffix is the URL suffix after the BASE_API_URL
        - json_data is a dict of data to be passed in the request body as JSON
        - authenticate is a bool indicating whether auth_token should be passed
        in the request body

        If authenticate is True but the API handler has not auth_token, an error is
        raised. This method catches errors raised during the request and parsing
         process, and will:
        - print if an internal error occurred during requesting or parsing.
        - print if an internal error occurred on the server side (if the request is not
          unsuccessful).
        - not print if a client error occurred on the server side.

        This method will return a dict of the parsed JSON response, or None if
        unsuccessful. This method is 'specialised' through the get(), post(), patch(),
        and delete() methods.
        """
        if method not in {"GET", "POST", "PATCH", "DELETE"}:
            raise ValueError(
                "Internal error: method must be 'GET', 'POST', 'PATCH', or 'DELETE'"
            )

        headers = {}
        if authenticate:
            if not self.__auth_token:
                raise ValueError(
                    "Internal error: authenticated actions when unauthenticated"
                )
            headers["Authorization"] = f"Bearer {self.__auth_token}"

        url = f"{BASE_API_URL}{suffix}"
        response = requests.request(method, url, json=json_data, headers=headers)

        try:
            rjson = response.json()
        except Exception as e:
            if self.__debug:
                print(
                    f"Internal error: when {method}ing to '{suffix}' "
                    f"with data '{json_data}': could not parse response, '{e}'"
                )
            return None

        if (
            response.status_code not in {200, 201, 204}
            or "success" not in rjson
            or not rjson["success"]
        ):
            if self.__debug:
                print(
                    f"Internal error: when {method}ing to '{suffix}' "
                    f"with data '{json_data}': Received rjson:\n{rjson}\n"
                )
                # likely a server-side error traceback useful for debugging purposes
                if "error" in rjson:
                    print(f"Error:\n{rjson['error']}\n")

        return rjson

    def __get(
        self, suffix: str, json_data: dict, authenticate: bool = False
    ) -> dict | None:
        return self.__request("GET", suffix, json_data, authenticate)

    def __post(
        self, suffix: str, json_data: dict, authenticate: bool = False
    ) -> dict | None:
        return self.__request("POST", suffix, json_data, authenticate)

    def __patch(
        self, suffix: str, json_data: dict, authenticate: bool = False
    ) -> dict | None:
        return self.__request("PATCH", suffix, json_data, authenticate)

    def __delete(
        self, suffix: str, json_data: dict, authenticate: bool = False
    ) -> dict | None:
        return self.__request("DELETE", suffix, json_data, authenticate)

    @staticmethod
    def __check_error(response_json: dict | None) -> bool:
        """Returns a bool indicating if an error occurred."""
        if (
            not response_json
            or "success" not in response_json
            or not response_json["success"]
        ):
            return True
        return False

    @staticmethod
    def __check_error_hr(response_json: dict | None) -> tuple[bool, str] | None:
        """
        Returns either a:
        - tuple of (bool, str) with a str of a human-readable error message,
          if an error occurred.
        - None if error did not occur.
        """
        if not response_json or "success" not in response_json:
            return False, BASE_INTERNAL_ERROR_MSG
        if not response_json["success"]:
            if response_json["error"].startswith("Internal error:") or response_json[
                "error"
            ].startswith("Client error:"):
                error_str = response_json["error"].split(":", maxsplit=1)[1].strip()
            else:
                error_str = response_json["error"].strip()
            return False, error_str
        return None

    def users_post(
        self,
        firstname: str,
        lastname: str,
        username: str,
        password: str,
        is_teacher: bool,
    ) -> tuple[bool, str]:
        """POSTs to /users, returning a tuple of (success?, message)."""
        rjson = self.__post(
            "/users",
            {
                "firstname": firstname,
                "lastname": lastname,
                "username": username,
                "password": password,
                "is_teacher": is_teacher,
            },
        )
        if out := self.__check_error_hr(rjson):
            return out
        return True, f"Successfully created new account with username '{username}'."

    def users_login_post(self, username: str, password: str) -> tuple[bool, str]:
        """POSTs to /users/login, returning a tuple of (success?, message)."""
        rjson = self.__post(
            "/users/login",
            {
                "username": username,
                "password": password,
            },
        )
        if out := self.__check_error_hr(rjson):
            return out

        # update auth_token and log status
        self.__auth_token = rjson["auth_token"]
        self.__user = rjson["user"]
        if self.__debug:
            print(f"Logged in with auth_token '{self.__auth_token}'")
        return True, f"Successfully logged into account with username '{username}'."

    def users_logout_post(self) -> tuple[bool, str]:
        """POSTs to /users/logout, returning a tuple of (success?, message)."""
        rjson = self.__post("/users/logout", {}, authenticate=True)
        if out := self.__check_error_hr(rjson):
            return out

        # reset auth_token and log status
        self.__auth_token = None
        self.__user = None
        if self.__debug:
            print(f"Logged out with auth_token '{self.__auth_token}'.")
        return True, ""

    def users_get(self) -> UserDict | None:
        """GETs from /users/<user_id>, returning a UserDict or None (upon failure)"""
        rjson = self.__get(
            f"/users/{self.__user_id()}",
            {},
            authenticate=True,
        )
        if self.__check_error(rjson):
            return None
        return rjson["user"]

    def users_delete(
        self,
        password: str,
    ) -> tuple[bool, str]:
        """DELETEs from /users/<user_id>, returning a tuple of (success?, message)."""
        rjson = self.__delete(
            f"/users/{self.__user_id()}", {"password": password}, authenticate=True
        )
        if out := self.__check_error_hr(rjson):
            return out

        # reset auth_token and log status
        self.__auth_token = None
        self.__user = None
        if self.__debug:
            print(f"Deleted account with auth_token '{self.__auth_token}'.")

        return True, f"Successfully deleted account."

    def users_analytics_get(self) -> UserAnalyticsDict | None:
        """
        GETs from /users/<user_id>/analytics,
        returning a UserAnalyticsDict or None (upon failure).
        """
        rjson = self.__get(
            f"/users/{self.__user_id()}/analytics",
            {},
            authenticate=True,
        )
        if self.__check_error(rjson):
            return None
        return rjson["analytics"]

    def users_assignments_get(self) -> list[AssignmentWithCompletionDict] | None:
        """
        GETs from /users/<user_id>/assignments,
        returning a list of AssignmentWithCompletionDict or None (upon failure).
        """
        rjson = self.__get(
            f"/users/{self.__user_id()}/assignments",
            {},
            authenticate=True,
        )
        if self.__check_error(rjson):
            return None
        return rjson["assignments"]

    def users_classes_get(self) -> list[ClassDict] | None:
        """
        GETs from /users/<user_id>/classes,
        returning a list of ClassDict or None (upon failure).
        """
        rjson = self.__get(f"/users/{self.__user_id()}/classes", {}, authenticate=True)
        if self.__check_error(rjson):
            return None
        return rjson["classes"]

    def users_password_patch(
        self,
        old_password: str,
        new_password: str,
    ) -> tuple[bool, str]:
        """
        PATCHs to /users/<user_id>/password, returning a tuple of (success?, message).
        """
        rjson = self.__patch(
            f"/users/{self.__user_id()}/password",
            {"old_password": old_password, "new_password": new_password},
            authenticate=True,
        )
        if out := self.__check_error_hr(rjson):
            return out
        return True, f"Successfully updated password."

    def classes_post(self, class_name: str) -> tuple[bool, str]:
        """POSTSs to /classes, returning a tuple of (success?, message)."""
        rjson = self.__post(
            "/classes",
            {"class_name": class_name},
            authenticate=True,
        )
        if out := self.__check_error_hr(rjson):
            return out
        class_code = rjson["class"]["class_code"]
        return (
            True,
            f"Successfully created new class with name '{class_name}', "
            f"class code {class_code}.",
        )

    def classes_by_code_post(self, class_code: str) -> tuple[bool, str]:
        """POSTSs to /classes/by-code, returning a tuple of (success?, message)."""
        rjson = self.__post(
            "/classes/by-code",
            {"class_code": class_code},
            authenticate=True,
        )
        if out := self.__check_error_hr(rjson):
            return out
        class_name = rjson["class"]["class_name"]
        return True, f"Successfully joined class with class code '{class_name}'."

    def classes_assignments_get(
        self, class_id: int
    ) -> list[ClassAssignmentSummaryDict] | None:
        """
        GETs from /classes/<class_id>/assignments,
        returning a list of ClassAssignmentSummaryDict or None (upon failure).
        """
        rjson = self.__get(
            f"/classes/{class_id}/assignments",
            {},
            authenticate=True,
        )
        if self.__check_error(rjson):
            return None
        return rjson["assignments"]

    def classes_users_get(self, class_id: int) -> list[UserDict] | None:
        """
        GETs from /classes/<class_id>/users,
        returning a list of UserDict or None (upon failure).
        """
        rjson = self.__get(f"/classes/{class_id}/users", {}, authenticate=True)
        if self.__check_error(rjson):
            return None
        return rjson["users"]

    def assignments_post(
        self,
        class_id: int,
        assignment_name: str,
        due_datetime_iso: str,
        num_questions: int,
        question_set: str,
    ) -> tuple[bool, str]:
        """POSTSs to /assignments, returning a tuple of (success?, message)."""
        rjson = self.__post(
            "/assignments",
            {
                "class_id": class_id,
                "assignment_name": assignment_name,
                "due_datetime_iso": due_datetime_iso,
                "num_questions": num_questions,
                "question_set": question_set,
            },
            authenticate=True,
        )
        if out := self.__check_error_hr(rjson):
            return out
        return (
            True,
            f"Successfully created assignment.",
        )

    def assignments_analytics_get(
        self, assignment_id: int
    ) -> AssignmentAnalyticsDict | None:
        """
        GETs from /assignments/<assignment_id>/analytics,
        returning a AssignmentAnalyticsDict or None (upon failure).
        """
        rjson = self.__get(
            f"/assignments/{assignment_id}/analytics",
            {},
            authenticate=True,
        )
        if self.__check_error(rjson):
            return None
        return rjson["analytics"]

    def assignments_completions_get(
        self, assignment_id: int
    ) -> list[AssignmentCompletionDict] | None:
        """
        GETs from /assignments/<assignment_id>/completions,
        returning a list of AssignmentCompletionDict or None (upon failure).
        """
        rjson = self.__get(
            f"/assignments/{assignment_id}/completions",
            {},
            authenticate=True,
        )
        if self.__check_error(rjson):
            return None
        return rjson["completions"]

    def attempts_get(
        self,
        user_id: int | None = None,
        assignment_id: int | None = None,
        skill_name: str | None = None,
    ) -> list[AttemptWithQuestionDict] | None:
        """
        GETs from /attempts, returning a list of AttemptWithQuestionDict
        or None (upon failure).
        """
        if user_id is None:
            user_id = self.__user_id()
        rjson = self.__get(
            "/attempts",
            {
                "user_id": user_id,
                "assignment_id": assignment_id,
                "skill_name": skill_name,
            },
            authenticate=True,
        )
        if self.__check_error(rjson):
            return None
        return rjson["attempts"]

    def attempts_post(
        self,
        assignment_id: int | None,
        question_skill_name: str,
        question_skill_level: int,
        question_str: str,
        question_true_answer: str,
        user_answer: str,
        is_correct: bool,
        feedback: str,
        hints_used: str,
        elapsed_time_seconds: int,
    ) -> AssignmentCompletionDict | None:
        """
        POSTs to /attempts, returning a AssignmentCompletionDict
        or None (upon failure).
        """
        rjson = self.__post(
            "/attempts",
            {
                "assignment_id": assignment_id,
                "question_skill_name": question_skill_name,
                "question_skill_level": question_skill_level,
                "question_str": question_str,
                "question_true_answer": question_true_answer,
                "user_answer": user_answer,
                "is_correct": is_correct,
                "feedback": feedback,
                "hints_used": hints_used,
                "elapsed_time_seconds": elapsed_time_seconds,
            },
            authenticate=True,
        )
        if self.__check_error(rjson):
            return None
        return rjson["completion"]

    def leaderboards_get(
        self, class_id: int | None, skills: list[str] | None
    ) -> list[LeaderboardItemDict] | None:
        """
        GETs from /leaderboards, returning a list of LeaderboardItemDict
        or None (upon failure).
        """
        rjson = self.__get(
            "/leaderboards",
            {"class_id": class_id, "skills": skills},
            authenticate=True,
        )
        if self.__check_error(rjson):
            return None
        return rjson["leaderboard"]
