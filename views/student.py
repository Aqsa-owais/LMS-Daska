"""Student dashboard: courses, lessons, assignments/submissions, grades, attendance, announcements."""

import pandas as pd
import streamlit as st

from lib import common, storage


def render(user: dict):
    st.subheader(f"Student dashboard — {user['full_name']}")

    courses = common.student_courses(user["id"])
    if not courses:
        st.info("You are not enrolled in any courses yet. Ask your teacher to enroll you.")
        return

    tabs = st.tabs(["My Courses", "Assignments", "Grades", "Attendance", "Announcements"])

    with tabs[0]:
        _courses(courses)
    with tabs[1]:
        _assignments(user, courses)
    with tabs[2]:
        _grades(user, courses)
    with tabs[3]:
        _attendance(user)
    with tabs[4]:
        _announcements(courses)


def _courses(courses):
    for course in courses:
        with st.expander(f"{course['title']} — taught by {common.user_name(course['teacher_id'])}"):
            st.caption(course.get("description") or "")
            lessons = storage.find("lessons", course_id=course["id"])
            if not lessons:
                st.caption("No lessons posted yet.")
            for lesson in lessons:
                st.markdown(f"**{lesson['title']}**")
                st.write(lesson.get("content") or "")
                st.divider()


def _assignments(user, courses):
    course = st.selectbox("Course", courses, format_func=lambda c: c["title"], key="s_asg_course")
    assignments = storage.find("assignments", course_id=course["id"])
    if not assignments:
        st.caption("No assignments yet.")
        return

    for a in assignments:
        with st.expander(f"{a['title']} — due {a['due_date']} ({a['max_points']} pts)"):
            st.write(a.get("description") or "")
            sub = storage.find_one("submissions", assignment_id=a["id"], student_id=user["id"])
            if sub:
                st.success("Submitted")
                st.write(sub.get("content") or "")
                if sub.get("grade") is not None:
                    st.info(f"Grade: {sub['grade']} / {a['max_points']}")
                    if sub.get("feedback"):
                        st.caption(f"Feedback: {sub['feedback']}")
            with st.form(f"submit_{a['id']}", clear_on_submit=False):
                content = st.text_area(
                    "Your submission", value=sub.get("content", "") if sub else "", key=f"sc_{a['id']}"
                )
                if st.form_submit_button("Submit / Update"):
                    if sub:
                        storage.update("submissions", sub["id"], {"content": content})
                    else:
                        storage.insert(
                            "submissions",
                            {"assignment_id": a["id"], "student_id": user["id"], "content": content},
                        )
                    st.success("Submission saved.")
                    st.rerun()


def _grades(user, courses):
    rows = []
    for course in courses:
        for a in storage.find("assignments", course_id=course["id"]):
            sub = storage.find_one("submissions", assignment_id=a["id"], student_id=user["id"])
            rows.append(
                {
                    "Course": course["title"],
                    "Assignment": a["title"],
                    "Grade": sub["grade"] if sub and sub.get("grade") is not None else "—",
                    "Max": a["max_points"],
                }
            )
    if rows:
        st.dataframe(pd.DataFrame(rows), use_container_width=True, hide_index=True)
    else:
        st.caption("No assignments to grade yet.")


def _attendance(user):
    records = storage.find("attendance", student_id=user["id"])
    if not records:
        st.caption("No attendance records yet.")
        return
    df = pd.DataFrame(
        [
            {"Course": common.course_name(r["course_id"]), "Date": r["date"], "Status": r["status"]}
            for r in records
        ]
    )
    st.dataframe(df, use_container_width=True, hide_index=True)


def _announcements(courses):
    course_ids = {c["id"] for c in courses}
    anns = [a for a in storage.read("announcements") if a["course_id"] in course_ids]
    anns.sort(key=lambda a: a.get("created_at", ""), reverse=True)
    if not anns:
        st.caption("No announcements.")
    for a in anns:
        st.markdown(f"**{a['title']}** · {common.course_name(a['course_id'])} · {a.get('created_at', '')}")
        st.write(a.get("body") or "")
        st.divider()
