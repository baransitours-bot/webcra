"""
Query Logs Page
View all queries sent to the Assistant with full context
"""

import streamlit as st
import sys
from pathlib import Path
import json
from datetime import datetime

# Add project root to path
project_root = Path(__file__).parent.parent
sys.path.insert(0, str(project_root))

from services.assistant.query_log_repository import QueryLogRepository

st.set_page_config(
    page_title="Query Logs",
    page_icon="📋",
    layout="wide"
)

st.title("📋 Query Logs")
st.markdown("View all queries with full context sent to LLM")

st.markdown("---")

# Initialize repository
repo = QueryLogRepository()

# Get statistics
stats = repo.get_stats()

# ============ STATISTICS OVERVIEW ============
st.markdown("## 📊 Statistics")

col1, col2, col3, col4 = st.columns(4)

with col1:
    st.metric("Total Queries", stats['total_queries'])

with col2:
    st.metric("Successful", stats['successful_queries'], delta="✅")

with col3:
    st.metric("Failed", stats['failed_queries'], delta="❌" if stats['failed_queries'] > 0 else None)

with col4:
    avg_time = stats['avg_response_time_ms']
    st.metric("Avg Response Time", f"{avg_time}ms" if avg_time else "N/A")

st.markdown("---")

# ============ FILTERS ============
st.markdown("## 🔍 Filters")

col1, col2, col3 = st.columns(3)

with col1:
    status_filter = st.selectbox(
        "Status",
        options=["All", "Success", "Error"],
        index=0
    )

with col2:
    limit = st.number_input(
        "Number of logs",
        min_value=10,
        max_value=1000,
        value=50,
        step=10
    )

with col3:
    search_term = st.text_input(
        "Search in queries/answers",
        placeholder="Enter search term..."
    )

st.markdown("---")

# ============ QUERY LOGS ============
st.markdown("## 📋 Recent Queries")

# Get logs based on filters
if search_term:
    logs = repo.search_queries(search_term, limit=limit)
else:
    status_param = status_filter.lower() if status_filter != "All" else None
    logs = repo.get_query_logs(status=status_param, limit=limit)

if not logs:
    st.info("ℹ️ No query logs found. Start asking questions in the Assistant to see logs here.")
else:
    st.markdown(f"**Showing {len(logs)} logs**")

    for i, log in enumerate(logs, 1):
        # Create expander for each log
        timestamp = datetime.fromisoformat(log['created_at']).strftime('%Y-%m-%d %H:%M:%S')
        status_emoji = "✅" if log['status'] == 'success' else "❌"

        with st.expander(f"{status_emoji} {timestamp} - {log['query'][:80]}..."):
            # Basic info
            col1, col2 = st.columns(2)

            with col1:
                st.markdown("### 📝 Query Info")
                st.write(f"**ID:** {log['id']}")
                st.write(f"**Status:** {log['status']}")
                st.write(f"**Response Time:** {log['response_time_ms']}ms" if log['response_time_ms'] else "**Response Time:** N/A")
                st.write(f"**Retrieval Method:** {log['retrieval_method']}")
                if log['embedding_version']:
                    st.write(f"**Embedding Version:** {log['embedding_version']}")

            with col2:
                st.markdown("### 🤖 LLM Info")
                st.write(f"**Provider:** {log['llm_provider']}")
                st.write(f"**Model:** {log['llm_model']}")
                if log['tokens_used']:
                    st.write(f"**Tokens Used:** {log['tokens_used']}")
                if log['session_id']:
                    st.write(f"**Session ID:** {log['session_id']}")

            st.markdown("---")

            # Question and Answer
            col1, col2 = st.columns(2)

            with col1:
                st.markdown("### ❓ Question")
                st.markdown(f"> {log['query']}")

            with col2:
                st.markdown("### 💬 Answer")
                st.markdown(log['answer'])

            st.markdown("---")

            # Context sent to LLM
            st.markdown("### 📚 Context Sent to LLM")

            # Visas context
            visas = log.get('visas_context', [])
            if visas:
                st.markdown(f"**Visas ({len(visas)}):**")
                for j, visa in enumerate(visas, 1):
                    with st.expander(f"🎫 Visa {j}: {visa.get('visa_type', 'Unknown')} ({visa.get('country', 'Unknown')})"):
                        st.json(visa)
            else:
                st.info("No visa context")

            # General content context
            general = log.get('general_context', [])
            if general:
                st.markdown(f"**General Content ({len(general)}):**")
                for j, content in enumerate(general, 1):
                    with st.expander(f"📄 Content {j}: {content.get('title', 'Unknown')} ({content.get('country', 'Unknown')})"):
                        st.json(content)
            else:
                st.info("No general content context")

            # Full formatted context
            with st.expander("📄 View Full Formatted Context (as sent to LLM)"):
                st.code(log['full_context'], language='text')

            # System prompt
            with st.expander("🔧 View System Prompt"):
                st.code(log['system_prompt'], language='text')

            # User profile if available
            if log.get('user_profile'):
                with st.expander("👤 User Profile"):
                    st.json(log['user_profile'])

            # Error message if failed
            if log['status'] != 'success' and log.get('error_message'):
                st.error(f"**Error:** {log['error_message']}")

st.markdown("---")

# ============ MANAGEMENT ============
st.markdown("## 🗑️ Log Management")

col1, col2, col3 = st.columns(3)

with col1:
    days_to_keep = st.number_input(
        "Delete logs older than (days)",
        min_value=1,
        max_value=365,
        value=30
    )

    if st.button("🗑️ Delete Old Logs"):
        deleted = repo.delete_old_logs(days=days_to_keep)
        st.success(f"✅ Deleted {deleted} logs older than {days_to_keep} days")
        st.rerun()

with col2:
    st.write("")  # Spacing

with col3:
    if st.button("🗑️ Clear All Logs", type="secondary"):
        deleted = repo.clear_all_logs()
        st.success(f"✅ Cleared all {deleted} query logs")
        st.rerun()

st.markdown("---")

# ============ HELP ============
with st.expander("ℹ️ What are Query Logs?"):
    st.markdown("""
    ### Query Logs Track Every Assistant Query

    **What's Logged:**
    - User's question
    - Visas sent as context
    - General content sent as context
    - Full formatted context string (exactly what the LLM saw)
    - System prompt used
    - LLM's response
    - Response time, tokens, model used

    **Why This Matters:**
    - **Debugging:** See exactly why the LLM gave a specific answer
    - **Quality Control:** Verify the right context was retrieved
    - **Audit Trail:** Track what information was provided
    - **Optimization:** Identify slow queries or context issues

    **Use Cases:**
    1. **"Why did the LLM say X?"** → Check the context - was the right info sent?
    2. **"The answer was wrong"** → See if relevant visas/content were retrieved
    3. **"It's too slow"** → Check response times and optimize
    4. **"Compliance audit"** → Full trail of what was told to clients

    **Privacy:**
    - Logs are stored locally in your database
    - User profiles are optional and only logged if provided
    - You can delete old logs or clear all logs at any time
    """)

with st.expander("💡 Tips for Using Query Logs"):
    st.markdown("""
    **Finding Issues:**
    - Use search to find specific queries
    - Filter by "Error" to see failed queries
    - Check "Full Formatted Context" to see exactly what the LLM received

    **Improving Answers:**
    - If wrong info was given, check if the right visas were retrieved
    - If answer is incomplete, check if all relevant content was included
    - Compare "Enhanced" vs "Basic" retrieval methods

    **Managing Logs:**
    - Query logs can grow large - delete old logs periodically
    - Keep logs for compliance (30-90 days typical)
    - Export important queries before deleting
    """)
