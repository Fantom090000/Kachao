import requests
from backend.agents.agent_base import BaseAgent
import os
from typing import Optional, Dict
import json

class GrokAgent(BaseAgent):
    """Agent powered by Grok from xAI"""
    
    def __init__(self, api_key: str = None):
        api_key = api_key or os.getenv("XAI_API_KEY")
        super().__init__("Grok", "grok-2-vision-1212", api_key)
        self.base_url = "https://api.x.ai/v1"
    
    async def send_message(self, message: str, context: Optional[Dict] = None) -> str:
        """Send message to Grok"""
        if not self.api_key:
            return "❌ Grok API key not configured. Set XAI_API_KEY environment variable."
        
        self.add_to_history("user", message)
        
        try:
            headers = {
                "Authorization": f"Bearer {self.api_key}",
                "Content-Type": "application/json"
            }
            
            # Format messages for API
            messages = []
            for msg in self.conversation_history[-10:]:
                messages.append({
                    "role": msg["role"],
                    "content": msg["content"]
                })
            
            payload = {
                "messages": messages,
                "model": self.model_id,
                "stream": False,
                "temperature": 0.7
            }
            
            response = requests.post(
                f"{self.base_url}/chat/completions",
                headers=headers,
                json=payload,
                timeout=30
            )
            
            if response.status_code == 200:
                answer = response.json()["choices"][0]["message"]["content"]
                self.add_to_history("assistant", answer)
                self.last_response = answer
                return answer
            else:
                error_msg = f"❌ Grok API Error ({response.status_code}): {response.text}"
                self.add_to_history("assistant", error_msg)
                return error_msg
        
        except Exception as e:
            error_msg = f"❌ Grok Error: {str(e)}"
            self.add_to_history("assistant", error_msg)
            return error_msg