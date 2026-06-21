"""Teacher dashboard: courses, lessons, assignments, grading, attendance, announcements."""

from datetime import date

import pandas as pd
import streamlit as st

from lib import common, storage


def render(user: dict):
    st.subheader(f"Teacher dashboard — {user['full_name']}")

    tabs = st.tabs(
        ["Courses & Lessons", "Enrollments", "Assignments", "Submissions & Grades", "Attendance", "Announcements"]
    )

    with tabs[0]:
        _courses_and_lessons(user)
    with tabs[1]:
        _enrollments(user)
    with tabs[2]:
        _assignments(user)
    with tabs[3]:
        _submissions_and_grades(user)
    with tabs[4]:
        _attendance(user)
    with tabs[5]:
        _announcements(user)


# --------------------------------------------------------------------------- #
# Courses & lessons
# --------------------------------------------------------------------------- #
def _courses_and_lessons(user):
    st.markdown("### Create a course")
    with st.form("create_course", clear_on_submit=True):
        title = st.text_input("Course title")
        description = st.text_area("Description")
        if st.form_submit_button("Create course") and title.strip():
            storage.insert(
                "courses",
                {"title": title.strip(), "description": description.strip(), "teacher_id": user["id"]},
            )
            st.success(f"Created course '{title}'.")
            st.rerun()

    courses = common.teacher_courses(user["id"])
    if not courses:
        st.info("You have not created any courses yet.")
        return

    st.markdown("### Your courses")
    for course in courses:
        with st.expander(f"{course['title']}", expanded=False):
            st.caption(course.get("description") or "No description.")

            lessons = storage.find("lessons", course_id=course["id"])
            if lessons:
                for lesson in lessons:
                    st.markdown(f"**{lesson['title']}**")
                    st.write(lesson.get("content") or "")
                    if st.button("Delete lesson", key=f"dl_{lesson['id']}"):
                        storage.delete("lessons", lesson["id"])
                        st.rerun()
            else:
                st.caption("No lessons yet.")

            with st.form(f"add_lesson_{course['id']}", clear_on_submit=True):
                lt = st.text_input("Lesson title", key=f"lt_{course['id']}")
                lc = st.text_area("Lesson content", key=f"lc_{course['id']}")
                if st.form_submit_button("Add lesson") and lt.strip():
                    storage.insert(
                        "lessons", {"course_id": course["id"], "title": lt.strip(), "content": lc.strip()}
                    )
                    st.rerun()

            if st.button("Delete course", key=f"dc_{course['id']}"):
                storage.delete("courses", course["id"])
                st.rerun()


# --------------------------------------------------------------------------- #
# Enrollments
# --------------------------------------------------------------------------- #
def _enrollments(user):
    courses = common.teacher_courses(user["id"])
    if not courses:
        st.info("Create a course first.")
        return

    course = st.selectbox("Course", courses, format_func=lambda c: c["title"], key="enr_course")
    students = common.all_students()
    if not students:
        st.info("No students have registered yet.")
        return

    enrolled_ids = {e["student_id"] for e in storage.find("enrollments", course_id=course["id"])}
    available = [s for s in students if s["id"] not in enrolled_ids]

    if available:
        picked = st.multiselect(
            "Enroll students", available, format_func=lambda s: s["full_name"], key="enr_pick"
        )
        if st.button("Enroll selected") and picked:
            for s in picked:
                storage.insert("enrollments", {"course_id": course["id"], "student_id": s["id"]})
            st.success("Enrolled.")
            st.rerun()
    else:
        st.caption("All students are already enrolled in this course.")

    st.markdown("#### Currently enrolled")
    enrolled = common.students_in_course(course["id"])
    if enrolled:
        for s in enrolled:
            cols = st.columns([4, 1])
            cols[0].write(s["full_name"])
            if cols[1].button("Remove", key=f"unenr_{course['id']}_{s['id']}"):
                e = storage.find_one("enrollments", course_id=course["id"], student_id=s["id"])
                if e:
                    storage.delete("enrollments", e["id"])
                st.rerun()
    else:
        st.caption("No students enrolled yet.")


# --------------------------------------------------------------------------- #
# Assignments
# --------------------------------------------------------------------------- #
def _assignments(user):
    courses = common.teacher_courses(user["id"])
    if not courses:
        st.info("Create a course first.")
        return

    course = st.selectbox("Course", courses, format_func=lambda c: c["title"], key="asg_course")
    with st.form(f"add_asg_{course['id']}", clear_on_submit=True):
        title = st.text_input("Assignment title")
        desc = st.text_area("Instructions")
        due = st.date_input("Due date", value=date.today())
        points = st.number_input("Max points", min_value=1, value=100, step=5)
        if st.form_submit_button("Create assignment") and title.strip():
            storage.insert(
                "assignments",
                {
                    "course_id": course["id"],
                    "title": title.strip(),
                    "description": desc.strip(),
                    "due_date": str(due),
                    "max_points": int(points),
                },
            )
            st.success("Assignment created.")
            st.rerun()

    st.markdown("#### Assignments in this course")
    assignments = storage.find("assignments", course_id=course["id"])
    if not assignments:
        st.caption("No assignments yet.")
    for a in assignments:
        cols = st.columns([4, 2, 1])
        cols[0].markdown(f"**{a['title']}** — {a.get('description', '')}")
        cols[1].caption(f"Due {a['due_date']} · {a['max_points']} pts")
        if cols[2].button("Delete", key=f"da_{a['id']}"):
            storage.delete("assignments", a["id"])
            st.rerun()


# --------------------------------------------------------------------------- #
# Submissions & grades
# --------------------------------------------------------------------------- #
def _submissions_and_grades(user):
    courses = common.teacher_courses(user["id"])
    if not courses:
        st.info("Create a course first.")
        return

    course = st.selectbox("Course", courses, format_func=lambda c: c["title"], key="grd_course")
    assignments = storage.find("assignments", course_id=course["id"])
    if not assignments:
        st.info("No assignments in this course yet.")
        return

    assignment = st.selectbox(
        "Assignment", assignments, format_func=lambda a: a["title"], key="grd_asg"
    )

    submissions = storage.find("submissions", assignment_id=assignment["id"])
    if not submissions:
        st.caption("No submissions yet.")
        return

    for sub in submissions:
        with st.expander(f"{common.user_name(sub['student_id'])} — submitted {sub.get('created_at', '')}"):
            st.write(sub.get("content") or "(no text)")
            current = sub.get("grade")
            with st.form(f"grade_{sub['id']}"):
                grade = st.number_input(
                    "Grade",
                    min_value=0,
                    max_value=int(assignment["max_points"]),
                    value=int(current) if current is not None else 0,
                    key=f"g_{sub['id']}",
                )
                feedback = st.text_input("Feedback", value=sub.get("feedback", ""), key=f"f_{sub['id']}")
                if st.form_submit_button("Save grade"):
                    storage.update("submissions", sub["id"], {"grade": int(grade), "feedback": feedback})
                    st.success("Grade saved.")
                    st.rerun()


# --------------------------------------------------------------------------- #
# Attendance
# --------------------------------------------------------------------------- #
def _attendance(user):
    courses = common.teacher_courses(user["id"])
    if not courses:
        st.info("Create a course first.")
        return

    course = st.selectbox("Course", courses, format_func=lambda c: c["title"], key="att_course")
    students = common.students_in_course(course["id"])
    if not students:
        st.info("Enroll students in this course first.")
        return

    day = st.date_input("Date", value=date.today(), key="att_date")
    st.markdown("#### Mark attendance")

    with st.form(f"att_{course['id']}_{day}"):
        statuses = {}
        for s in students:
            existing = storage.find_one(
                "attendance", course_id=course["id"], student_id=s["id"], date=str(day)
            )
            default = existing["status"] if existing else "Present"
            statuses[s["id"]] = st.selectbox(
                s["full_name"],
                ["Present", "Absent", "Late"],
                index=["Present", "Absent", "Late"].index(default),
                key=f"att_{s['id']}_{day}",
            )
        if st.form_submit_button("Save attendance"):
            for sid, status in statuses.items():
                existing = storage.find_one(
                    "attendance", course_id=course["id"], student_id=sid, date=str(day)
                )
                if existing:
                    storage.update("attendance", existing["id"], {"status": status})
                else:
                    storage.insert(
                        "attendance",
                        {"course_id": course["id"], "student_id": sid, "date": str(day), "status": status},
                    )
            st.success("Attendance saved.")

    records = storage.find("attendance", course_id=course["id"])
    if records:
        df = pd.DataFrame(
            [
                {"Student": common.user_name(r["student_id"]), "Date": r["date"], "Status": r["status"]}
                for r in records
            ]
        )
        st.markdown("#### Attendance history")
        st.dataframe(df, use_container_width=True, hide_index=True)


# --------------------------------------------------------------------------- #
# Announcements
# --------------------------------------------------------------------------- #
def _announcements(user):
    courses = common.teacher_courses(user["id"])
    if not courses:
        st.info("Create a course first.")
        return

    course = st.selectbox("Course", courses, format_func=lambda c: c["title"], key="ann_course")
    with st.form(f"ann_{course['id']}", clear_on_submit=True):
        title = st.text_input("Title")
        body = st.text_area("Message")
        if st.form_submit_button("Post announcement") and title.strip():
            storage.insert(
                "announcements",
                {
                    "course_id": course["id"],
                    "title": title.strip(),
                    "body": body.strip(),
                    "author_id": user["id"],
                },
            )
            st.success("Posted.")
            st.rerun()

    st.markdown("#### Posted announcements")
    anns = sorted(
        storage.find("announcements", course_id=course["id"]),
        key=lambda a: a.get("created_at", ""),
        reverse=True,
    )
    for a in anns:
        st.markdown(f"**{a['title']}** · {a.get('created_at', '')}")
        st.write(a.get("body") or "")
        if st.button("Delete", key=f"dann_{a['id']}"):
            storage.delete("announcements", a["id"])
            st.rerun()
        st.divider()
