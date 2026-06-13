import streamlit as st
import requests
from bs4 import BeautifulSoup
import ollama
from pathlib import Path
import json
import hashlib
from datetime import datetime
import time

st.set_page_config(page_title="Fast DevOps Bot", page_icon="⚡")
st.title("⚡ Fast DevOps Command Assistant")

# Cache directory for pre-loaded docs
CACHE_DIR = Path("./doc_cache")
CACHE_DIR.mkdir(exist_ok=True)


# Load URLs from file function
def load_urls_from_file():
    """Load documentation URLs from docs_urls.txt"""
    urls_file = Path("docs_urls.txt")
    if urls_file.exists():
        with open(urls_file, 'r') as f:
            urls = [line.strip() for line in f if line.strip() and not line.startswith('#')]
        return urls
    return []


# Function to fetch and cache documentation (runs once)
@st.cache_resource
def load_all_documentation():
    """Load all documentation once and cache it"""
    urls = load_urls_from_file()

    if not urls:
        st.warning("No URLs found in docs_urls.txt")
        return {}

    progress_bar = st.progress(0)
    status_text = st.empty()

    all_content = {}

    for idx, url in enumerate(urls):
        status_text.text(f"Loading: {url[:50]}...")
        try:
            headers = {'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36'}
            response = requests.get(url, headers=headers, timeout=10)
            soup = BeautifulSoup(response.text, 'html.parser')

            # Remove script/style tags
            for script in soup(["script", "style", "nav", "footer", "header"]):
                script.decompose()

            text = soup.get_text()
            # Clean up text
            lines = [line.strip() for line in text.split('\n') if line.strip()]
            clean_text = ' '.join(lines)

            # Store in cache
            domain = url.split('/')[2]
            all_content[domain] = clean_text[:50000]  # Limit size for speed

        except Exception as e:
            st.error(f"Failed to load {url}: {str(e)}")

        progress_bar.progress((idx + 1) / len(urls))
        time.sleep(0.1)  # Small delay for UI update

    status_text.text("✅ Documentation loaded! Ready to answer questions.")
    time.sleep(1)
    status_text.empty()
    progress_bar.empty()

    return all_content


# Fast search in cached content
@st.cache_data(ttl=3600)
def search_command_fast(command, content_dict):
    """Search for command in pre-loaded documentation"""
    results = []
    command_lower = command.lower().strip('`"\'').split()[0]

    for domain, content in content_dict.items():
        # Find sentences containing the command
        sentences = content.split('. ')
        for sentence in sentences:
            if command_lower in sentence.lower():
                # Clean the sentence
                clean_sentence = ' '.join(sentence.split())[:500]
                if clean_sentence not in results:
                    results.append(clean_sentence)
                    if len(results) >= 2:  # Just 2 results for speed
                        break
        if len(results) >= 2:
            break

    return results


# Sidebar
with st.sidebar:
    st.header("📚 Configuration")

    # Show loaded URLs
    urls = load_urls_from_file()
    if urls:
        st.success(f"✅ {len(urls)} documentation sources configured")
        with st.expander("View sources"):
            for url in urls:
                st.caption(f"• {url}")
    else:
        st.error("No docs_urls.txt found!")
        st.info("Create docs_urls.txt with one URL per line")

    # Load button
    if st.button("🔄 Load/Reload Docs", type="primary", use_container_width=True):
        with st.spinner("Loading documentation (this happens once)"):
            st.session_state.content = load_all_documentation()
            st.rerun()

    # Status
    if 'content' in st.session_state:
        st.success("🟢 Bot ready - instant responses!")
        st.metric("Docs Loaded", len(st.session_state.content))

# Initialize on first run
if 'content' not in st.session_state:
    with st.spinner("First time setup - loading documentation..."):
        st.session_state.content = load_all_documentation()

# Chat interface
if "messages" not in st.session_state:
    st.session_state.messages = []

# Display chat history
for msg in st.session_state.messages:
    with st.chat_message(msg["role"]):
        st.markdown(msg["content"])

# Quick command buttons
col1, col2, col3, col4 = st.columns(4)
with col1:
    if st.button("📦 kubectl get pods"):
        prompt = "What does kubectl get pods do?"
        st.session_state.quick_prompt = prompt
with col2:
    if st.button("🐳 docker build"):
        prompt = "Explain docker build command"
        st.session_state.quick_prompt = prompt
with col3:
    if st.button("📝 git commit"):
        prompt = "How to use git commit?"
        st.session_state.quick_prompt = prompt
with col4:
    if st.button("🏗️ terraform plan"):
        prompt = "What does terraform plan do?"
        st.session_state.quick_prompt = prompt

# Handle quick prompts
if 'quick_prompt' in st.session_state:
    prompt = st.session_state.quick_prompt
    del st.session_state.quick_prompt
else:
    prompt = st.chat_input("Ask any DevOps command...")

# Process the prompt
if prompt:
    # Add user message
    st.session_state.messages.append({"role": "user", "content": prompt})
    with st.chat_message("user"):
        st.markdown(prompt)

    # Generate response
    with st.chat_message("assistant"):
        with st.spinner("🔍 Searching..."):
            # Search in cached documentation
            context = search_command_fast(prompt, st.session_state.content)

            if context:
                # Generate response with Ollama
                response_text = ollama.chat(
                    model='mistral',
                    messages=[
                        {
                            'role': 'system',
                            'content': 'You are a DevOps expert. Give quick, practical answers about commands.'
                        },
                        {
                            'role': 'user',
                            'content': f"""
                            Question: {prompt}

                            Documentation context: {' '.join(context)}

                            Answer concisely:
                            1. What it does (1 line)
                            2. Common use case (1 line)
                            3. Example (1 line)
                            """
                        }
                    ]
                )
                answer = response_text['message']['content']
            else:
                # No context found - still answer but note it
                response_text = ollama.chat(
                    model='mistral',
                    messages=[
                        {
                            'role': 'user',
                            'content': f"Explain this DevOps command: {prompt}. Give practical answer even without docs."
                        }
                    ]
                )
                answer = response_text['message'][
                             'content'] + "\n\n⚠️ *Note: Based on general knowledge. Add more URLs to docs_urls.txt for better answers.*"

            st.markdown(answer)
            st.session_state.messages.append({"role": "assistant", "content": answer})

# Footer
st.markdown("---")
st.caption("⚡ **Features:**")
st.caption("• Documentation loads once, then instant responses")
st.caption("• Add URLs to `docs_urls.txt` to expand knowledge")
st.caption("• Click buttons for quick commands")