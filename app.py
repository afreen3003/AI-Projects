"""Streamlit frontend for RAG_Chatbot."""

from __future__ import annotations

import streamlit as st

from config.settings import SYSTEM_INSTRUCTION, get_settings
from core.embeddings import EmbeddingGenerator
from core.gemini_llm import GeminiLLM
from core.rag_pipeline import RAGChatbotPipeline
from core.vector_store import FAISSVectorStore
from database.db_manager import DatabaseManager
from utils.helpers import format_citation_block, format_file_size
from utils.validators import validate_chunk_config

st.set_page_config(
    page_title="RAG_Chatbot",
    page_icon="🏥",
    layout="wide",
    initial_sidebar_state="expanded",
)

# Subtle healthcare-themed styling
st.markdown(
    """
    <style>
    .main-header {
        background: linear-gradient(90deg, #0d6e6e 0%, #14919b 100%);
        color: white;
        padding: 1.2rem 1.5rem;
        border-radius: 10px;
        margin-bottom: 1.2rem;
    }
    .main-header h1 {
        margin: 0;
        font-size: 1.9rem;
        color: white;
    }
    .main-header p {
        margin: 0.25rem 0 0 0;
        opacity: 0.92;
        font-size: 1rem;
    }
    .citation-box {
        background-color: #f0f9fa;
        border-left: 4px solid #0d6e6e;
        padding: 0.65rem 0.9rem;
        border-radius: 6px;
        margin-top: 0.5rem;
        font-size: 0.9rem;
        color: #0b3c49;
        white-space: pre-line;
    }
    .safety-note {
        background-color: #fff8e6;
        border-left: 4px solid #d97706;
        padding: 0.65rem 0.9rem;
        border-radius: 6px;
        font-size: 0.85rem;
        color: #78350f;
        margin-bottom: 1rem;
    }
    </style>
    """,
    unsafe_allow_html=True,
)


@st.cache_resource
def get_embedder(model_name: str, dimension: int) -> EmbeddingGenerator:
    """Cache the local SentenceTransformer wrapper across Streamlit reruns."""
    return EmbeddingGenerator(model_name=model_name, expected_dimension=dimension)


def get_pipeline() -> RAGChatbotPipeline:
    """Initialize or retrieve the session RAG pipeline backed by persisted storage."""
    settings = get_settings()
    if "chunk_size" not in st.session_state:
        st.session_state.chunk_size = settings.chunk_size
    if "chunk_overlap" not in st.session_state:
        st.session_state.chunk_overlap = settings.chunk_overlap
    if "top_k" not in st.session_state:
        st.session_state.top_k = settings.top_k
    if "min_similarity_score" not in st.session_state:
        st.session_state.min_similarity_score = settings.min_similarity_score

    embedder = get_embedder(settings.embedding_model, settings.embedding_dimension)
    db = DatabaseManager(settings.db_path)
    vector_store = FAISSVectorStore(
        index_dir=settings.vector_store_dir,
        dimension=settings.embedding_dimension,
    )
    llm = GeminiLLM(api_key=settings.gemini_api_key, model=settings.gemini_model)

    pipeline = RAGChatbotPipeline(
        settings=settings,
        embedder=embedder,
        vector_store=vector_store,
        db=db,
        llm=llm,
    )
    pipeline.retriever.top_k = st.session_state.top_k
    pipeline.retriever.min_score = st.session_state.min_similarity_score
    return pipeline


def render_header() -> None:
    st.markdown(
        """
        <div class="main-header">
            <h1>🏥 RAG_Chatbot</h1>
            <p>AI-powered healthcare document assistant.</p>
        </div>
        """,
        unsafe_allow_html=True,
    )


def render_safety_banner() -> None:
    st.markdown(
        """
        <div class="safety-note">
            <strong>Educational Notice &amp; Data Privacy:</strong> Answers are generated
            strictly from uploaded documents and are <strong>not</strong> a substitute for
            professional medical advice, diagnosis, or treatment. Text retrieved to answer
            your questions is sent to the Google Gemini API—do not upload confidential
            patient records or sensitive personal medical information.
        </div>
        """,
        unsafe_allow_html=True,
    )


def render_dashboard(pipeline: RAGChatbotPipeline) -> None:
    st.subheader("Dashboard")
    render_safety_banner()

    metrics = pipeline.db.get_dashboard_metrics()
    vs_stats = pipeline.vector_store.get_stats()
    settings = pipeline.settings

    c1, c2, c3 = st.columns(3)
    c1.metric("Uploaded Documents", metrics["documents"])
    c2.metric("Extracted Pages", metrics["extracted_pages"])
    c3.metric("Total Chunks", metrics["total_chunks"])

    c4, c5, c6 = st.columns(3)
    c4.metric("Total Embeddings", vs_stats["total_vectors"])
    c5.metric("FAISS Index Status", vs_stats["status"])
    model_status = (
        f"{settings.gemini_model} (Ready)"
        if settings.is_api_key_configured()
        else f"{settings.gemini_model} (API Key Missing)"
    )
    c6.metric("Gemini Model Status", model_status)

    st.divider()
    st.markdown("### System Summary")
    col_a, col_b = st.columns(2)
    with col_a:
        st.write(f"**Embedding Model:** `{settings.embedding_model}` (local, offline)")
        st.write(f"**Embedding Dimension:** `{settings.embedding_dimension}`")
        st.write(f"**Vector Database:** FAISS CPU (`IndexFlatIP`)")
    with col_b:
        st.write(f"**Gemini API Key:** `{settings.masked_api_key_status()}`")
        st.write(f"**Chunk Size / Overlap:** `{st.session_state.chunk_size}` / `{st.session_state.chunk_overlap}` chars")
        st.write(f"**Retrieval Top-K:** `{st.session_state.top_k}`")

    if not settings.is_api_key_configured():
        st.warning(
            "GEMINI_API_KEY is not configured yet. Add your Google AI Studio key "
            "to `.env` before asking questions in Chat with Documents."
        )


def render_upload(pipeline: RAGChatbotPipeline) -> None:
    st.subheader("Upload Documents")
    render_safety_banner()

    st.info(
        "Upload one or more text-based healthcare PDFs (public or synthetic documents only). "
        "Scanned/image-only PDFs are detected automatically; OCR is not supported in this initial version."
    )

    uploaded_files = st.file_uploader(
        "Choose PDF file(s)",
        type=["pdf"],
        accept_multiple_files=True,
    )

    if uploaded_files and st.button("Process & Index Uploaded PDFs", type="primary"):
        progress = st.progress(0)
        results = []
        for idx, uf in enumerate(uploaded_files, start=1):
            with st.spinner(f"Processing `{uf.name}`..."):
                result = pipeline.ingest_pdf(
                    filename=uf.name,
                    file_bytes=uf.getvalue(),
                    chunk_size=st.session_state.chunk_size,
                    chunk_overlap=st.session_state.chunk_overlap,
                )
                results.append(result)
            progress.progress(idx / len(uploaded_files))

        for res in results:
            if res.success:
                st.success(res.message)
                if res.is_scanned:
                    st.warning(
                        f"'{res.filename}' contained very little text. "
                        "OCR is not supported in the initial version."
                    )
                with st.expander(f"Preview extracted text & chunks — {res.filename}"):
                    st.markdown("**Extracted Text Preview (first pages):**")
                    st.text(res.extracted_preview or "(No preview available)")
                    st.markdown(f"**Chunk Preview (showing up to 5 of {res.chunk_count} total chunks):**")
                    for ch in res.chunk_previews:
                        st.markdown(
                            f"- **`{ch['chunk_id']}`** | Source: `{ch['source']}` | Page: `{ch['page']}`"
                        )
                        st.caption(ch["content"][:400] + ("..." if len(ch["content"]) > 400 else ""))
            elif res.is_duplicate:
                st.warning(res.message)
            else:
                st.error(res.message)


def render_chat(pipeline: RAGChatbotPipeline) -> None:
    st.subheader("Chat with Documents")
    render_safety_banner()

    top_col1, top_col2 = st.columns([4, 1])
    with top_col1:
        st.caption(
            f"Active model: `{pipeline.llm.model}` | Top-K retrieval: `{st.session_state.top_k}` "
            f"| Indexed vectors: `{pipeline.vector_store.total_vectors}`"
        )
    with top_col2:
        if st.button("Clear Chat", use_container_width=True):
            pipeline.db.clear_chat_history()
            st.rerun()

    history = pipeline.db.get_chat_history(limit=100)
    for msg in history:
        with st.chat_message(msg["role"]):
            st.markdown(msg["content"])
            citations = msg.get("citations") or []
            if citations:
                st.markdown(
                    f'<div class="citation-box">{format_citation_block(citations)}</div>',
                    unsafe_allow_html=True,
                )
            retrieved = msg.get("retrieved_chunks") or []
            if retrieved:
                with st.expander("Inspect retrieved source chunks"):
                    for idx, chunk in enumerate(retrieved, start=1):
                        st.markdown(
                            f"**Chunk {idx}** — Source: `{chunk.get('source')}` | "
                            f"Page: `{chunk.get('page')}` | "
                            f"Similarity: `{chunk.get('score')}`"
                        )
                        st.caption(chunk.get("content", ""))

    prompt = st.chat_input("Ask a question about your uploaded healthcare documents...")
    if prompt:
        with st.chat_message("user"):
            st.markdown(prompt)
        pipeline.db.add_chat_message(role="user", content=prompt)

        with st.chat_message("assistant"):
            with st.spinner("Retrieving relevant context and generating answer..."):
                response = pipeline.answer_question(
                    question=prompt,
                    top_k=st.session_state.top_k,
                    min_score=st.session_state.min_similarity_score,
                    chat_history=history,
                )

            if response.error:
                st.error(response.answer)
            else:
                st.markdown(response.answer)

            citation_dicts = [c.model_dump() for c in response.citations]
            chunk_dicts = [ch.model_dump() for ch in response.retrieved_chunks]

            if citation_dicts:
                st.markdown(
                    f'<div class="citation-box">{format_citation_block(citation_dicts)}</div>',
                    unsafe_allow_html=True,
                )
            if chunk_dicts:
                with st.expander("Inspect retrieved source chunks"):
                    for idx, chunk in enumerate(chunk_dicts, start=1):
                        st.markdown(
                            f"**Chunk {idx}** — Source: `{chunk['source']}` | "
                            f"Page: `{chunk['page']}` | "
                            f"Similarity: `{chunk['score']}`"
                        )
                        st.caption(chunk["content"])

        pipeline.db.add_chat_message(
            role="assistant",
            content=response.answer,
            citations=citation_dicts,
            retrieved_chunks=chunk_dicts,
        )


def render_library(pipeline: RAGChatbotPipeline) -> None:
    st.subheader("Document Library")

    docs = pipeline.db.list_documents()
    if not docs:
        st.info("No documents uploaded yet. Go to **Upload Documents** to add PDFs.")
        return

    col_info, col_rebuild = st.columns([3, 1])
    with col_info:
        st.write(f"Showing **{len(docs)}** uploaded document(s).")
    with col_rebuild:
        if st.button("Rebuild FAISS Index", use_container_width=True):
            with st.spinner("Rebuilding FAISS index from stored chunks..."):
                ok, msg = pipeline.rebuild_index()
            if ok:
                st.success(msg)
                st.rerun()
            else:
                st.error(msg)

    for doc in docs:
        with st.container(border=True):
            c1, c2, c3, c4 = st.columns([3, 1.5, 1.5, 1])
            c1.markdown(f"**{doc['filename']}**")
            c1.caption(f"ID: `{doc['doc_id']}` | Uploaded: `{doc['uploaded_at'][:19].replace('T', ' ')} UTC`")
            c2.write(f"Pages: **{doc['extracted_pages']}/{doc['total_pages']}**")
            c2.caption(f"Size: {format_file_size(doc['file_size'])}")
            c3.write(f"Chunks: **{doc['chunk_count']}**")
            if c4.button("Delete", key=f"del_{doc['doc_id']}", type="secondary"):
                ok, msg = pipeline.delete_document(doc["doc_id"])
                if ok:
                    st.success(msg)
                    st.rerun()
                else:
                    st.error(msg)

            with st.expander(f"Inspect chunks ({doc['chunk_count']})"):
                chunks = pipeline.db.get_chunks_by_doc(doc["doc_id"])
                for ch in chunks[:10]:
                    st.markdown(f"- **`{ch['chunk_id']}`** (Page {ch['page']})")
                    st.caption(ch["content"][:350] + ("..." if len(ch["content"]) > 350 else ""))
                if len(chunks) > 10:
                    st.caption(f"...and {len(chunks) - 10} more chunk(s).")


def render_config(pipeline: RAGChatbotPipeline) -> None:
    st.subheader("RAG Configuration")

    st.markdown("### Chunking & Retrieval Parameters")
    with st.form("rag_config_form"):
        chunk_size = st.slider(
            "Chunk Size (characters)",
            min_value=200,
            max_value=2000,
            value=int(st.session_state.chunk_size),
            step=50,
            help="Applies to newly uploaded documents.",
        )
        chunk_overlap = st.slider(
            "Chunk Overlap (characters)",
            min_value=0,
            max_value=500,
            value=int(st.session_state.chunk_overlap),
            step=25,
            help="Must be smaller than chunk size.",
        )
        top_k = st.slider(
            "Top-K Retrieved Chunks",
            min_value=1,
            max_value=10,
            value=int(st.session_state.top_k),
            step=1,
        )
        min_score = st.slider(
            "Minimum Similarity Threshold",
            min_value=0.0,
            max_value=0.9,
            value=float(st.session_state.min_similarity_score),
            step=0.05,
        )
        submitted = st.form_submit_button("Save Configuration", type="primary")
        if submitted:
            valid, reason = validate_chunk_config(chunk_size, chunk_overlap)
            if not valid:
                st.error(reason)
            else:
                st.session_state.chunk_size = chunk_size
                st.session_state.chunk_overlap = chunk_overlap
                st.session_state.top_k = top_k
                st.session_state.min_similarity_score = min_score
                st.success("Configuration updated for this session.")

    st.divider()
    st.markdown("### Backend Gemini API Status")
    st.write(f"- **Configured Model:** `{pipeline.settings.gemini_model}`")
    st.write(f"- **API Key Status:** `{pipeline.settings.masked_api_key_status()}`")
    st.caption("The API key is read strictly from `.env` on the backend and is never displayed here.")

    if st.button("Test Gemini API Connection"):
        with st.spinner("Testing connection..."):
            ok, msg = pipeline.llm.test_connection()
        if ok:
            st.success(msg)
        else:
            st.error(msg)

    with st.expander("View Active System Instruction"):
        st.code(SYSTEM_INSTRUCTION, language="text")


def render_about() -> None:
    st.subheader("About Project")
    st.markdown(
        """
        **RAG_Chatbot** is an educational Retrieval-Augmented Generation (RAG)
        application built with Python, Streamlit, Google Gemini API (`google-genai`),
        Hugging Face Sentence Transformers (`all-MiniLM-L6-v2`), FAISS CPU, LangChain
        Text Splitters, PyMuPDF, SQLite, and Pydantic.

        ### How the RAG Pipeline Works
        1. **PDF Upload & Extraction:** PyMuPDF extracts text page by page while preserving filenames and page numbers.
        2. **Text Cleaning:** Normalizes Unicode, fixes broken hyphenated lines, and removes control characters.
        3. **Chunking:** `RecursiveCharacterTextSplitter` splits text into overlapping chunks (default 800 / 150 chars).
        4. **Embeddings:** Local `all-MiniLM-L6-v2` converts each chunk into a 384-dimensional vector (no Gemini API calls used).
        5. **Vector Storage:** FAISS CPU stores normalized vectors on disk with metadata mapping.
        6. **Retrieval & Grounded Generation:** User questions are embedded, matched against FAISS top-K chunks, and sent to Gemini with a strict context-only instruction.
        7. **Source Citations:** Every grounded answer displays exact `Source:` and `Page:` citations from retrieved chunks.

        ### Medical Safety & Limitations
        - Educational assistant only; does not diagnose diseases or prescribe treatments.
        - Scanned/image-only PDFs are detected, but OCR is not supported in this initial version.
        - Never upload confidential patient records; retrieved text is sent to Google Gemini API.
        """
    )


def main() -> None:
    render_header()
    pipeline = get_pipeline()

    st.sidebar.title("Navigation")
    page = st.sidebar.radio(
        "Go to",
        [
            "Dashboard",
            "Upload Documents",
            "Chat with Documents",
            "Document Library",
            "RAG Configuration",
            "About Project",
        ],
    )

    if page == "Dashboard":
        render_dashboard(pipeline)
    elif page == "Upload Documents":
        render_upload(pipeline)
    elif page == "Chat with Documents":
        render_chat(pipeline)
    elif page == "Document Library":
        render_library(pipeline)
    elif page == "RAG Configuration":
        render_config(pipeline)
    elif page == "About Project":
        render_about()


if __name__ == "__main__":
    main()
