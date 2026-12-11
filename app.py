import logging
import os

import ollama
import streamlit as st

from tools import (
    CHAT_MODEL,
    CSV_UPLOADS_DIR,
    DATA_DIR,
    DEFAULT_MAX_DISTANCE,
    DEFAULT_N_RESULTS,
    EMPTY_RETRIEVAL_MESSAGE,
    MAX_TOKENS,
    OLLAMA_KEEP_ALIVE,
    REFUSAL_ANSWER,
    append_sources_to_answer,
    build_system_prompt,
    check_answer_grounding,
    delete_document_chunks,
    extract_snippets_from_observation,
    extract_sources_from_observation,
    find_missing_identifiers,
    get_chat_options,
    get_chroma_collection as _get_chroma_collection,
    ingest_pdf_bytes,
    inspect_dataset,
    list_documents,
    list_uploaded_csvs,
    safe_calculator,
    save_uploaded_csv,
    search_documents_in_collection,
    tools_schema,
)

# ==========================================
# 1. PAGE CONFIG & LOGGING
# ==========================================
st.set_page_config(page_title="Offline AI Agent", page_icon="🤖", layout="wide")

if not os.path.exists('logs'):
    os.makedirs('logs')
if not os.path.exists('data'):
    os.makedirs('data')
os.makedirs(CSV_UPLOADS_DIR, exist_ok=True)
logging.basicConfig(filename='logs/agent.log', level=logging.INFO, format='%(asctime)s - %(message)s')


# ==========================================
# 2. CHROMADB & TOOLS SETUP
# ==========================================
@st.cache_resource
def get_chroma_collection():
    return _get_chroma_collection()


collection = get_chroma_collection()


def search_documents(
    query: str,
    n_results: int = DEFAULT_N_RESULTS,
    max_distance: float | None = DEFAULT_MAX_DISTANCE,
) -> str:
    return search_documents_in_collection(
        collection,
        query,
        n_results=n_results,
        max_distance=max_distance,
    )


# ==========================================
# 3. SESSION STATE INITIALIZATION
# ==========================================
if "messages" not in st.session_state:
    st.session_state.messages = [{"role": "system", "content": build_system_prompt(collection)}]
if "last_uploaded_pdf_id" not in st.session_state:
    st.session_state.last_uploaded_pdf_id = None
if "last_uploaded_csv_id" not in st.session_state:
    st.session_state.last_uploaded_csv_id = None
if "sidebar_notice" not in st.session_state:
    st.session_state.sidebar_notice = None

# ==========================================
# 4. STREAMLIT SIDEBAR
# ==========================================
with st.sidebar:
    st.header("⚙️ Agent Controls")

    # Knowledge Base Counter
    db_count = collection.count()
    st.metric("📄 Knowledge Base Chunks", db_count)

    if st.session_state.sidebar_notice:
        st.success(st.session_state.sidebar_notice)
        st.session_state.sidebar_notice = None

    st.divider()

    # PDF Uploader (Multi-document: keeps existing PDFs; same-name upload replaces only that file)
    st.subheader("Upload Data")
    uploaded_pdf = st.file_uploader("Upload PDF", type="pdf", key="pdf_uploader")
    if uploaded_pdf is not None:
        pdf_file_id = getattr(uploaded_pdf, "file_id", None) or uploaded_pdf.name
        if pdf_file_id != st.session_state.last_uploaded_pdf_id:
            with st.spinner("Ingesting PDF..."):
                try:
                    info = ingest_pdf_bytes(
                        collection,
                        uploaded_pdf.name,
                        bytes(uploaded_pdf.getbuffer()),
                        data_dir=DATA_DIR,
                    )
                    st.session_state.last_uploaded_pdf_id = pdf_file_id
                    st.session_state.sidebar_notice = (
                        f"✅ Indexed {info['filename']} ({info['pages']} pages, {info['chunks']} chunks)."
                    )
                    st.rerun()
                except Exception as e:
                    st.error(f"Error ingesting PDF: {e}")

    # Ingested Documents list with per-document delete button
    docs = list_documents(collection)
    st.subheader(f"📚 Ingested Documents ({len(docs)})")
    if not docs:
        st.caption("No PDFs uploaded yet.")
    else:
        for doc in docs:
            col_name, col_del = st.columns([3, 1])
            with col_name:
                st.markdown(f"**{doc['filename']}**  \n{doc['pages']} pages • {doc['chunks']} chunks")
            with col_del:
                if st.button("Delete", key=f"del_doc_{doc['id']}", help=f"Delete {doc['filename']}"):
                    delete_document_chunks(collection, doc["id"], data_dir=DATA_DIR)
                    st.session_state.sidebar_notice = f"🗑️ Deleted {doc['filename']}."
                    st.rerun()

    st.divider()

    # CSV Uploader (Saves under data/uploads/ with safe filename validation)
    uploaded_csv = st.file_uploader("Upload CSV Dataset", type="csv", key="csv_uploader")
    if uploaded_csv is not None:
        csv_file_id = getattr(uploaded_csv, "file_id", None) or uploaded_csv.name
        if csv_file_id != st.session_state.last_uploaded_csv_id:
            try:
                saved_csv = save_uploaded_csv(
                    os.path.basename(uploaded_csv.name),
                    bytes(uploaded_csv.getbuffer()),
                )
                st.session_state.last_uploaded_csv_id = csv_file_id
                st.session_state.sidebar_notice = f"✅ Saved CSV '{saved_csv.name}' to data/uploads/."
                st.rerun()
            except Exception as e:
                st.error(f"Error saving CSV: {e}")

    uploaded_csvs = list_uploaded_csvs()
    if uploaded_csvs:
        st.caption("Uploaded CSVs (`data/uploads/`): " + ", ".join(f"`{name}`" for name in uploaded_csvs))

    st.divider()

    # Clear Chat Button
    if st.button("🗑️ Clear Chat History"):
        st.session_state.messages = [{"role": "system", "content": build_system_prompt(collection)}]
        st.rerun()

# ==========================================
# 5. STREAMLIT MAIN CHAT UI
# ==========================================
st.title("🤖 Offline AI Agent")
st.caption("100% Local • Custom Agentic Loop • No APIs • Built from Scratch")

# Display chat messages
for msg in st.session_state.messages:
    if msg["role"] == "user":
        with st.chat_message("user"):
            st.markdown(msg["content"])
    elif msg["role"] == "assistant" and "content" in msg and msg["content"]:
        with st.chat_message("assistant"):
            st.markdown(msg["content"])

# Chat Input
if prompt := st.chat_input("Ask your agent anything..."):
    # Display user message
    with st.chat_message("user"):
        st.markdown(prompt)
    st.session_state.messages[0] = {"role": "system", "content": build_system_prompt(collection)}
    st.session_state.messages.append({"role": "user", "content": prompt})

    # Agent Loop
    with st.chat_message("assistant"):
        response_placeholder = st.empty()
        full_response = ""

        with st.spinner("Agent is thinking... (Running locally on your CPU)"):
            retrieved_sources: list[tuple[str, str]] = []
            retrieved_snippets: list[str] = []
            while True:
                try:
                    response = ollama.chat(
                        model=CHAT_MODEL,
                        messages=st.session_state.messages,
                        tools=tools_schema,
                        keep_alive=OLLAMA_KEEP_ALIVE,
                        options=get_chat_options(MAX_TOKENS),
                    )
                    assistant_message = response['message']
                    st.session_state.messages.append(assistant_message)

                    if 'tool_calls' in assistant_message and assistant_message['tool_calls']:
                        empty_search_only = False
                        for tool in assistant_message['tool_calls']:
                            tool_name = tool['function']['name']
                            tool_args = tool['function']['arguments']

                            # Show Agent Thoughts
                            with st.status(f"🧠 Using tool: **{tool_name}**", expanded=True):
                                st.write(f"**Arguments:** {tool_args}")
                                logging.info(f"Tool Used: {tool_name} | Args: {tool_args}")

                                if tool_name == "safe_calculator":
                                    tool_result = safe_calculator(tool_args['expression'])
                                elif tool_name == "search_documents":
                                    tool_result = search_documents(tool_args['query'])
                                    obs_sources = extract_sources_from_observation(tool_result)
                                    obs_snippets = extract_snippets_from_observation(tool_result)
                                    missing_ids = (
                                        find_missing_identifiers(prompt, obs_snippets)
                                        if obs_snippets
                                        else []
                                    )
                                    if obs_sources and not missing_ids:
                                        retrieved_sources.extend(obs_sources)
                                        retrieved_snippets.extend(obs_snippets)
                                    else:
                                        if missing_ids:
                                            logging.warning(
                                                f"Missing question identifier(s) {missing_ids} in retrieved chunks; returning refusal."
                                            )
                                        if not retrieved_sources:
                                            empty_search_only = True
                                elif tool_name == "inspect_dataset":
                                    tool_result = inspect_dataset(
                                        tool_args.get("filename") or tool_args.get("csv_path") or ""
                                    )
                                else:
                                    tool_result = "Error: Unknown tool"

                                st.write(f"**Observation:** {tool_result[:500]}...")
                                logging.info(f"Tool Result: {tool_result}")

                            st.session_state.messages.append({"role": "tool", "name": tool_name, "content": tool_result})

                        if empty_search_only:
                            full_response = REFUSAL_ANSWER
                            st.session_state.messages.append({"role": "assistant", "content": full_response})
                            response_placeholder.markdown(full_response)
                            logging.info(f"Final Answer: {full_response}")
                            break

                    elif 'content' in assistant_message and assistant_message['content']:
                        raw_answer = assistant_message['content']
                        if retrieved_snippets:
                            grounded, reason = check_answer_grounding(raw_answer, retrieved_snippets)
                            if not grounded:
                                logging.warning(
                                    f"Grounding check rejected answer ({reason}); draft={raw_answer!r}; returning refusal."
                                )
                                full_response = REFUSAL_ANSWER
                                st.session_state.messages[-1] = {"role": "assistant", "content": full_response}
                                response_placeholder.markdown(full_response)
                                logging.info(f"Final Answer: {full_response}")
                                break
                        full_response = append_sources_to_answer(raw_answer, retrieved_sources)
                        st.session_state.messages[-1] = {"role": "assistant", "content": full_response}
                        response_placeholder.markdown(full_response)
                        logging.info(f"Final Answer: {full_response}")
                        break
                    else:
                        break
                except Exception as e:
                    full_response = f"An error occurred: {e}"
                    response_placeholder.error(full_response)
                    logging.error(f"Agent Loop Error: {e}")
                    break
