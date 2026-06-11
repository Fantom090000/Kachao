from typing import Optional
from datetime import datetime

class ErrorHandler:
    """Handles errors and recovery strategies"""
    
    def __init__(self):
        self.error_history = []
        self.recovery_strategies = {
            "api_key": self._handle_api_key_error,
            "timeout": self._handle_timeout_error,
            "rate_limit": self._handle_rate_limit_error,
            "connection": self._handle_connection_error,
            "invalid_input": self._handle_invalid_input_error
        }
    
    async def handle_error(self, agent_name: str, error: str, coordinator) -> str:
        """Handle agent error and suggest recovery"""
        error_info = {
            "timestamp": datetime.now().isoformat(),
            "agent": agent_name,
            "error": error
        }
        self.error_history.append(error_info)
        
        # Classify error
        error_type = self._classify_error(error)
        
        # Get recovery strategy
        if error_type in self.recovery_strategies:
            recovery = await self.recovery_strategies[error_type](agent_name, error, coordinator)
        else:
            recovery = await self._handle_generic_error(agent_name, error)
        
        return recovery
    
    def _classify_error(self, error: str) -> str:
        """Classify error type"""
        error_lower = error.lower()
        
        if "api key" in error_lower or "authentication" in error_lower:
            return "api_key"
        elif "timeout" in error_lower or "timed out" in error_lower:
            return "timeout"
        elif "rate limit" in error_lower or "429" in error_lower:
            return "rate_limit"
        elif "connection" in error_lower or "network" in error_lower:
            return "connection"
        elif "invalid" in error_lower:
            return "invalid_input"
        else:
            return "generic"
    
    async def _handle_api_key_error(self, agent_name: str, error: str, coordinator) -> str:
        """Handle API key authentication errors"""
        return f"⚠️ {agent_name}: API key issue detected. Please check your credentials in .env file."
    
    async def _handle_timeout_error(self, agent_name: str, error: str, coordinator) -> str:
        """Handle timeout errors"""
        # Try with different agent
        available_agents = list(coordinator.agents.keys())
        if len(available_agents) > 1:
            backup_agent = next((a for a in available_agents if a != agent_name), available_agents[0])
            return f"⚠️ {agent_name} timed out. Trying with {backup_agent}..."
        return f"⚠️ {agent_name}: Request timed out. Please try again."
    
    async def _handle_rate_limit_error(self, agent_name: str, error: str, coordinator) -> str:
        """Handle rate limit errors"""
        available_agents = list(coordinator.agents.keys())
        if len(available_agents) > 1:
            backup_agent = next((a for a in available_agents if a != agent_name), available_agents[0])
            return f"⚠️ {agent_name} rate limited. Switching to {backup_agent}..."
        return f"⚠️ {agent_name}: Rate limit reached. Please wait before retrying."
    
    async def _handle_connection_error(self, agent_name: str, error: str, coordinator) -> str:
        """Handle connection errors"""
        return f"⚠️ {agent_name}: Connection error. Check your internet and try again."
    
    async def _handle_invalid_input_error(self, agent_name: str, error: str, coordinator) -> str:
        """Handle invalid input errors"""
        return f"⚠️ {agent_name}: Invalid input. Please verify your request format."
    
    async def _handle_generic_error(self, agent_name: str, error: str) -> str:
        """Handle generic unknown errors"""
        return f"⚠️ {agent_name}: Unexpected error: {error[:100]}"
    
    def get_error_history(self, limit: Optional[int] = None) -> list:
        """Get error history"""
        if limit:
            return self.error_history[-limit:]
        return self.error_history
    
    def get_error_stats(self) -> dict:
        """Get error statistics"""
        if not self.error_history:
            return {"total_errors": 0}
        
        error_types = {}
        for error_info in self.error_history:
            error_type = self._classify_error(error_info["error"])
            error_types[error_type] = error_types.get(error_type, 0) + 1
        
        return {
            "total_errors": len(self.error_history),
            "by_type": error_types,
            "by_agent": self._count_by_agent()
        }
    
    def _count_by_agent(self) -> dict:
        """Count errors by agent"""
        agent_errors = {}
        for error_info in self.error_history:
            agent = error_info["agent"]
            agent_errors[agent] = agent_errors.get(agent, 0) + 1
        return agent_errors

from typing import Optional