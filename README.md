# RAG_Chatbot

An AI-powered **Healthcare Retrieval-Augmented Generation (RAG)** document assistant built with Python 3.12, Streamlit, Google Gemini API (`google-genai`), Hugging Face Sentence Transformers (`all-MiniLM-L6-v2`), FAISS CPU, LangChain Text Splitters, PyMuPDF, SQLite, and Pydantic.

> **Educational & Safety Notice:** This project is for educational use with **public or synthetic** healthcare documents only. Do **not** upload real patient records or confidential medical information. Answers are grounded strictly in uploaded PDFs and are **not** a substitute for professional medical advice, diagnosis, or treatment. Text retrieved to answer questions is sent to the Google Gemini API.

## Features

- Multiple PDF upload with page-wise extraction (`PyMuPDF`)
- Empty PDF validation, SHA-256 duplicate detection, and scanned PDF notice (OCR not supported in v1)
- Configurable text chunking (`RecursiveCharacterTextSplitter`, default `800` chars / `150` overlap)
- Local embeddings using `all-MiniLM-L6-v2` (independent of Gemini API)
- Persistent FAISS CPU vector database with top-K retrieval (`4` default), document removal, and index rebuilding
- Grounded answers via Google Gemini API (`google-genai` SDK) with strict context-only system instructions
- Exact source citations (`Source: filename.pdf` / `Page: X`) and expandable retrieved chunk inspection
- SQLite persistence for document metadata, chunks, and chat history
- Error handling for missing/invalid API keys, HTTP 429 quota limits, and network failures (never silently switches to a paid model)
- 6-section Streamlit UI: **Dashboard**, **Upload Documents**, **Chat with Documents**, **Document Library**, **RAG Configuration**, **About Project**

## Architecture

See [docs/architecture.md](docs/architecture.md) for the full architecture diagram and module breakdown.

## Project Structure

```text
healthcare-rag-chatbot/
├── app.py
├── requirements.txt
├── README.md
├── .env
├── .env.example
├── .gitignore
├── config/
│   └── settings.py
├── core/
│   ├── pdf_loader.py
│   ├── text_cleaner.py
│   ├── chunking.py
│   ├── embeddings.py
│   ├── vector_store.py
│   ├── retriever.py
│   ├── gemini_llm.py
│   └── rag_pipeline.py
├── database/
│   └── db_manager.py
├── utils/
│   ├── validators.py
│   └── helpers.py
├── data/
│   ├── uploads/
│   ├── processed/
│   └── vector_store/
├── tests/
│   ├── test_pdf_loader.py
│   ├── test_chunking.py
│   ├── test_embeddings.py
│   ├── test_vector_store.py
│   └── test_rag_pipeline.py
└── docs/
    └── architecture.md
```

## Windows Setup & Execution

1. Open PowerShell inside `healthcare-rag-chatbot`:

```powershell
cd healthcare-rag-chatbot
```

2. Create and activate the virtual environment:

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
```

3. Install dependencies:

```powershell
pip install -r requirements.txt
```

4. Configure your Gemini API key (free tier from https://aistudio.google.com/apikey):

Edit `.env` (never commit `.env` to Git):

```env
GEMINI_API_KEY=your_api_key_here
GEMINI_MODEL=gemini-3.5-flash-lite
```

5. Run the Streamlit application:

```powershell
streamlit run app.py
```

6. Run the automated test suite:

```powershell
pytest -v
```
