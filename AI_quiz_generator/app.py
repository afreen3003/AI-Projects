
"""Streamlit web application for the AI Quiz Generator."""

from __future__ import annotations

import streamlit as st
import html

from utils.gemini_client import GeminiQuizError, generate_quiz
from utils.quiz_utils import VALID_OPTIONS, calculate_quiz_results


# --------------------------------------------------
# PAGE CONFIGURATION
# --------------------------------------------------

st.set_page_config(
    page_title="QuizCraft AI",
    page_icon="🧠",
    layout="wide",
    initial_sidebar_state="expanded"
)


# --------------------------------------------------
# CUSTOM CSS
# --------------------------------------------------

st.markdown(
    """
    <style>
    .main-header {
        padding: 1.5rem;
        border-radius: 14px;
        background: linear-gradient(135deg, #1e3a8a, #2563eb);
        color: white;
        margin-bottom: 1.5rem;
    }

    .main-header h1 {
        color: white;
        font-size: 2rem;
        margin: 0;
    }

    .main-header p {
        color: #dbeafe;
        margin-top: 8px;
    }

    .question-card {
        padding: 15px;
        border-radius: 10px;
        background: #eff6ff;
        border: 1px solid #bfdbfe;
        margin-bottom: 12px;
        color: #1e3a8a;
    }

    .review-card {
        padding: 18px;
        border: 1px solid #e2e8f0;
        border-radius: 12px;
        margin-bottom: 15px;
        background: #ffffff;
        color: #0f172a;
    }

    .result-banner {
        padding: 20px;
        border-radius: 12px;
        background: #eff6ff;
        border: 1px solid #bfdbfe;
        margin-bottom: 20px;
    }

    .result-banner h2 {
        color: #1e3a8a;
    }

    .correct {
        color: #15803d;
        font-weight: bold;
    }

    .incorrect {
        color: #dc2626;
        font-weight: bold;
    }

    .unanswered {
        color: #b45309;
        font-weight: bold;
    }
    </style>
    """,
    unsafe_allow_html=True,
)


# --------------------------------------------------
# SESSION STATE
# --------------------------------------------------

def init_session_state():

    defaults = {
        "view": "home",
        "quiz_id": 0,
        "quiz_data": None,
        "quiz_settings": None,
        "user_answers": {},
        "results": None,
    }

    for key, value in defaults.items():

        if key not in st.session_state:
            st.session_state[key] = value


def reset_to_home():

    st.session_state["view"] = "home"

    st.session_state["quiz_id"] += 1

    st.session_state["quiz_data"] = None
    st.session_state["quiz_settings"] = None
    st.session_state["user_answers"] = {}
    st.session_state["results"] = None


# --------------------------------------------------
# HEADER
# --------------------------------------------------

def render_header():

    st.markdown(
        """
        <div class="main-header">
            <h1>🧠 AI-Powered Smart Quiz Generator</h1>
            <p>
                Create quizzes on any topic with the power
                of Generative AI.
            </p>
        </div>
        """,
        unsafe_allow_html=True,
    )


# --------------------------------------------------
# SIDEBAR
# --------------------------------------------------

def render_sidebar():

    with st.sidebar:

      st.title("🧠 QuizCraft AI")
st.subheader("Create intelligent quizzes with Generative AI")

        st.divider()

        current_view = st.session_state["view"]

        if current_view == "home":
            st.info("Step 1 of 3: Create your quiz")

        elif current_view == "quiz":
            st.info("Step 2 of 3: Answer questions")

        else:
            st.success("Step 3 of 3: View your results")

        settings = st.session_state["quiz_settings"]

        if settings:

            st.divider()


            st.write(f"**Topic:** {settings['topic']}")

            st.write(f"**Difficulty:** {settings['difficulty']}")

            st.write(f"**Questions:** {settings['num_questions']}")

        if current_view != "home":

            st.divider()

            if st.button(
                "➕ Generate New Quiz",
                use_container_width=True,
            ):
                reset_to_home()
                st.rerun()

        st.divider()

        st.subheader("How It Works")

        st.markdown(
            """
            1. Enter any topic.
            2. Select difficulty level.
            3. Choose number of questions.
            4. Generate questions using Gemini AI.
            5. Submit answers and view your score.
            """
        )


# --------------------------------------------------
# HOME PAGE
# --------------------------------------------------

def render_home_page():

    st.subheader("✨ Create a New Quiz")

    st.write(
        "Enter any topic you want to practice. "
        "Gemini AI will automatically generate "
        "multiple-choice questions with explanations."
    )

    with st.form("quiz_setup_form"):

        topic = st.text_input(
            "Enter Quiz Topic",
            placeholder="e.g. Python, Food, Science, History, Technology",
        )

        col1, col2 = st.columns(2)

        with col1:

            difficulty = st.selectbox(
                "Difficulty Level",
                ["Beginner", "Intermediate", "Advanced"],
            )

        with col2:

            num_questions = st.selectbox(
                "Number of Questions",
                [5, 10, 15],
            )

        submitted = st.form_submit_button(
            "🚀 Generate Quiz",
            type="primary",
            use_container_width=True,
        )

    if submitted:

        cleaned_topic = topic.strip()

        if not cleaned_topic:

            st.error("Please enter a topic.")
            return

        with st.spinner(
            f"Generating your {difficulty.lower()} quiz..."
        ):

            try:

                quiz_data = generate_quiz(
                    topic=cleaned_topic,
                    difficulty=difficulty,
                    num_questions=int(num_questions),
                )

            except GeminiQuizError as exc:

                st.error(str(exc))
                return

            except Exception as exc:

                st.error(f"Something went wrong: {exc}")
                return

        if not quiz_data or not quiz_data.get("questions"):

            st.error("No questions were generated. Please try again.")
            return

        st.session_state["quiz_id"] += 1

        st.session_state["quiz_data"] = quiz_data

        st.session_state["quiz_settings"] = {
            "topic": cleaned_topic,
            "difficulty": difficulty,
            "num_questions": len(quiz_data["questions"]),
        }

        st.session_state["user_answers"] = {}

        st.session_state["results"] = None

        st.session_state["view"] = "quiz"

        st.rerun()


# --------------------------------------------------
# QUIZ PAGE
# --------------------------------------------------

def render_quiz_page():

    quiz_data = st.session_state["quiz_data"]

    settings = st.session_state["quiz_settings"]

    questions = quiz_data["questions"]

    total_questions = len(questions)

    quiz_id = st.session_state["quiz_id"]

    st.subheader(f"📝 Quiz: {settings['topic']}")

    st.caption(
        f"Difficulty: {settings['difficulty']} | "
        f"Total Questions: {total_questions}"
    )

    answered_count = sum(
        1
        for idx in range(total_questions)
        if st.session_state.get(
            f"question_radio_{quiz_id}_{idx}"
        ) is not None
    )

    progress = (
        answered_count / total_questions
        if total_questions else 0
    )

    st.progress(
        progress,
        text=f"{answered_count} of {total_questions} questions answered",
    )

    st.divider()

    for idx, q in enumerate(questions):

        question_text = html.escape(str(q["question"]))

        st.markdown(
            f"""
            <div class="question-card">
                <strong>
                    Question {idx + 1} of {total_questions}
                </strong>
                <p>{question_text}</p>
            </div>
            """,
            unsafe_allow_html=True,
        )

        selected_key = st.radio(
            f"Select your answer for Question {idx + 1}",
            options=list(VALID_OPTIONS),
            format_func=lambda opt, opts=q["options"]: (
                f"{opt}. {opts[opt]}"
            ),
            index=None,
            key=f"question_radio_{quiz_id}_{idx}",
            label_visibility="collapsed",
        )

        st.session_state["user_answers"][idx] = selected_key

        st.write("")

    st.divider()

    col1, col2 = st.columns(2)

    with col1:

        if st.button(
            "✅ Submit Quiz",
            type="primary",
            use_container_width=True,
        ):

            results = calculate_quiz_results(
                questions,
                st.session_state["user_answers"],
            )

            st.session_state["results"] = results

            st.session_state["view"] = "results"

            st.rerun()

    with col2:

        if st.button(
            "Cancel Quiz",
            use_container_width=True,
        ):

            reset_to_home()
            st.rerun()


# --------------------------------------------------
# RESULTS PAGE
# --------------------------------------------------

def render_results_page():

    results = st.session_state["results"]

    settings = st.session_state["quiz_settings"]

    correct = results["correct_answers"]

    incorrect = results["incorrect_answers"]

    unanswered = results["unanswered_questions"]

    total = results["total_questions"]

    percentage = results["percentage"]

    pct_display = (
        f"{int(percentage)}%"
        if float(percentage).is_integer()
        else f"{percentage:.1f}%"
    )

    # Score banner

    st.markdown(
        f"""
        <div class="result-banner">
            <h2>🏆 Your Quiz Results</h2>
            <h2>Score: {correct}/{total} | {pct_display}</h2>
            <p>
                <strong>Performance:</strong>
                {html.escape(str(results['performance_message']))}
            </p>
        </div>
        """,
        unsafe_allow_html=True,
    )

    st.subheader(
        f"Results — {settings['topic']} ({settings['difficulty']})"
    )

    # Score metrics

    col1, col2, col3, col4, col5 = st.columns(5)

    col1.metric("Total", total)

    col2.metric("Correct", correct)

    col3.metric("Incorrect", incorrect)

    col4.metric("Unanswered", unanswered)

    col5.metric("Score", pct_display)

    st.progress(
        percentage / 100 if total else 0,
        text=f"Final Score: {pct_display}",
    )

    st.divider()

    st.subheader("📖 Answer Review & Explanations")

    
    for item in results["details"]:

        status = item["status"]

        question = item["question"]
        options = item["options"]

        user_ans = item["user_answer"]
        correct_ans = item["correct_answer"]

        explanation = item["explanation"]

        # Display question status
        if status == "correct":
            st.success(f"✓ Question {item['number']} — Correct")

        elif status == "incorrect":
            st.error(f"✗ Question {item['number']} — Incorrect")

        else:
            st.warning(f"— Question {item['number']} — Unanswered")

        # Display answer review card
        with st.container(border=True):

            st.markdown(f"**Question {item['number']}**")

            st.markdown(f"### {question}")

            st.write("")

            # User answer
            if user_ans in options:
                user_answer = f"{user_ans}. {options[user_ans]}"
            else:
                user_answer = "No answer selected"

            # Correct answer
            correct_answer = (
                f"{correct_ans}. {options[correct_ans]}"
            )

            st.write("**Your Answer:**", user_answer)

            st.write("**Correct Answer:**", correct_answer)

            st.info(
                f"**Explanation:** {explanation}"
            )

        st.write("")

    # Generate New Quiz button
    st.divider()

    if st.button(
        "✨ Generate New Quiz",
        type="primary",
        use_container_width=True,
    ):

        reset_to_home()

        st.rerun()


# --------------------------------------------------
# MAIN APPLICATION
# --------------------------------------------------

def main():

    init_session_state()

    render_header()

    render_sidebar()

    view = st.session_state["view"]

    if view == "home":

        render_home_page()

    elif view == "quiz" and st.session_state["quiz_data"]:

        render_quiz_page()

    elif view == "results" and st.session_state["results"]:

        render_results_page()

    else:

        reset_to_home()
        st.rerun()


if __name__ == "__main__":

    main()
