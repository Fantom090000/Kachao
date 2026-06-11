from typing import Dict, List, Optional
import json

class PlanningEngine:
    """Creates execution plans for tasks"""
    
    def __init__(self):
        self.task_history = []
        self.strategies = {
            "sequential": self._sequential_strategy,
            "parallel": self._parallel_strategy,
            "hierarchical": self._hierarchical_strategy,
            "adaptive": self._adaptive_strategy
        }
    
    async def create_plan(self, task: str, available_agents: List[str], 
                         constraints: Optional[Dict] = None) -> Dict:
        """Create execution plan for task"""
        constraints = constraints or {}
        strategy = constraints.get("strategy", "adaptive")
        
        if strategy not in self.strategies:
            strategy = "adaptive"
        
        plan = await self.strategies[strategy](task, available_agents, constraints)
        self.task_history.append({"task": task, "plan": plan, "strategy": strategy})
        
        return plan
    
    async def _sequential_strategy(self, task: str, agents: List[str], 
                                  constraints: Dict) -> Dict:
        """Sequential execution: agents work one after another"""
        steps = []
        
        # Analyze task and break into subtasks
        subtasks = self._break_into_subtasks(task)
        
        for i, subtask in enumerate(subtasks):
            agent = agents[i % len(agents)] if agents else "Claude"
            steps.append({
                "step": i + 1,
                "agent": agent,
                "action": f"Process: {subtask}",
                "depends_on": [i] if i > 0 else []
            })
        
        return {
            "strategy": "sequential",
            "task": task,
            "steps": steps,
            "estimated_time": len(steps) * 5,  # 5 seconds per step
            "parallelizable": False
        }
    
    async def _parallel_strategy(self, task: str, agents: List[str], 
                                constraints: Dict) -> Dict:
        """Parallel execution: agents work simultaneously"""
        steps = []
        
        subtasks = self._break_into_subtasks(task)
        
        for i, subtask in enumerate(subtasks):
            if i < len(agents):
                steps.append({
                    "step": i + 1,
                    "agent": agents[i],
                    "action": f"Process: {subtask}",
                    "parallel": True
                })
            else:
                agent = agents[i % len(agents)]
                steps.append({
                    "step": i + 1,
                    "agent": agent,
                    "action": f"Process: {subtask}",
                    "parallel": True
                })
        
        return {
            "strategy": "parallel",
            "task": task,
            "steps": steps,
            "estimated_time": max(3, len(subtasks) // len(agents)) * 5 if agents else 5,
            "parallelizable": True
        }
    
    async def _hierarchical_strategy(self, task: str, agents: List[str], 
                                    constraints: Dict) -> Dict:
        """Hierarchical: coordinator + specialists"""
        steps = []
        
        # Coordinator analyzes task
        coordinator = agents[0] if agents else "Claude"
        steps.append({
            "step": 1,
            "agent": coordinator,
            "action": f"Analyze and plan: {task}",
            "role": "coordinator"
        })
        
        # Specialists execute
        subtasks = self._break_into_subtasks(task)
        for i, subtask in enumerate(subtasks[1:], start=2):
            agent = agents[i % len(agents)] if agents else "Claude"
            steps.append({
                "step": i,
                "agent": agent,
                "action": f"Execute: {subtask}",
                "role": "specialist",
                "depends_on": [1]
            })
        
        return {
            "strategy": "hierarchical",
            "task": task,
            "steps": steps,
            "coordinator": coordinator,
            "specialists": agents[1:] if len(agents) > 1 else [],
            "estimated_time": (len(steps) * 5) - (len(subtasks) - 1) * 3
        }
    
    async def _adaptive_strategy(self, task: str, agents: List[str], 
                                constraints: Dict) -> Dict:
        """Adaptive: automatically choose best approach"""
        # Simple heuristic: complexity-based selection
        task_complexity = self._estimate_complexity(task)
        
        if task_complexity < 3:
            return await self._sequential_strategy(task, agents, constraints)
        elif task_complexity < 6:
            return await self._hierarchical_strategy(task, agents, constraints)
        else:
            return await self._parallel_strategy(task, agents, constraints)
    
    def _break_into_subtasks(self, task: str) -> List[str]:
        """Break task into subtasks"""
        # Simple implementation: split by common keywords
        keywords = [" and ", " then ", ", "]
        subtasks = [task]
        
        for keyword in keywords:
            if keyword in task:
                parts = task.split(keyword)
                subtasks = [p.strip() for p in parts]
                break
        
        return subtasks if subtasks else [task]
    
    def _estimate_complexity(self, task: str) -> int:
        """Estimate task complexity (1-10)"""
        complexity_keywords = {
            "analyze": 3,
            "create": 4,
            "optimize": 5,
            "integrate": 6,
            "complex": 7,
            "debug": 5
        }
        
        score = 1
        for keyword, points in complexity_keywords.items():
            if keyword.lower() in task.lower():
                score = max(score, points)
        
        return min(10, score)