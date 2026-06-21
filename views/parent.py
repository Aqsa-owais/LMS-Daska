"""Parent dashboard: link to a child, view their grades, attendance, and announcements."""

import pandas as pd
import streamlit as st

from lib import common, storage


def render(user: dict):
    st.subheader(f"Parent dashboard — {user['full_name']}")

    _link_child(user)

    children = common.linked_students(user["id"])
    if not children:
        st.info("Link a child above to view their progress.")
        return

    child = st.selectbox("Viewing child", children, format_func=lambda c: c["full_name"], key="p_child")

    tabs = st.tabs(["Courses", "Grades", "Attendance", "Announcements"])
    with tabs[0]:
        _courses(child)
    with tabs[1]:
        _grades(child)
    with tabs[2]:
        _attendance(child)
    with tabs[3]:
        _announcements(child)


def _link_child(user):
    with st.expander("Link a child by username"):
        with st.form("link_child", clear_on_submit=True):
            username = st.text_input("Student username")
            if st.form_submit_button("Link"):
                student = storage.find_one("users", username=username.strip().lower(), role="student")
                if not student:
                    st.error("No student found with that username.")
                elif storage.find_one("links", parent_id=user["id"], student_id=student["id"]):
                    st.warning("Already linked.")
                else:
                    storage.insert("links", {"parent_id": user["id"], "student_id": student["id"]})
                    st.success(f"Linked to {student['full_name']}.")
                    st.rerun()


def _courses(child):
    courses = common.student_courses(child["id"])
    if not courses:
        st.caption("Not enrolled in any courses.")
    for c in courses:
        st.markdown(f"**{c['title']}** — {common.user_name(c['teacher_id'])}")
        st.caption(c.get("description") or "")


def _grades(child):
    courses = common.student_courses(child["id"])
    rows = []
    for course in courses:
        for a in storage.find("assignments", course_id=course["id"]):
            sub = storage.find_one("submissions", assignment_id=a["id"], student_id=child["id"])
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
        st.caption("No grades yet.")


def _attendance(child):
    records = storage.find("attendance", student_id=child["id"])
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


def _announcements(child):
    courses = common.student_courses(child["id"])
    course_ids = {c["id"] for c in courses}
    anns = [a for a in storage.read("announcements") if a["course_id"] in course_ids]
    anns.sort(key=lambda a: a.get("created_at", ""), reverse=True)
    if not anns:
        st.caption("No announcements.")
    for a in anns:
        st.markdown(f"**{a['title']}** · {common.course_name(a['course_id'])} · {a.get('created_at', '')}")
        st.write(a.get("body") or "")
        st.divider()
