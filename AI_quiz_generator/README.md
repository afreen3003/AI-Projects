# AI Quiz Generator

A beginner-friendly **AI Quiz Generator** built with **Python 3.12**, **Streamlit**, and the official **Google GenAI Python SDK** (Gemini API). Enter any educational topic, choose a difficulty level and number of questions, take the generated multiple-choice quiz, and review your score with detailed explanations.

---

## Features

- **Custom Topic Generation**: Enter any educational subject (e.g., *Python Programming*, *World History*, *Machine Learning*).
- **Difficulty Levels**: Choose between `Beginner`, `Intermediate`, and `Advanced`.
- **Flexible Quiz Length**: Generate `5`, `10`, or `15` unique MCQs.
- **Structured JSON Output**: Prompt-engineered system instructions ensure valid JSON with four options (`A`–`D`), one correct answer, and a simple explanation.
- **Interactive Quiz Interface**: Clean question cards, radio-button options, and a live progress bar.
- **Score Calculation & Results Dashboard**: Displays total questions, correct, incorrect, unanswered count, percentage score, and a performance message.
- **Answer Review**: Shows your selected answer, the correct answer, and a clear explanation for every question.
- **Error Handling**: Gracefully handles missing/invalid API keys, quota limits, network errors, empty input, invalid JSON, missing fields, and duplicate questions.

---

## Technologies Used

- **Python 3.12**
- **Streamlit** (Web UI)
- **Google Gemini API** (`gemini-3.5-flash-lite` by default, free-tier compatible)
- **Official Google GenAI Python SDK** (`google-genai`)
- **python-dotenv** (Environment variable management)

---

## Project Structure

```text
AI_quiz_generator/
│
├── app.py
├── requirements.txt
├── .env
├── .env.example
├── .gitignore
│
├── utils/
│   ├── __init__.py
│   ├── gemini_client.py
│   ├── prompt_template.py
│   └── quiz_utils.py
│
└── README.md
```

---

## Installation Instructions

1. **Navigate to the project directory**:
   ```bash
   cd AI_quiz_generator
   ```

2. **(Optional) Create and activate a virtual environment**:
   ```bash
   python -m venv .venv
   # On Windows PowerShell:
   .venv\Scripts\Activate.ps1
   # On macOS/Linux:
   source .venv/bin/activate
   ```

3. **Install dependencies**:
   ```bash
   pip install -r requirements.txt
   ```

---

## API Key Configuration

1. Go to [Google AI Studio](https://aistudio.google.com/apikey) and create a free **Gemini API key**.
2. Open the `.env` file (or copy `.env.example` to `.env`).
3. Add your API key:
   ```env
   GEMINI_API_KEY=your_actual_gemini_api_key_here
   GEMINI_MODEL=gemini-3.5-flash-lite
   ```

> **Security Note:** Never commit your `.env` file or hardcode your API key in source files. `.env` is already listed in `.gitignore`.

---

## How to Run the Application

Start the Streamlit server:

```bash
streamlit run app.py
```

The application will open automatically in your browser at `http://localhost:8501`.

---

## Project Workflow

```text
User Input (Topic, Difficulty, Count)
        │
        ▼
Prompt Builder (utils/prompt_template.py)
        │
        ▼
Gemini API Call via google-genai SDK (utils/gemini_client.py)
        │
        ▼
JSON Parsing & Validation (utils/quiz_utils.py)
        │
        ▼
Interactive Quiz UI (app.py)
        │
        ▼
Score Calculation & Explanations (utils/quiz_utils.py -> app.py)
```

---

## Example Screenshots

You can add screenshots of your running application here:

- **Homepage (Quiz Setup)**: `![Homepage](screenshots/home.png)`
- **Quiz Interface**: `![Quiz Page](screenshots/quiz.png)`
- **Results & Explanations**: `![Results Page](screenshots/results.png)`

---

## Score Formula

```text
Percentage = (Correct Answers / Total Questions) × 100
```
