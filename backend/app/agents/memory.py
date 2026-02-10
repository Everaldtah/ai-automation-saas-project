from typing import List, Dict, Any, Optional
from datetime import datetime
import json
import hashlib
import logging

from sqlalchemy.orm import Session
from app.models.models import ActivityLog
from app.core.config import settings

logger = logging.getLogger(__name__)


class AgentMemory:
    """Long-term memory system for the AI agent using vector DB + Redis cache"""

    def __init__(self):
        self._chroma_client = None
        self._collection = None
        self._embedding_model = None
        self._redis_client = None
        self._initialized = False

    def _ensure_initialized(self):
        """Lazy initialization to avoid startup crashes if services are unavailable"""
        if self._initialized:
            return

        # Initialize embedding model
        try:
            from sentence_transformers import SentenceTransformer
            self._embedding_model = SentenceTransformer('all-MiniLM-L6-v2')
        except Exception as e:
            logger.warning(f"Could not load embedding model: {e}")
            self._embedding_model = None

        # Initialize ChromaDB for vector storage
        try:
            import chromadb
            self._chroma_client = chromadb.PersistentClient(path="./chroma_db")
            self._collection = self._chroma_client.get_or_create_collection(
                name="agent_memory",
                metadata={"hnsw:space": "cosine"}
            )
        except Exception as e:
            logger.warning(f"Could not initialize ChromaDB: {e}")
            self._chroma_client = None
            self._collection = None

        # Initialize Redis for short-term cache
        try:
            import redis as redis_lib
            self._redis_client = redis_lib.from_url(
                settings.redis_url, decode_responses=True,
                socket_connect_timeout=3
            )
            self._redis_client.ping()
        except Exception as e:
            logger.warning(f"Could not connect to Redis: {e}")
            self._redis_client = None

        self._initialized = True

    def add_memory(
        self,
        user_id: int,
        content: str,
        memory_type: str = "general",
        metadata: Optional[Dict[str, Any]] = None
    ) -> str:
        """Add a new memory entry"""
        self._ensure_initialized()

        memory_id = hashlib.md5(
            f"{user_id}:{content}:{datetime.utcnow().isoformat()}".encode()
        ).hexdigest()

        # Store in ChromaDB
        if self._collection and self._embedding_model:
            try:
                embedding = self._embedding_model.encode(content).tolist()

                # ChromaDB metadata values must be str, int, float, or bool
                safe_metadata = {
                    "user_id": str(user_id),
                    "type": memory_type,
                    "created_at": datetime.utcnow().isoformat(),
                }
                if metadata:
                    for k, v in metadata.items():
                        if isinstance(v, (str, int, float, bool)):
                            safe_metadata[k] = v
                        else:
                            safe_metadata[k] = str(v)

                self._collection.add(
                    ids=[memory_id],
                    embeddings=[embedding],
                    documents=[content],
                    metadatas=[safe_metadata]
                )
            except Exception as e:
                logger.error(f"Failed to store memory in ChromaDB: {e}")

        # Also cache in Redis for quick access
        if self._redis_client:
            try:
                cache_key = f"memory:{user_id}:{memory_id}"
                self._redis_client.setex(
                    cache_key,
                    86400,  # 24 hours
                    json.dumps({
                        "content": content,
                        "type": memory_type,
                        "metadata": metadata
                    }, default=str)
                )
            except Exception as e:
                logger.warning(f"Failed to cache memory in Redis: {e}")

        return memory_id

    def search_memories(
        self,
        user_id: int,
        query: str,
        memory_type: Optional[str] = None,
        n_results: int = 5
    ) -> List[Dict[str, Any]]:
        """Search memories by semantic similarity"""
        self._ensure_initialized()

        if not self._collection or not self._embedding_model:
            return []

        try:
            query_embedding = self._embedding_model.encode(query).tolist()

            where_filter = {"user_id": str(user_id)}
            if memory_type:
                where_filter["type"] = memory_type

            results = self._collection.query(
                query_embeddings=[query_embedding],
                n_results=n_results,
                where=where_filter
            )

            memories = []
            if results['ids'] and results['ids'][0]:
                for i, memory_id in enumerate(results['ids'][0]):
                    memories.append({
                        "id": memory_id,
                        "content": results['documents'][0][i],
                        "metadata": results['metadatas'][0][i],
                        "distance": results['distances'][0][i] if results.get('distances') else None
                    })

            return memories
        except Exception as e:
            logger.error(f"Failed to search memories: {e}")
            return []

    def get_recent_memories(
        self,
        user_id: int,
        memory_type: Optional[str] = None,
        limit: int = 10
    ) -> List[Dict[str, Any]]:
        """Get most recent memories"""
        self._ensure_initialized()

        if not self._collection:
            return []

        try:
            where_filter = {"user_id": str(user_id)}
            if memory_type:
                where_filter["type"] = memory_type

            results = self._collection.get(
                where=where_filter,
                limit=limit,
                include=["documents", "metadatas"]
            )

            memories = []
            if results['ids']:
                for i, memory_id in enumerate(results['ids']):
                    memories.append({
                        "id": memory_id,
                        "content": results['documents'][i],
                        "metadata": results['metadatas'][i]
                    })

            memories.sort(
                key=lambda x: x['metadata'].get('created_at', ''),
                reverse=True
            )

            return memories
        except Exception as e:
            logger.error(f"Failed to get recent memories: {e}")
            return []

    def delete_memory(self, memory_id: str) -> bool:
        """Delete a specific memory"""
        self._ensure_initialized()
        try:
            if self._collection:
                self._collection.delete(ids=[memory_id])
            return True
        except Exception:
            return False

    def clear_user_memories(self, user_id: int) -> bool:
        """Clear all memories for a user"""
        self._ensure_initialized()
        try:
            if self._collection:
                self._collection.delete(where={"user_id": str(user_id)})
            return True
        except Exception:
            return False

    def get_context_for_task(
        self,
        user_id: int,
        task_description: str,
        db: Session
    ) -> str:
        """Get relevant context for a task from memory and recent activities"""
        relevant_memories = self.search_memories(user_id, task_description, n_results=3)

        recent_activities = db.query(ActivityLog).filter(
            ActivityLog.user_id == user_id
        ).order_by(
            ActivityLog.created_at.desc()
        ).limit(5).all()

        context_parts = []

        if relevant_memories:
            context_parts.append("## Relevant Past Information:")
            for mem in relevant_memories:
                context_parts.append(f"- {mem['content']}")

        if recent_activities:
            context_parts.append("\n## Recent Activities:")
            for act in recent_activities:
                context_parts.append(f"- {act.activity_type}: {act.description}")

        return "\n".join(context_parts) if context_parts else ""


# Global memory instance (lazy-initialized)
agent_memory = AgentMemory()
