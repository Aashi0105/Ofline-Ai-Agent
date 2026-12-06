import logging
import os

import ollama

from tools import (
    CHAT_MODEL,
    DEFAULT_MAX_DISTANCE,
    DEFAULT_N_RESULTS,
    EMPTY_RETRIEVAL_MESSAGE,
    REFUSAL_ANSWER,
    SYSTEM_PROMPT,
    append_sources_to_answer,
    extract_sources_from_observation,
    get_chroma_collection,
    inspect_dataset,
    safe_calculator,
    search_documents_in_collection,
    tools_schema,
)

# ==========================================
# 1. LOGGING SETUP
# ==========================================
if not os.path.exists('logs'):
    os.makedirs('logs')

logging.basicConfig(
    filename='logs/agent.log',
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s'
)

# ==========================================
# 2. CHROMADB SETUP (For RAG Tool)
# ==========================================
print("Loading Offline Vector Database...")
collection = get_chroma_collection()


# ==========================================
# 3. RETRIEVAL WRAPPER (Uses module collection)
# ==========================================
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
# 4. THE AGENT CONTROLLER
# ==========================================
def run_agent(user_query: str) -> str:
    print(f"\n🧑 User: {user_query}")
    logging.info(f"User Query: {user_query}")

    messages = [
        {"role": "system", "content": SYSTEM_PROMPT},
        {"role": "user", "content": user_query},
    ]
    retrieved_sources: list[tuple[str, str]] = []
    final_answer = ""

    while True:
        response = ollama.chat(model=CHAT_MODEL, messages=messages, tools=tools_schema)
        assistant_message = response['message']
        messages.append(assistant_message)

        if 'tool_calls' in assistant_message and assistant_message['tool_calls']:
            empty_search_only = False
            for tool in assistant_message['tool_calls']:
                tool_name = tool['function']['name']
                tool_args = tool['function']['arguments']

                print(f"🔧 Agent using tool: {tool_name} | Args: {tool_args}")
                logging.info(f"Tool Used: {tool_name} | Args: {tool_args}")

                # ROUTING
                if tool_name == "safe_calculator":
                    tool_result = safe_calculator(tool_args['expression'])
                elif tool_name == "search_documents":
                    tool_result = search_documents(tool_args['query'])
                    obs_sources = extract_sources_from_observation(tool_result)
                    if obs_sources:
                        retrieved_sources.extend(obs_sources)
                    elif tool_result == EMPTY_RETRIEVAL_MESSAGE and not retrieved_sources:
                        empty_search_only = True
                elif tool_name == "inspect_dataset":
                    tool_result = inspect_dataset(tool_args['csv_path'])
                else:
                    tool_result = "Error: Unknown tool"

                print(f"📄 Tool Result: {tool_result[:200]}...")  # Truncate printing for terminal cleanliness
                logging.info(f"Tool Result: {tool_result}")

                messages.append({"role": "tool", "name": tool_name, "content": tool_result})

                if empty_search_only:
                    final_answer = REFUSAL_ANSWER
                    print(f"🤖 Agent: {final_answer}\n")
                    logging.info(f"Final Answer: {final_answer}")
                    return final_answer

        elif 'content' in assistant_message and assistant_message['content']:
            final_answer = append_sources_to_answer(
                assistant_message['content'], retrieved_sources
            )
            print(f"🤖 Agent: {final_answer}\n")
            logging.info(f"Final Answer: {final_answer}")
            break
        else:
            break

    return final_answer


# ==========================================
# 5. TEST IT
# ==========================================
if __name__ == "__main__":
    # Test 1: General Knowledge (Should NOT use tools)
    run_agent("What is the capital of France?")

    # Test 2: Calculator
    run_agent("What is 100 divided by 3.5?")

    # Test 3: RAG (You MUST run ingest.py first and have a sample.pdf!)
    run_agent("What is the main topic of the document?")

    # Test 4: CSV Inspector (Make sure data/data.csv exists!)
    run_agent("Can you inspect the dataset at data/data.csv and tell me what columns it has?")
