from typing import Dict, List, Optional
from datetime import datetime
import asyncio
from backend.planning.error_handler import ErrorHandler
from backend.planning.planner import PlanningEngine

class MultiAgentCoordinator:
    """Coordinates work between multiple agents"""
    
    def __init__(self):
        self.agents: Dict = {}
        self.conversation_log: List[Dict] = []
        self.error_handler = ErrorHandler()
        self.planner = PlanningEngine()
        self.agent_colors = {
            "Claude": "#FF6B6B",
            "Grok": "#4ECDC4",
            "GPT": "#45B7D1",
            "Orchestrator": "#FFA502"
        }
    
    def register_agent(self, agent):
        """Register agent in system"""
        self.agents[agent.name] = agent
        print(f"✅ Agent '{agent.name}' registered (Model: {agent.model_id})")
    
    async def send_message_to_agent(self, agent_name: str, message: str) -> str:
        """Send message to specific agent"""
        if agent_name not in self.agents:
            return f"❌ Agent '{agent_name}' not found. Available: {list(self.agents.keys())}"
        
        try:
            agent = self.agents[agent_name]
            response = await agent.send_message(message)
            
            # Log conversation
            self.conversation_log.append({
                "timestamp": datetime.now().isoformat(),
                "agent": agent_name,
                "message": message,
                "response": response,
                "status": "success"
            })
            
            return response
        
        except Exception as e:
            error_info = {
                "timestamp": datetime.now().isoformat(),
                "agent": agent_name,
                "message": message,
                "error": str(e),
                "status": "error"
            }
            self.conversation_log.append(error_info)
            
            # Try to recover
            recovery = await self.error_handler.handle_error(
                agent_name,
                str(e),
                self
            )
            return recovery
    
    async def broadcast_message(self, message: str) -> Dict[str, str]:
        """Send message to all agents"""
        results = {}
        tasks = []
        
        for agent_name in self.agents.keys():
            task = self.send_message_to_agent(agent_name, message)
            tasks.append((agent_name, task))
        
        for agent_name, task in tasks:
            results[agent_name] = await task
        
        return results
    
    async def execute_task(self, task: str, constraints: Optional[Dict] = None) -> Dict:
        """Execute task using planned strategy"""
        print(f"\n🎯 Executing task: {task}")
        
        # Create plan
        plan = await self.planner.create_plan(
            task=task,
            available_agents=list(self.agents.keys()),
            constraints=constraints or {}
        )
        
        # Execute steps
        results = {"task": task, "steps": [], "final_response": None}
        context = {}
        
        for step in plan.get("steps", []):
            print(f"\n  → {step['agent']}: {step['action']}")
            
            response = await self.send_message_to_agent(
                step["agent"],
                step["action"]
            )
            
            results["steps"].append({
                "agent": step["agent"],
                "action": step["action"],
                "response": response
            })
            
            context[step["agent"]] = response
        
        # Get final summary
        if self.agents:
            first_agent = list(self.agents.keys())[0]
            final_response = await self.send_message_to_agent(
                first_agent,
                f"Based on all the above, provide a final summary for: {task}"
            )
            results["final_response"] = final_response
        
        return results
    
    async def agent_discussion(self, topic: str, num_turns: int = 3) -> List[Dict]:
        """Run discussion between agents"""
        print(f"\n💬 Starting discussion on: {topic}\n")
        
        discussion = []
        current_message = f"Let's discuss: {topic}. Please share your thoughts."
        agent_list = list(self.agents.keys())
        
        for turn in range(num_turns):
            print(f"--- Round {turn + 1} ---")
            
            for agent_name in agent_list:
                response = await self.send_message_to_agent(
                    agent_name,
                    current_message
                )
                
                discussion.append({
                    "turn": turn + 1,
                    "agent": agent_name,
                    "message": current_message,
                    "response": response
                })
                
                print(f"{agent_name}: {response[:80]}...\n")
                current_message = response
        
        return discussion
    
    def get_logs(self, limit: Optional[int] = None) -> List[Dict]:
        """Get conversation logs"""
        if limit:
            return self.conversation_log[-limit:]
        return self.conversation_log
    
    def get_agent_status(self) -> Dict:
        """Get status of all agents"""
        status = {}
        for name, agent in self.agents.items():
            status[name] = agent.get_info()
        return status