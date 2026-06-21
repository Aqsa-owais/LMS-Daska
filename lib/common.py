"""Shared lookup/helper utilities used across role views."""

from lib import storage


def user_name(user_id: str) -> str:
    user = storage.find_one("users", id=user_id)
    return user["full_name"] if user else "Unknown"


def course_name(course_id: str) -> str:
    course = storage.find_one("courses", id=course_id)
    return course["title"] if course else "Unknown course"


def teacher_courses(teacher_id: str) -> list:
    return storage.find("courses", teacher_id=teacher_id)


def student_courses(student_id: str) -> list:
    """Courses a student is enrolled in."""
    enrollments = storage.find("enrollments", student_id=student_id)
    course_ids = {e["course_id"] for e in enrollments}
    return [c for c in storage.read("courses") if c["id"] in course_ids]


def linked_students(parent_id: str) -> list:
    """Students linked to a parent."""
    links = storage.find("links", parent_id=parent_id)
    student_ids = {l["student_id"] for l in links}
    return [u for u in storage.find("users", role="student") if u["id"] in student_ids]


def students_in_course(course_id: str) -> list:
    enrollments = storage.find("enrollments", course_id=course_id)
    student_ids = {e["student_id"] for e in enrollments}
    return [u for u in storage.find("users", role="student") if u["id"] in student_ids]


def all_students() -> list:
    return storage.find("users", role="student")
