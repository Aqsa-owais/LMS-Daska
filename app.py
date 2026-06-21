"""
Role-based Learning Management System (LMS) built with Streamlit.

Roles: teacher, student, parent.
Storage: JSON files (no external database).
Auth: username + password with PBKDF2 hashing.
"""

import streamlit as st

from lib import auth, storage
from views import parent, student, teacher

st.set_page_config(page_title="LMS", page_icon="🎓", layout="wide")

# Make sure data files exist before anything reads them.
storage.init_storage()

ROLE_LABELS = {"teacher": "Teacher", "student": "Student", "parent": "Parent"}


def login_screen():
    st.title("🎓 Learning Management System")
    st.caption("Sign in or create an account to continue.")

    login_tab, signup_tab = st.tabs(["Sign in", "Create account"])

    with login_tab:
        with st.form("login_form"):
            username = st.text_input("Username")
            password = st.text_input("Password", type="password")
            if st.form_submit_button("Sign in", use_container_width=True):
                user = auth.authenticate(username, password)
                if user:
                    st.session_state.user = auth.public_user(user)
                    st.rerun()
                elif not username.strip():
                    st.error("Please enter your username.")
                elif not auth.user_exists(username):
                    st.error(
                        f"No account found for '{username.strip().lower()}'. "
                        "Create one in the 'Create account' tab first."
                    )
                else:
                    st.error("Wrong password for this username. Please try again.")

    with signup_tab:
        with st.form("signup_form", clear_on_submit=True):
            full_name = st.text_input("Full name")
            new_username = st.text_input("Choose a username")
            new_password = st.text_input("Choose a password", type="password")
            role_label = st.selectbox("I am a", list(ROLE_LABELS.values()))
            if st.form_submit_button("Create account", use_container_width=True):
                role = [k for k, v in ROLE_LABELS.items() if v == role_label][0]
                ok, msg = auth.create_user(new_username, new_password, role, full_name)
                if ok:
                    # Sign the new user straight in so there is no second
                    # chance to mistype the username or password.
                    user = auth.authenticate(new_username, new_password)
                    if user:
                        st.session_state.user = auth.public_user(user)
                        st.rerun()
                    else:
                        st.success(msg)
                else:
                    st.error(msg)


def app_screen():
    user = st.session_state.user

    with st.sidebar:
        st.markdown(f"### {user['full_name']}")
        st.caption(f"Role: {ROLE_LABELS[user['role']]}")
        st.caption(f"@{user['username']}")
        st.divider()
        if st.button("Sign out", use_container_width=True):
            del st.session_state.user
            st.rerun()

    if user["role"] == "teacher":
        teacher.render(user)
    elif user["role"] == "student":
        student.render(user)
    elif user["role"] == "parent":
        parent.render(user)


def main():
    if "user" in st.session_state:
        app_screen()
    else:
        login_screen()


if __name__ == "__main__":
    main()
