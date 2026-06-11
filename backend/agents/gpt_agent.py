from openai import OpenAI
from backend.agents.agent_base import BaseAgent
import os
from typing import Optional, Dict

class GPTAgent(BaseAgent):
    """Agent powered by GPT from OpenAI"""
    
    def __init__(self, api_key: str = None):
        api_key = api_key or os.getenv("OPENAI_API_KEY")
        super().__init__("GPT", "gpt-4-turbo", api_key)
        try:
            self.client = OpenAI(api_key=self.api_key)
        except Exception as e:
            print(f"Failed to initialize GPT: {e}")
            self.client = None
    
    async def send_message(self, message: str, context: Optional[Dict] = None) -> str:
        """Send message to GPT"""
        if not self.client:
            return "❌ GPT client not initialized. Check your OPENAI_API_KEY."
        
        system_prompt = """You are an intelligent AI agent in a multi-agent system.
        You can interact with other AI models (Claude, Grok, etc.).
        Provide clear, concise, and helpful responses.
        Always structure your thoughts clearly."""
        
        self.add_to_history("user", message)
        
        try:
            messages = [
                {"role": msg["role"], "content": msg["content"]}
                for msg in self.conversation_history[-10:]
            ]
            
            response = self.client.chat.completions.create(
                model=self.model_id,
                messages=messages,
                system=system_prompt,
                max_tokens=1024,
                temperature=0.7
            )
            
            answer = response.choices[0].message.content
            self.add_to_history("assistant", answer)
            self.last_response = answer
            return answer
        
        except Exception as e:
            error_msg = f"❌ GPT Error: {str(e)}"
            self.add_to_history("assistant", error_msg)
            return error_msg