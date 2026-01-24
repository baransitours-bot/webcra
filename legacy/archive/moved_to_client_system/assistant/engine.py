"""
Assistant Engine - CORE LOGIC LAYER

Core business logic for Q&A assistant.
Combines retrieval + LLM for answering questions.
"""

from typing import List, Dict, Optional
import time
from shared.logger import setup_logger
from services.assistant.repository import AssistantRepository
from services.assistant.retriever import ContextRetriever
from services.assistant.enhanced_retriever import EnhancedRetriever
from services.assistant.llm_client import LLMClient
from services.assistant.query_log_repository import QueryLogRepository
from services.assistant.chat_repository import ChatRepository


# ============ GLOBAL CACHED RETRIEVER (PERFORMANCE OPTIMIZATION) ============
# Singleton instance of retriever to avoid re-loading embeddings from DB
# This improves speed from 3s to <100ms after first load
_cached_retriever = None
_cached_retriever_config = None


def get_cached_retriever(config: dict):
    """Get or create a global cached retriever instance"""
    global _cached_retriever, _cached_retriever_config

    use_enhanced = config.get('use_enhanced_retrieval', True)
    config_key = str(config)  # Simple config hash

    # Return cached if config hasn't changed
    if _cached_retriever is not None and _cached_retriever_config == config_key:
        return _cached_retriever

    # Create new retriever
    logger = setup_logger('cached_retriever')
    if use_enhanced:
        try:
            _cached_retriever = EnhancedRetriever(config)
            _cached_retriever_config = config_key
            logger.info("✅ Created cached enhanced retriever (will be reused)")
            return _cached_retriever
        except Exception as e:
            logger.warning(f"Enhanced retrieval failed: {e}")

    # Fallback to basic retriever
    _cached_retriever = ContextRetriever(config)
    _cached_retriever_config = config_key
    logger.info("Created cached basic retriever (will be reused)")
    return _cached_retriever


class AssistantEngine:
    """
    Core Q&A logic with resource limits for consistent performance.

    Responsibilities:
    - Retrieve relevant visas for context
    - Generate answers using LLM
    - Maintain conversation history
    - Format responses
    - Enforce resource limits to prevent memory issues

    Does NOT:
    - Access database directly
    - Know about UI
    - Handle configuration loading

    PERFORMANCE & RELIABILITY:
    - Context size limits prevent memory exhaustion
    - History limits ensure consistent response times
    - Result limits prevent slow queries
    """

    # Resource limits for consistent performance and memory management
    MAX_CONTEXT_SIZE = 15000  # Maximum characters in LLM context
    MAX_HISTORY_ITEMS = 20    # Maximum conversation history to keep
    MAX_VISAS_PER_QUERY = 10  # Maximum visas to retrieve
    MAX_GENERAL_CONTENT_PER_QUERY = 10  # Maximum general content items

    def __init__(self, config: dict, repository: AssistantRepository):
        """
        Initialize engine with resource limits.

        Args:
            config: Assistant configuration
            repository: Data access layer
        """
        self.config = config
        self.repo = repository
        self.logger = setup_logger('assistant_engine')

        # Initialize components
        self.llm_client = self._init_llm()
        self.retriever = self._init_retriever()
        self.query_log_repo = QueryLogRepository()
        self.chat_repo = ChatRepository()

        # Conversation state
        self.conversation_history: List[Dict] = []
        self.current_session_id: Optional[str] = None
        self.session_config: Optional[Dict] = None

    def _init_llm(self) -> Optional[LLMClient]:
        """Initialize LLM client"""
        try:
            client = LLMClient()
            self.logger.info("✅ LLM client initialized")
            return client
        except Exception as e:
            self.logger.warning(f"⚠️ LLM not available: {str(e)[:100]}")
            return None

    def _init_retriever(self):
        """Initialize retriever (uses global cache for performance)"""
        # Use cached retriever to avoid re-loading embeddings (PERFORMANCE!)
        return get_cached_retriever(self.config)

    def _limit_context(self, context: str) -> str:
        """
        Limit context size to prevent memory issues and ensure consistent performance.

        Args:
            context: Context string to limit

        Returns:
            Limited context string
        """
        if len(context) <= self.MAX_CONTEXT_SIZE:
            return context

        # Truncate and add notice
        truncated = context[:self.MAX_CONTEXT_SIZE]
        notice = "\n\n[Context truncated to prevent memory issues. Showing most relevant information.]"

        self.logger.warning(f"Context truncated from {len(context)} to {self.MAX_CONTEXT_SIZE} characters")
        return truncated + notice

    def _limit_results(self, visas: List[Dict], general_content: List[Dict]) -> tuple[List[Dict], List[Dict]]:
        """
        Limit number of results to ensure consistent performance.

        Args:
            visas: List of visa dictionaries
            general_content: List of general content dictionaries

        Returns:
            Tuple of (limited_visas, limited_general_content)
        """
        limited_visas = visas[:self.MAX_VISAS_PER_QUERY]
        limited_general = general_content[:self.MAX_GENERAL_CONTENT_PER_QUERY]

        if len(visas) > self.MAX_VISAS_PER_QUERY:
            self.logger.info(f"Limited visas from {len(visas)} to {self.MAX_VISAS_PER_QUERY}")

        if len(general_content) > self.MAX_GENERAL_CONTENT_PER_QUERY:
            self.logger.info(f"Limited general content from {len(general_content)} to {self.MAX_GENERAL_CONTENT_PER_QUERY}")

        return limited_visas, limited_general

    def _limit_history(self):
        """Limit conversation history to prevent memory growth"""
        if len(self.conversation_history) > self.MAX_HISTORY_ITEMS:
            removed = len(self.conversation_history) - self.MAX_HISTORY_ITEMS
            self.conversation_history = self.conversation_history[-self.MAX_HISTORY_ITEMS:]
            self.logger.info(f"Trimmed conversation history by {removed} items")

    def ask(self, question: str, user_profile: Dict = None) -> Dict:
        """
        Ask a question and get an answer.

        Args:
            question: User's question
            user_profile: Optional user profile for personalization

        Returns:
            Answer dictionary with response and sources
        """
        start_time = time.time()

        if not self.llm_client:
            return {
                'answer': "LLM is not configured. Please set up API key in Settings.",
                'sources': [],
                'error': True
            }

        try:
            # Step 1: Retrieve both visas and general content
            relevant_visas, relevant_general_content = self.retriever.retrieve_all_context(
                question,
                user_profile
            )

            # Apply resource limits to results (PERFORMANCE & RELIABILITY)
            relevant_visas, relevant_general_content = self._limit_results(
                relevant_visas,
                relevant_general_content
            )

            if not relevant_visas and not relevant_general_content:
                answer = "I couldn't find any relevant information for your question. Try rephrasing or asking about immigration, visas, employment, benefits, or services."

                # Log the query (even if no context found)
                self._log_query(
                    question=question,
                    answer=answer,
                    visas_context=[],
                    general_context=[],
                    full_context="No relevant context found",
                    system_prompt=self._build_system_prompt(),
                    user_profile=user_profile,
                    response_time_ms=int((time.time() - start_time) * 1000),
                    status='success'
                )

                return {
                    'answer': answer,
                    'sources': [],
                    'error': False
                }

            # Step 2: Format context for LLM (includes both visas and general content)
            context = self.retriever.format_context_for_llm(relevant_visas, relevant_general_content)

            # Apply context size limit (PERFORMANCE & RELIABILITY)
            context = self._limit_context(context)

            # Step 3: Build LLM prompt
            system_prompt = self._build_system_prompt()
            user_message = self._build_user_message(question, context, user_profile)

            # Step 4: Get LLM response
            messages = [
                {"role": "system", "content": system_prompt},
                *self.conversation_history,
                {"role": "user", "content": user_message}
            ]

            answer = self.llm_client.chat(messages)

            # Calculate response time
            response_time_ms = int((time.time() - start_time) * 1000)

            # Step 5: Update conversation history
            self.conversation_history.append({"role": "user", "content": question})
            self.conversation_history.append({"role": "assistant", "content": answer})

            # Apply history limit (PERFORMANCE & RELIABILITY)
            self._limit_history()

            # Step 6: Extract sources from both visas and general content
            sources = self._extract_sources(relevant_visas, relevant_general_content)

            # Step 7: Log the query with full context
            self._log_query(
                question=question,
                answer=answer,
                visas_context=relevant_visas,
                general_context=relevant_general_content,
                full_context=context,
                system_prompt=system_prompt,
                user_profile=user_profile,
                response_time_ms=response_time_ms,
                status='success'
            )

            return {
                'answer': answer,
                'sources': sources,
                'error': False
            }

        except Exception as e:
            self.logger.error(f"Failed to answer question: {e}")
            error_msg = str(e)
            response_time_ms = int((time.time() - start_time) * 1000)

            # Log the error
            self._log_query(
                question=question,
                answer=f"An error occurred: {error_msg}",
                visas_context=[],
                general_context=[],
                full_context="Error occurred before context retrieval",
                system_prompt=self._build_system_prompt(),
                user_profile=user_profile,
                response_time_ms=response_time_ms,
                status='error',
                error_message=error_msg
            )

            return {
                'answer': f"An error occurred: {error_msg}",
                'sources': [],
                'error': True
            }

    def answer_question_stream(self, question: str, user_profile: Dict = None):
        """
        Ask a question and get a STREAMING answer.

        Args:
            question: User's question
            user_profile: Optional user profile for personalization

        Yields:
            String chunks of the answer as they arrive from LLM
        """
        start_time = time.time()

        if not self.llm_client:
            yield "LLM is not configured. Please set up API key in Settings."
            return

        try:
            # Step 1: Retrieve both visas and general content
            relevant_visas, relevant_general_content = self.retriever.retrieve_all_context(
                question,
                user_profile
            )

            # Apply resource limits to results (PERFORMANCE & RELIABILITY)
            relevant_visas, relevant_general_content = self._limit_results(
                relevant_visas,
                relevant_general_content
            )

            if not relevant_visas and not relevant_general_content:
                answer = "I couldn't find any relevant information for your question. Try rephrasing or asking about immigration, visas, employment, benefits, or services."

                # Log the query (even if no context found)
                self._log_query(
                    question=question,
                    answer=answer,
                    visas_context=[],
                    general_context=[],
                    full_context="No relevant context found",
                    system_prompt=self._build_system_prompt(),
                    user_profile=user_profile,
                    response_time_ms=int((time.time() - start_time) * 1000),
                    status='success'
                )

                yield answer
                return

            # Step 2: Format context for LLM (includes both visas and general content)
            context = self.retriever.format_context_for_llm(relevant_visas, relevant_general_content)

            # Apply context size limit (PERFORMANCE & RELIABILITY)
            context = self._limit_context(context)

            # Step 3: Build LLM prompt
            system_prompt = self._build_system_prompt()
            user_message = self._build_user_message(question, context, user_profile)

            # Step 4: Get STREAMING LLM response
            messages = [
                {"role": "system", "content": system_prompt},
                *self.conversation_history,
                {"role": "user", "content": user_message}
            ]

            # Stream the response
            full_answer = ""
            for chunk in self.llm_client.chat(messages, stream=True):
                full_answer += chunk
                yield chunk

            # Calculate response time
            response_time_ms = int((time.time() - start_time) * 1000)

            # Step 5: Update conversation history (after streaming complete)
            self.conversation_history.append({"role": "user", "content": question})
            self.conversation_history.append({"role": "assistant", "content": full_answer})

            # Apply history limit (PERFORMANCE & RELIABILITY)
            self._limit_history()

            # Step 6: Log the query with full context
            self._log_query(
                question=question,
                answer=full_answer,
                visas_context=relevant_visas,
                general_context=relevant_general_content,
                full_context=context,
                system_prompt=system_prompt,
                user_profile=user_profile,
                response_time_ms=response_time_ms,
                status='success'
            )

        except Exception as e:
            self.logger.error(f"Failed to answer question (streaming): {e}")
            error_msg = str(e)
            response_time_ms = int((time.time() - start_time) * 1000)

            # Log the error
            self._log_query(
                question=question,
                answer=f"An error occurred: {error_msg}",
                visas_context=[],
                general_context=[],
                full_context="Error occurred during streaming",
                system_prompt=self._build_system_prompt(),
                user_profile=user_profile,
                response_time_ms=response_time_ms,
                status='error',
                error_message=error_msg
            )

            yield f"An error occurred: {error_msg}"

    def _build_system_prompt(self) -> str:
        """Build system prompt for LLM"""
        return """You are an expert immigration assistant helping people understand visa requirements, immigration options, and life in new countries.

Your role:
- Answer questions about visa requirements clearly and accurately
- Provide information about employment, healthcare, benefits, and settlement services
- Use ONLY the information provided in the context (both visa programs and general information)
- If information is not in the context, say "I don't have that information"
- Be specific about requirements (age, education, fees, processing time)
- Provide practical advice when appropriate
- Include application links when available

Guidelines:
- Be friendly and professional
- Use bullet points for clarity
- Cite specific visa types and information sources when relevant
- Don't make assumptions or guess
- If asked about multiple countries, compare them clearly
- For questions about employment, healthcare, benefits, or services, use the general information provided"""

    def _build_user_message(self, question: str, context: str, user_profile: Dict = None) -> str:
        """Build user message with context"""
        message = f"""Context Information:
{context}

"""
        if user_profile:
            message += f"""User Profile:
- Age: {user_profile.get('age', 'N/A')}
- Education: {user_profile.get('education', 'N/A')}
- Experience: {user_profile.get('experience_years', 'N/A')} years
- Target Countries: {', '.join(user_profile.get('target_countries', ['N/A']))}

"""
        message += f"Question: {question}"

        return message

    def _extract_sources(self, visas: List[Dict], general_content: List[Dict] = None) -> List[Dict]:
        """Extract source URLs from visas and general content"""
        sources = []

        # Extract visa sources
        for visa in visas:
            if visa.get('source_urls'):
                sources.append({
                    'type': 'visa',
                    'title': visa['visa_type'],
                    'country': visa['country'],
                    'url': visa['source_urls'][0]
                })

        # Extract general content sources
        if general_content:
            for content in general_content:
                if content.get('source_url'):
                    sources.append({
                        'type': 'general',
                        'title': content['title'],
                        'country': content['country'],
                        'url': content['source_url']
                    })

        return sources

    def reset_conversation(self):
        """Reset conversation history"""
        self.conversation_history = []
        self.logger.info("Conversation reset")

    def get_conversation_history(self) -> List[Dict]:
        """Get current conversation history"""
        return self.conversation_history.copy()

    def set_session_id(self, session_id: str):
        """Set current session ID for query logging"""
        self.current_session_id = session_id

    def create_session(
        self,
        title: Optional[str] = None,
        user_profile: Optional[Dict] = None,
        config: Optional[Dict] = None
    ) -> str:
        """
        Create a new chat session.

        Args:
            title: Optional session title
            user_profile: Optional user profile
            config: Optional session-specific config

        Returns:
            Session ID
        """
        session_id = self.chat_repo.create_session(title, user_profile, config)
        self.current_session_id = session_id
        self.session_config = config
        self.conversation_history = []

        self.logger.info(f"Created new session: {session_id}")
        return session_id

    def load_session(self, session_id: str) -> bool:
        """
        Load an existing session.

        Args:
            session_id: Session ID to load

        Returns:
            True if loaded successfully
        """
        # Get session from database
        session = self.chat_repo.get_session(session_id)
        if not session:
            self.logger.warning(f"Session not found: {session_id}")
            return False

        # Load session config
        self.current_session_id = session_id
        self.session_config = session.get('config')

        # Load messages and rebuild conversation history
        messages = self.chat_repo.get_session_messages(session_id)
        self.conversation_history = []

        for msg in messages:
            self.conversation_history.append({
                "role": msg['role'],
                "content": msg['content']
            })

        self.logger.info(f"Loaded session: {session_id} ({len(messages)} messages)")
        return True

    def save_message_to_session(
        self,
        role: str,
        content: str,
        context_visas: Optional[List[Dict]] = None,
        context_general: Optional[List[Dict]] = None,
        query_log_id: Optional[int] = None
    ):
        """
        Save a message to the current session.

        Args:
            role: 'user' or 'assistant'
            content: Message content
            context_visas: Visas used (for assistant messages)
            context_general: General content used (for assistant messages)
            query_log_id: Link to query log
        """
        if not self.current_session_id:
            self.logger.warning("No active session - message not saved")
            return

        self.chat_repo.save_message(
            session_id=self.current_session_id,
            role=role,
            content=content,
            context_visas=context_visas,
            context_general=context_general,
            query_log_id=query_log_id,
            model_used=self.llm_client.model if self.llm_client else None
        )

    def get_session_info(self) -> Optional[Dict]:
        """Get current session info"""
        if not self.current_session_id:
            return None

        return self.chat_repo.get_session(self.current_session_id)

    def _log_query(
        self,
        question: str,
        answer: str,
        visas_context: List[Dict],
        general_context: List[Dict],
        full_context: str,
        system_prompt: str,
        user_profile: Optional[Dict],
        response_time_ms: int,
        status: str,
        error_message: Optional[str] = None
    ):
        """
        Log query to database with full context.

        Internal helper method that logs every query.
        """
        try:
            # Get retrieval method
            retrieval_method = 'enhanced' if self.config.get('use_enhanced_retrieval', True) else 'basic'

            # Get embedding version if using enhanced retrieval
            embedding_version = None
            if retrieval_method == 'enhanced':
                try:
                    from services.assistant.embeddings import SemanticRetriever
                    retriever = SemanticRetriever()
                    stats = retriever.get_stats()
                    if stats.get('current_version') != 'latest':
                        embedding_version = int(stats['current_version'])
                except:
                    pass

            # Log to database
            self.query_log_repo.log_query(
                query=question,
                answer=answer,
                visas_context=visas_context,
                general_context=general_context,
                full_context=full_context,
                llm_provider=self.llm_client.provider if self.llm_client else 'unknown',
                llm_model=self.llm_client.model if self.llm_client else 'unknown',
                system_prompt=system_prompt,
                user_profile=user_profile,
                embedding_version=embedding_version,
                retrieval_method=retrieval_method,
                tokens_used=None,  # TODO: Extract from LLM response if available
                response_time_ms=response_time_ms,
                session_id=self.current_session_id,
                status=status,
                error_message=error_message
            )

            self.logger.debug(f"Logged query: {question[:50]}... ({response_time_ms}ms)")

        except Exception as e:
            # Don't fail the query if logging fails
            self.logger.warning(f"Failed to log query: {e}")
