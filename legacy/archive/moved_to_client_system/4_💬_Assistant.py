"""
Assistant Service Page - Modern Chat Interface
Clean, minimalist design inspired by ChatGPT and Claude
"""

import streamlit as st
import sys
from pathlib import Path
import json
from datetime import datetime

# Add project root to path
project_root = Path(__file__).parent.parent
sys.path.insert(0, str(project_root))

st.set_page_config(
    page_title="Immigration Assistant",
    page_icon="💬",
    layout="centered",  # Changed from wide to centered for better chat layout
    initial_sidebar_state="collapsed"  # Hide sidebar by default for clean look
)

# Custom CSS for clean chat interface
st.markdown("""
<style>
    /* Hide Streamlit branding */
    #MainMenu {visibility: hidden;}
    footer {visibility: hidden;}

    /* Constrain content width for better readability */
    .block-container {
        max-width: 900px;
        padding-top: 2rem;
        padding-bottom: 5rem;
    }

    /* Clean header */
    .main-header {
        text-align: center;
        padding: 1rem 0;
        margin-bottom: 1rem;
    }

    /* Sources styling */
    .source-card {
        background-color: #f8f9fa;
        padding: 0.75rem;
        border-radius: 0.5rem;
        margin: 0.25rem 0;
        font-size: 0.9rem;
        border-left: 3px solid #4CAF50;
    }

    /* Session indicator */
    .session-indicator {
        font-size: 0.85rem;
        color: #666;
        padding: 0.25rem 0.75rem;
        background: #f0f0f0;
        border-radius: 1rem;
        display: inline-block;
    }

    /* Better chat message spacing */
    [data-testid="stChatMessage"] {
        padding: 0.5rem 0;
    }
</style>
""", unsafe_allow_html=True)

# Initialize session state
if 'chat_history' not in st.session_state:
    st.session_state['chat_history'] = []

if 'use_streaming' not in st.session_state:
    st.session_state['use_streaming'] = True

if 'current_session_id' not in st.session_state:
    st.session_state['current_session_id'] = None

if 'session_title' not in st.session_state:
    st.session_state['session_title'] = None

# ============ CACHED COMPONENTS (PERFORMANCE) ============

@st.cache_resource
def get_cached_controller():
    """Cache controller across all sessions"""
    from services.assistant.interface import AssistantController
    return AssistantController()

def get_or_create_engine():
    """Get cached engine from session state"""
    if 'assistant_engine' not in st.session_state:
        from services.assistant.engine import AssistantEngine
        from services.assistant.repository import AssistantRepository
        from shared.service_config import get_service_config

        config = get_service_config().get_assistant_config()
        repo = AssistantRepository()
        st.session_state['assistant_engine'] = AssistantEngine(config, repo)
        st.session_state['engine_config_hash'] = hash(str(config))

    return st.session_state['assistant_engine']

# ============ SIDEBAR (SETTINGS & INFO) ============

with st.sidebar:
    st.title("⚙️ Settings")

    # Validate setup
    controller = get_cached_controller()
    validation = controller.validate_setup()
    stats = validation['stats']

    # System status (compact)
    st.markdown("### 📊 System Status")

    if validation['ready']:
        st.success("✅ Ready")
    else:
        st.error("❌ Not Ready")
        for error in validation['errors']:
            st.caption(f"• {error}")

    # Stats
    st.metric("Visa Programs", stats['total_visas'])
    st.metric("General Content", stats.get('total_general_content', 0))

    st.markdown("---")

    # Session management (compact)
    st.markdown("### 💾 Sessions")

    # Current session
    if st.session_state['current_session_id']:
        session_title = st.session_state.get('session_title', 'Current Session')
        st.info(f"📝 {session_title[:30]}")
    else:
        st.warning("No active session")

    col1, col2 = st.columns(2)

    with col1:
        if st.button("➕ New", use_container_width=True):
            engine = get_or_create_engine()
            session_id = engine.create_session(
                title=f"Chat {datetime.now().strftime('%m/%d %H:%M')}"
            )
            st.session_state['current_session_id'] = session_id
            st.session_state['session_title'] = f"Chat {datetime.now().strftime('%m/%d %H:%M')}"
            st.session_state['chat_history'] = []
            st.rerun()

    with col2:
        if st.button("📂 Load", use_container_width=True):
            st.session_state['show_session_loader'] = True
            st.rerun()

    # Session loader (clean design)
    if st.session_state.get('show_session_loader', False):
        st.markdown("---")
        st.markdown("### 📂 Saved Chats")

        from services.assistant.chat_repository import ChatRepository
        chat_repo = ChatRepository()
        sessions = chat_repo.get_active_sessions(limit=20)

        if sessions:
            for session in sessions:
                # Session card
                with st.container():
                    # Session info
                    col1, col2 = st.columns([5, 1])

                    with col1:
                        # Title and metadata
                        st.markdown(f"**{session['title']}**")

                        # Format time nicely
                        from datetime import datetime as dt
                        try:
                            updated = dt.fromisoformat(session['updated_at'])
                            time_str = updated.strftime("%b %d, %I:%M %p")
                        except:
                            time_str = session['updated_at'][:16]

                        st.caption(f"{session['message_count']} messages • {time_str}")

                    with col2:
                        # Load button
                        if st.button("→", key=f"load_{session['id']}", help="Load chat", use_container_width=True):
                            # Load session messages
                            messages = chat_repo.get_session_messages(session['id'])
                            st.session_state['chat_history'] = [
                                {
                                    'role': msg['role'],
                                    'content': msg['content'],
                                    'sources': [],  # Sources handled separately
                                    'timestamp': msg['created_at']
                                }
                                for msg in messages
                            ]
                            st.session_state['current_session_id'] = session['id']
                            st.session_state['session_title'] = session['title']
                            st.session_state['show_session_loader'] = False
                            st.rerun()

                    st.markdown("<hr style='margin: 0.5rem 0; opacity: 0.3;'>", unsafe_allow_html=True)
        else:
            st.info("No saved chats yet. Start a new conversation!")

        # Close button
        if st.button("← Back", use_container_width=True):
            st.session_state['show_session_loader'] = False
            st.rerun()

    st.markdown("---")

    # Advanced settings toggle
    with st.expander("⚙️ Advanced"):
        st.session_state['use_streaming'] = st.checkbox(
            "Stream responses",
            value=st.session_state.get('use_streaming', True),
            help="Show response word by word"
        )

        # Enhanced retrieval
        from shared.service_config import get_service_config
        config = get_service_config().get_assistant_config()
        enhanced = st.checkbox(
            "Enhanced retrieval",
            value=config.get('use_enhanced_retrieval', True),
            help="Use semantic search for better results"
        )

# ============ MAIN CHAT INTERFACE ============

# Clean header (centered)
st.markdown('<div class="main-header">', unsafe_allow_html=True)
st.title("💬 Immigration Assistant")
if st.session_state['current_session_id']:
    st.markdown('<div style="text-align: center;"><span class="session-indicator">Session active</span></div>', unsafe_allow_html=True)
st.caption("Ask anything about visa requirements, immigration processes, and more")
st.markdown('</div>', unsafe_allow_html=True)

# Check if ready
if not validation['ready']:
    st.error("⚠️ System not ready. Please check the sidebar for setup instructions.")
    st.info("""
    **Quick Setup:**
    1. Go to ⚙️ Settings (page 5) → Add your LLM API key
    2. Go to 🕷️ Crawler (page 1) → Collect immigration data
    3. Go to 📋 Classifier (page 2) → Extract visa information
    """)
    st.stop()

st.markdown("---")

# ============ CHAT MESSAGES DISPLAY ============

# Container for chat messages
chat_container = st.container()

with chat_container:
    # Display chat history
    for message in st.session_state['chat_history']:
        role = message['role']
        content = message['content']

        # Use Streamlit's chat_message component for proper layout
        with st.chat_message(role):
            st.markdown(content)

            # Show sources if available (assistant messages only)
            if role == 'assistant' and 'sources' in message and message['sources']:
                with st.expander(f"📚 Sources ({len(message['sources'])})", expanded=False):
                    for source in message['sources']:
                        source_type = source.get('type', 'unknown')
                        icon = "🎫" if source_type == "visa" else "📄"

                        st.markdown(f"""
                        <div class="source-card">
                            {icon} <strong>{source.get('title', 'Unknown')}</strong><br>
                            <small>{source.get('country', '')} • {source_type}</small>
                        </div>
                        """, unsafe_allow_html=True)

# ============ CHAT INPUT (BOTTOM) ============

# Use chat_input for modern input experience
user_question = st.chat_input("Ask about visas, requirements, immigration processes...")

if user_question:
    # Ensure session exists
    if not st.session_state['current_session_id']:
        from services.assistant.chat_repository import ChatRepository
        chat_repo = ChatRepository()
        session_id = chat_repo.create_session(
            title=f"Chat {datetime.now().strftime('%b %d, %I:%M %p')}"
        )
        st.session_state['current_session_id'] = session_id
        st.session_state['session_title'] = f"Chat {datetime.now().strftime('%b %d, %I:%M %p')}"

    # Add user message to history
    st.session_state['chat_history'].append({
        'role': 'user',
        'content': user_question,
        'timestamp': datetime.now().isoformat()
    })

    # Save user message to database
    from services.assistant.chat_repository import ChatRepository
    chat_repo = ChatRepository()
    chat_repo.save_message(
        session_id=st.session_state['current_session_id'],
        role='user',
        content=user_question
    )

    # Get engine
    engine = get_or_create_engine()

    # Create container for assistant response
    with chat_container:
        # Show user message immediately
        with st.chat_message("user"):
            st.markdown(user_question)

        # Assistant response
        with st.chat_message("assistant"):
            response_placeholder = st.empty()

            if st.session_state['use_streaming']:
                # Streaming mode
                full_answer = ""

                for chunk in engine.answer_question_stream(user_question):
                    full_answer += chunk
                    response_placeholder.markdown(full_answer)

                # Get sources from last query
                from services.assistant.query_log_repository import QueryLogRepository
                query_repo = QueryLogRepository()
                recent_queries = query_repo.get_recent_queries(limit=1)

                sources = []
                if recent_queries:
                    last_query = recent_queries[0]

                    # Handle both JSON strings and already-parsed lists/dicts
                    visas_context = last_query.get('visas_context', '[]')
                    if isinstance(visas_context, str):
                        visas_context = json.loads(visas_context)
                    elif visas_context is None:
                        visas_context = []

                    general_context = last_query.get('general_context', '[]')
                    if isinstance(general_context, str):
                        general_context = json.loads(general_context)
                    elif general_context is None:
                        general_context = []

                    for visa in visas_context:
                        sources.append({
                            'type': 'visa',
                            'title': visa.get('visa_type', 'Unknown'),
                            'country': visa.get('country', '')
                        })

                    for content in general_context:
                        sources.append({
                            'type': 'general',
                            'title': content.get('title', 'Unknown'),
                            'country': content.get('country', '')
                        })

                # Add to history with sources
                st.session_state['chat_history'].append({
                    'role': 'assistant',
                    'content': full_answer,
                    'sources': sources,
                    'timestamp': datetime.now().isoformat()
                })

                # Save assistant message to database
                chat_repo.save_message(
                    session_id=st.session_state['current_session_id'],
                    role='assistant',
                    content=full_answer,
                    context_visas=visas_context,
                    context_general=general_context
                )

            else:
                # Non-streaming mode
                result = engine.ask(user_question)

                response_placeholder.markdown(result['answer'])

                # Add to history
                st.session_state['chat_history'].append({
                    'role': 'assistant',
                    'content': result['answer'],
                    'sources': result.get('sources', []),
                    'timestamp': datetime.now().isoformat()
                })

                # Save assistant message to database
                chat_repo.save_message(
                    session_id=st.session_state['current_session_id'],
                    role='assistant',
                    content=result['answer']
                )

    # Rerun to show updated chat
    st.rerun()

# ============ WELCOME MESSAGE (IF NO CHAT) ============

if not st.session_state['chat_history']:
    st.markdown("""
    <div style="text-align: center; padding: 4rem 2rem; color: #666; max-width: 600px; margin: 0 auto;">
        <h2 style="color: #333; margin-bottom: 1.5rem;">👋 Welcome!</h2>
        <p style="font-size: 1.05rem; margin-bottom: 2rem; color: #555;">I'm here to help you with immigration questions</p>
        <div style="text-align: left; display: inline-block;">
            <p style="font-weight: 600; color: #444; margin-bottom: 0.75rem;">I can assist with:</p>
            <ul style="list-style: none; padding-left: 0;">
                <li style="padding: 0.4rem 0;">✅ Visa requirements and eligibility</li>
                <li style="padding: 0.4rem 0;">✅ Immigration processes and timelines</li>
                <li style="padding: 0.4rem 0;">✅ Document requirements</li>
                <li style="padding: 0.4rem 0;">✅ Fees and costs</li>
                <li style="padding: 0.4rem 0;">✅ Employment and settlement services</li>
            </ul>
        </div>
        <p style="margin-top: 2.5rem; font-size: 1rem; color: #555;"><strong>Ask a question below to get started</strong></p>
    </div>
    """, unsafe_allow_html=True)

# Footer (minimal)
st.markdown("<br><br>", unsafe_allow_html=True)
