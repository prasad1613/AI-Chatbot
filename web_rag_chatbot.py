import streamlit as st
import ollama
from duckduckgo_search import DDGS
import time

st.set_page_config(page_title="Free DevOps Bot", page_icon="🔍")
st.title("🔍 DevOps Command Assistant - Searches the Web")

# Initialize chat history
if "messages" not in st.session_state:
    st.session_state.messages = []

# Sidebar info
with st.sidebar:
    st.header("ℹ️ How it works")
    st.markdown("""
    - **Searches the web** for every question
    - **No API keys needed** - completely free!
    - **Always up-to-date** documentation
    - Supports ANY command or tool
    """)
    st.divider()
    st.caption("Powered by DuckDuckGo + Ollama")

# Display chat history
for msg in st.session_state.messages:
    with st.chat_message(msg["role"]):
        st.markdown(msg["content"])
        if "sources" in msg and msg["sources"]:
            with st.expander("📚 Sources"):
                for source in msg["sources"][:3]:
                    st.caption(f"🔗 {source}")

# Chat input
if prompt := st.chat_input("Ask about ANY DevOps command..."):
    # Add user message
    st.session_state.messages.append({"role": "user", "content": prompt})
    with st.chat_message("user"):
        st.markdown(prompt)

    # Generate response
    with st.chat_message("assistant"):
        with st.spinner("🔎 Searching the web..."):
            try:
                # Step 1: Search the web using DuckDuckGo (FREE)
                search_query = f"{prompt} command documentation example"

                with DDGS() as ddgs:
                    search_results = list(ddgs.text(search_query, max_results=3))

                # Extract content and sources
                context_parts = []
                sources = []

                for result in search_results:
                    if 'body' in result:
                        context_parts.append(result['body'])
                    if 'href' in result:
                        sources.append(result['href'])

                context = "\n\n".join(context_parts) if context_parts else ""

                # Step 2: Generate answer using Ollama
                if context:
                    response = ollama.chat(
                        model='mistral',
                        messages=[
                            {
                                'role': 'system',
                                'content': """You are a DevOps command expert. Answer based on web search results.
                                Be practical and include examples. Format clearly."""
                            },
                            {
                                'role': 'user',
                                'content': f"""
                                Question: {prompt}

                                Web Search Results:
                                {context}

                                Please answer:
                                1. What does this command do? (1-2 sentences)
                                2. When would you use it?
                                3. Show a simple example
                                4. Any important warnings or notes?
                                """
                            }
                        ]
                    )
                    answer = response['message']['content']
                else:
                    # Fallback if no search results
                    response = ollama.chat(
                        model='mistral',
                        messages=[
                            {
                                'role': 'user',
                                'content': f"Explain this DevOps command: {prompt}. Include what it does, use cases, and an example."
                            }
                        ]
                    )
                    answer = response['message']['content']
                    sources = ["No web results found - answer from AI knowledge"]

                # Display answer
                st.markdown(answer)

                # Show sources
                if sources and sources[0] != "No web results found - answer from AI knowledge":
                    with st.expander("📚 Sources (what I found online)"):
                        for source in sources[:3]:
                            st.caption(f"🔗 {source}")

                # Store in history
                st.session_state.messages.append({
                    "role": "assistant",
                    "content": answer,
                    "sources": sources
                })

            except Exception as e:
                st.error(
                    f"Error: {str(e)}\n\nCheck:\n1. Internet connection\n2. Ollama is running (check system tray)\n3. Run: ollama pull mistral")

# Footer
st.markdown("---")
st.caption("💡 **Try asking:**")
col1, col2, col3 = st.columns(3)
with col1:
    st.caption("• sudo systemctl status containerd")
    st.caption("• kubectl get pods -n kube-system")
with col2:
    st.caption("• docker system prune -af")
    st.caption("• git reset --hard HEAD~1")
with col3:
    st.caption("• terraform plan -destroy")
    st.caption("• ansible all -m ping")