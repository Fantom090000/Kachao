from fastapi import FastAPI, WebSocket, HTTPException, Depends
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from contextlib import asynccontextmanager
import asyncio
import json
from typing import Dict, List
import os
from dotenv import load_dotenv

from backend.agents.claude_agent import ClaudeAgent
from backend.agents.grok_agent import GrokAgent
from backend.agents.gpt_agent import GPTAgent
from backend.orchestrator.coordinator import MultiAgentCoordinator
from backend.planning.planner import PlanningEngine
from backend.models.schemas import (
    AgentConfig, TaskRequest, MessageRequest, 
    PlanRequest, ExecutionResult
)

load_dotenv()

# Global instances
coordinator: MultiAgentCoordinator = None
planner: PlanningEngine = None
active_connections: Dict[str, WebSocket] = {}

@asynccontextmanager
async def lifespan(app: FastAPI):
    # Startup
    global coordinator, planner
    print("🚀 Initializing Kachao Multi-Agent System...")
    
    coordinator = MultiAgentCoordinator()
    planner = PlanningEngine()
    
    # Register default agents
    try:
        claude = ClaudeAgent()
        coordinator.register_agent(claude)
        print("✅ Claude agent registered")
    except Exception as e:
        print(f"⚠️ Claude agent failed to load: {e}")
    
    try:
        grok = GrokAgent()
        coordinator.register_agent(grok)
        print("✅ Grok agent registered")
    except Exception as e:
        print(f"⚠️ Grok agent failed to load: {e}")
    
    try:
        gpt = GPTAgent()
        coordinator.register_agent(gpt)
        print("✅ GPT agent registered")
    except Exception as e:
        print(f"⚠️ GPT agent failed to load: {e}")
    
    print("🎯 Kachao System Ready!")
    
    yield
    
    # Shutdown
    print("Shutting down Kachao...")
    active_connections.clear()

app = FastAPI(
    title="Kachao - Multi-Agent AI Orchestrator",
    description="Web platform for managing multiple AI agents with planning engine",
    version="1.0.0",
    lifespan=lifespan
)

# CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# ==================== REST API ENDPOINTS ====================

@app.get("/api/health")
async def health_check():
    """Health check endpoint"""
    return {
        "status": "healthy",
        "agents_count": len(coordinator.agents) if coordinator else 0,
        "message": "Kachao System is running"
    }

@app.get("/api/agents")
async def list_agents():
    """Get list of all registered agents"""
    if not coordinator:
        raise HTTPException(status_code=503, detail="System not initialized")
    
    agents_list = []
    for name, agent in coordinator.agents.items():
        agents_list.append({
            "name": name,
            "model": agent.model_id,
            "status": "online",
            "messages_count": len(agent.conversation_history),
            "last_response": agent.last_response[:100] if agent.last_response else None
        })
    
    return {"agents": agents_list, "total": len(agents_list)}

@app.post("/api/agents/register")
async def register_agent(config: AgentConfig):
    """Register a new agent dynamically"""
    if not coordinator:
        raise HTTPException(status_code=503, detail="System not initialized")
    
    try:
        if config.type == "claude":
            agent = ClaudeAgent(api_key=config.api_key)
        elif config.type == "grok":
            agent = GrokAgent(api_key=config.api_key)
        elif config.type == "gpt":
            agent = GPTAgent(api_key=config.api_key)
        else:
            raise ValueError(f"Unknown agent type: {config.type}")
        
        coordinator.register_agent(agent)
        return {"status": "success", "message": f"Agent {agent.name} registered", "agent": agent.name}
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))

@app.post("/api/message")
async def send_message(request: MessageRequest):
    """Send message to specific agent"""
    if not coordinator:
        raise HTTPException(status_code=503, detail="System not initialized")
    
    try:
        response = await coordinator.send_message_to_agent(
            request.agent_name,
            request.message
        )
        return {
            "status": "success",
            "agent": request.agent_name,
            "message": request.message,
            "response": response
        }
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))

@app.post("/api/broadcast")
async def broadcast_message(request: MessageRequest):
    """Send message to all agents"""
    if not coordinator:
        raise HTTPException(status_code=503, detail="System not initialized")
    
    try:
        responses = await coordinator.broadcast_message(request.message)
        return {
            "status": "success",
            "message": request.message,
            "responses": responses
        }
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))

@app.post("/api/plan")
async def create_plan(request: PlanRequest):
    """Create execution plan for task"""
    if not planner:
        raise HTTPException(status_code=503, detail="Planning engine not initialized")
    
    try:
        plan = await planner.create_plan(
            task=request.task,
            available_agents=list(coordinator.agents.keys()),
            constraints=request.constraints
        )
        return {
            "status": "success",
            "plan": plan,
            "estimated_steps": len(plan.get("steps", []))
        }
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))

@app.post("/api/execute")
async def execute_plan(request: PlanRequest):
    """Execute a planned task"""
    if not coordinator or not planner:
        raise HTTPException(status_code=503, detail="System not initialized")
    
    try:
        result = await coordinator.execute_task(
            task=request.task,
            constraints=request.constraints
        )
        return {
            "status": "success",
            "execution_result": result
        }
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))

@app.get("/api/logs/{agent_name}")
async def get_agent_logs(agent_name: str):
    """Get conversation logs for specific agent"""
    if not coordinator:
        raise HTTPException(status_code=503, detail="System not initialized")
    
    if agent_name not in coordinator.agents:
        raise HTTPException(status_code=404, detail="Agent not found")
    
    agent = coordinator.agents[agent_name]
    return {
        "agent": agent_name,
        "conversation_history": agent.conversation_history,
        "total_messages": len(agent.conversation_history)
    }

@app.delete("/api/agents/{agent_name}/clear")
async def clear_agent_history(agent_name: str):
    """Clear conversation history for agent"""
    if not coordinator:
        raise HTTPException(status_code=503, detail="System not initialized")
    
    if agent_name not in coordinator.agents:
        raise HTTPException(status_code=404, detail="Agent not found")
    
    coordinator.agents[agent_name].clear_history()
    return {"status": "success", "message": f"History cleared for {agent_name}"}

# ==================== WEBSOCKET ====================

@app.websocket("/ws/{client_id}")
async def websocket_endpoint(websocket: WebSocket, client_id: str):
    """WebSocket endpoint for real-time communication"""
    await websocket.accept()
    active_connections[client_id] = websocket
    
    try:
        while True:
            data = await websocket.receive_text()
            message_data = json.loads(data)
            
            if message_data["type"] == "message":
                response = await coordinator.send_message_to_agent(
                    message_data["agent"],
                    message_data["content"]
                )
                
                await websocket.send_json({
                    "type": "response",
                    "agent": message_data["agent"],
                    "content": response,
                    "timestamp": str(__import__('datetime').datetime.now())
                })
            
            elif message_data["type"] == "broadcast":
                responses = await coordinator.broadcast_message(message_data["content"])
                
                await websocket.send_json({
                    "type": "broadcast_response",
                    "responses": responses,
                    "timestamp": str(__import__('datetime').datetime.now())
                })
            
            elif message_data["type"] == "ping":
                await websocket.send_json({"type": "pong", "message": "Connected"})
    
    except Exception as e:
        print(f"WebSocket error: {e}")
    
    finally:
        del active_connections[client_id]

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(
        app,
        host="0.0.0.0",
        port=8000,
        reload=True
    )