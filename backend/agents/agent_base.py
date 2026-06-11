from abc import ABC, abstractmethod
from typing import Dict, List, Optional
from datetime import datetime

class BaseAgent(ABC):
    """Base class for all AI agents"""
    
    def __init__(self, name: str, model_id: str, api_key: str):
        self.name = name
        self.model_id = model_id
        self.api_key = api_key
        self.conversation_history: List[Dict] = []
        self.last_response = None
        self.created_at = datetime.now()
        self.message_count = 0
    
    @abstractmethod
    async def send_message(self, message: str, context: Optional[Dict] = None) -> str:
        """Send message to agent and get response"""
        pass
    
    def add_to_history(self, role: str, content: str):
        """Add message to conversation history"""
        self.conversation_history.append({
            "role": role,
            "content": content,
            "timestamp": datetime.now().isoformat(),
            "message_id": self.message_count
        })
        if role == "user":
            self.message_count += 1
    
    def get_history(self, limit: int = None) -> List[Dict]:
        """Get conversation history"""
        if limit:
            return self.conversation_history[-limit:]
        return self.conversation_history
    
    def clear_history(self):
        """Clear conversation history"""
        self.conversation_history = []
        self.message_count = 0
    
    def get_info(self) -> Dict:
        """Get agent information"""
        return {
            "name": self.name,
            "model": self.model_id,
            "created_at": self.created_at.isoformat(),
            "message_count": self.message_count,
            "history_size": len(self.conversation_history),
            "last_response": self.last_response[:50] if self.last_response else None
        }