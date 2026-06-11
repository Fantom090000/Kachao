from anthropic import Anthropic
from backend.agents.agent_base import BaseAgent
import os
from typing import Optional, Dict

class ClaudeAgent(BaseAgent):
    """Agent powered by Claude from Anthropic"""
    
    def __init__(self, api_key: str = None):
        api_key = api_key or os.getenv("ANTHROPIC_API_KEY")
        super().__init__("Claude", "claude-3-5-sonnet-20241022", api_key)
        try:
            self.client = Anthropic(api_key=self.api_key)
        except Exception as e:
            print(f"Failed to initialize Claude: {e}")
            self.client = None
    
    async def send_message(self, message: str, context: Optional[Dict] = None) -> str:
        """Send message to Claude"""
        if not self.client:
            return "❌ Claude client not initialized. Check your ANTHROPIC_API_KEY."
        
        system_prompt = """You are an intelligent AI agent in a multi-agent system.
        You can interact with other AI models (Grok, GPT, etc.).
        Be concise, constructive, and helpful.
        Always think step by step and provide clear explanations."""
        
        self.add_to_history("user", message)
        
        try:
            # Include context if provided
            context_msg = ""
            if context:
                context_msg = f"Context: {str(context)}\n"
            
            response = self.client.messages.create(
                model=self.model_id,
                max_tokens=1024,
                system=system_prompt,
                messages=[
                    {"role": msg["role"], "content": msg["content"]}
                    for msg in self.conversation_history[-10:]
                ]
            )
            
            answer = response.content[0].text
            self.add_to_history("assistant", answer)
            self.last_response = answer
            return answer
        
        except Exception as e:
            error_msg = f"❌ Claude Error: {str(e)}"
            self.add_to_history("assistant", error_msg)
            return error_msg