"""The web app. Start it with: streamlit run web.py"""

from pathlib import Path

import streamlit as st

from rag.app import build_assistant, describe, sync_documents
from rag.assistant import Answer, Assistant, LLMError, Turn
from rag.config import ConfigError
from rag.documents import SUPPORTED_TYPES
from rag.store import Match


@st.cache_resource(show_spinner="Reading your documents...")
def get_assistant() -> Assistant:
    assistant = build_assistant()
    sync_documents(assistant)
    return assistant


def show_sources(matches: tuple[Match, ...]) -> None:
    with st.expander(f"Sources ({len(matches)})"):
        for number, match in enumerate(matches, start=1):
            st.markdown(f"**[{number}] {match.label}** · score {match.score:.2f}")
            st.text(match.text)


def show_sidebar(assistant: Assistant) -> None:
    folder = assistant.settings.documents_folder
    with st.sidebar:
        st.caption(f"Model: {assistant.settings.model}")
        if st.button("Clear conversation"):
            st.session_state.chat = []

        st.header("Documents")
        with st.form("upload", clear_on_submit=True):
            uploads = st.file_uploader(
                "Add files",
                type=[suffix.lstrip(".") for suffix in sorted(SUPPORTED_TYPES)],
                accept_multiple_files=True,
            )
            if st.form_submit_button("Add to documents") and uploads:
                folder.mkdir(parents=True, exist_ok=True)
                for upload in uploads:
                    # Path(...).name drops any folder part, so files stay inside "data".
                    (folder / Path(upload.name).name).write_bytes(upload.getvalue())
                with st.spinner("Reading the new files..."):
                    st.success(f"Documents: {describe(sync_documents(assistant))}")

        if st.button("Check folder for changes"):
            with st.spinner("Checking..."):
                st.info(f"Documents: {describe(sync_documents(assistant))}")

        for source in assistant.store.sources():
            st.caption(source)


def main() -> None:
    st.set_page_config(page_title="RAG-Powered AI Assistant", page_icon="📚")
    st.title("RAG-Powered AI Assistant")
    st.caption("Answers come only from the documents listed on the left.")

    try:
        assistant = get_assistant()
    except ConfigError as error:
        st.error(str(error))
        st.stop()

    chat: list[tuple[str, Answer]] = st.session_state.setdefault("chat", [])
    show_sidebar(assistant)
    chat = st.session_state.chat

    for question, answer in chat:
        st.chat_message("user").write(question)
        with st.chat_message("assistant"):
            st.write(answer.text)
            if answer.found:
                show_sources(answer.matches)

    question = st.chat_input("Ask about your documents")
    if not question or not question.strip():
        return

    st.chat_message("user").write(question)
    with st.chat_message("assistant"):
        try:
            history = [Turn(asked, answer.text) for asked, answer in chat]
            with st.spinner("Searching..."):
                matches, words = assistant.stream(question, history)
            text = st.write_stream(words)
        except LLMError as error:
            st.error(str(error))
            return
        answer = Answer(str(text).strip(), tuple(matches))
        if answer.found:
            show_sources(answer.matches)
    chat.append((question, answer))


if __name__ == "__main__":
    main()
