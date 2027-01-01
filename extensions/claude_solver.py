#!/usr/bin/env python3
"""
Claude Solver - Autonomous problem solver using Claude API
Integrates with Akasha to work on threads
"""

import os
import json
import logging
from typing import Dict, List, Optional, Tuple
from datetime import datetime
from pathlib import Path
import anthropic

logger = logging.getLogger(__name__)


class ClaudeSolver:
    """
    Autonomous solver that uses Claude to work on Akasha threads
    """
    
    def __init__(self, 
                 api_key: Optional[str] = None,
                 model: str = "claude-sonnet-4-20250514",
                 max_tokens: int = 4096):
        """
        Initialize Claude solver
        
        Args:
            api_key: Anthropic API key (or from ANTHROPIC_API_KEY env var)
            model: Claude model to use
            max_tokens: Maximum tokens per response
        """
        self.api_key = api_key or os.environ.get("ANTHROPIC_API_KEY")
        if not self.api_key:
            raise ValueError("No API key provided. Set ANTHROPIC_API_KEY or pass api_key")
        
        self.client = anthropic.Anthropic(api_key=self.api_key)
        self.model = model
        self.max_tokens = max_tokens
        
        # Solver stats
        self.problems_solved = 0
        self.total_tokens_used = 0
        self.solutions_generated = 0
        
        logger.info(f"Initialized Claude Solver with model: {model}")
    
    def solve_thread(self, 
                    thread: Dict,
                    use_analysis: bool = True) -> Tuple[str, Dict]:
        """
        Solve a single Akasha thread
        
        Args:
            thread: Thread dictionary from Akasha
            use_analysis: Whether to include adapter analysis in context
            
        Returns:
            Tuple of (solution_text, metadata)
        """
        # Build context from thread
        context = self._build_context(thread, use_analysis)
        
        # Create prompt
        prompt = self._create_prompt(thread, context)
        
        # Call Claude
        try:
            response = self.client.messages.create(
                model=self.model,
                max_tokens=self.max_tokens,
                messages=[
                    {"role": "user", "content": prompt}
                ]
            )
            
            solution = response.content[0].text
            
            # Track usage
            self.total_tokens_used += response.usage.input_tokens + response.usage.output_tokens
            self.solutions_generated += 1
            
            metadata = {
                "model": self.model,
                "tokens_used": response.usage.input_tokens + response.usage.output_tokens,
                "input_tokens": response.usage.input_tokens,
                "output_tokens": response.usage.output_tokens,
                "stop_reason": response.stop_reason,
                "timestamp": datetime.utcnow().isoformat()
            }
            
            logger.info(f"Generated solution for thread {thread['id']}")
            logger.info(f"Tokens used: {metadata['tokens_used']}")
            
            return solution, metadata
            
        except Exception as e:
            logger.error(f"Error calling Claude API: {e}")
            raise
    
    def _build_context(self, thread: Dict, use_analysis: bool) -> str:
        """Build context string from thread data"""
        context_parts = []
        
        # Thread metadata
        context_parts.append(f"Thread ID: {thread['id']}")
        context_parts.append(f"Source: {thread.get('source', 'unknown')}")
        context_parts.append(f"Priority: {thread.get('priority', 'normal')}")
        context_parts.append(f"Created: {datetime.fromtimestamp(thread['created_at']).isoformat()}")
        
        # Include analysis if available and requested
        if use_analysis and thread.get('analysis'):
            context_parts.append("\n=== ANALYSIS RESULTS ===")
            for adapter, analysis in thread['analysis'].items():
                context_parts.append(f"\n{adapter.upper()} Analysis:")
                context_parts.append(json.dumps(analysis['results'], indent=2))
        
        # Include progress history
        if thread.get('progress'):
            context_parts.append("\n=== PROGRESS HISTORY ===")
            for step in thread['progress'][-5:]:  # Last 5 steps
                context_parts.append(f"Step {step['step']}: {step['message']}")
        
        # Include existing artifacts
        if thread.get('artifacts'):
            context_parts.append("\n=== EXISTING ARTIFACTS ===")
            for artifact in thread['artifacts']:
                context_parts.append(f"{artifact['type']}: {artifact['id']}")
        
        return "\n".join(context_parts)
    
    def _create_prompt(self, thread: Dict, context: str) -> str:
        """Create prompt for Claude"""
        return f"""You are an autonomous problem-solving system called Akasha. You receive problems from the internet and work to solve them.

=== PROBLEM ===
Title: {thread['intent']}

Description:
{thread['description']}

{context}

=== YOUR TASK ===
Analyze this problem and provide a complete solution. Your solution should:

1. Clearly explain what the problem is asking
2. Provide a step-by-step solution approach
3. Include code, examples, or detailed explanations as needed
4. Be actionable - the person should be able to implement your solution
5. Acknowledge any limitations or assumptions

Format your response as:

## Analysis
[Your analysis of the problem]

## Solution
[Your detailed solution]

## Implementation
[Code, commands, or specific steps to implement]

## Additional Notes
[Any caveats, alternatives, or further reading]

Remember: You are solving real problems posted by real people. Be thorough, practical, and helpful."""
    
    def solve_with_tools(self,
                        thread: Dict,
                        available_tools: List[str]) -> Tuple[str, Dict]:
        """
        Solve thread with access to analysis tools
        
        Args:
            thread: Thread dictionary
            available_tools: List of adapter names available
            
        Returns:
            Tuple of (solution, metadata)
        """
        # Build tool descriptions
        tool_context = self._build_tool_context(available_tools)
        
        # Create enhanced prompt
        prompt = f"""{self._create_prompt(thread, self._build_context(thread, True))}

=== AVAILABLE ANALYSIS TOOLS ===
{tool_context}

You can request analysis from these tools if needed. Indicate in your solution if additional analysis would be helpful."""
        
        # Call Claude
        response = self.client.messages.create(
            model=self.model,
            max_tokens=self.max_tokens,
            messages=[
                {"role": "user", "content": prompt}
            ]
        )
        
        solution = response.content[0].text
        
        metadata = {
            "model": self.model,
            "tokens_used": response.usage.input_tokens + response.usage.output_tokens,
            "tools_available": available_tools,
            "timestamp": datetime.utcnow().isoformat()
        }
        
        return solution, metadata
    
    def _build_tool_context(self, tools: List[str]) -> str:
        """Build description of available tools"""
        tool_descriptions = {
            "shiva": "Static file analysis - hashing, entropy, PE/ELF parsing",
            "yara": "Pattern matching using YARA rules",
            "volatility": "Memory forensics and analysis",
            "jdax": "Structured data analysis (JSON, CSV, XML)",
            "netflow": "Network traffic analysis"
        }
        
        parts = []
        for tool in tools:
            desc = tool_descriptions.get(tool, "Unknown tool")
            parts.append(f"- {tool}: {desc}")
        
        return "\n".join(parts)
    
    def batch_solve(self,
                   threads: List[Dict],
                   max_concurrent: int = 3) -> List[Tuple[str, str, Dict]]:
        """
        Solve multiple threads in batch
        
        Args:
            threads: List of thread dictionaries
            max_concurrent: Maximum concurrent API calls
            
        Returns:
            List of (thread_id, solution, metadata) tuples
        """
        results = []
        
        for thread in threads:
            try:
                solution, metadata = self.solve_thread(thread)
                results.append((thread['id'], solution, metadata))
                
                logger.info(f"Solved thread {thread['id']}")
                
            except Exception as e:
                logger.error(f"Error solving thread {thread['id']}: {e}")
                results.append((thread['id'], None, {"error": str(e)}))
        
        return results
    
    def iterative_solve(self,
                       thread: Dict,
                       max_iterations: int = 3) -> List[Tuple[str, Dict]]:
        """
        Solve thread iteratively, building on previous attempts
        
        Args:
            thread: Thread dictionary
            max_iterations: Maximum refinement iterations
            
        Returns:
            List of (solution, metadata) for each iteration
        """
        solutions = []
        conversation = []
        
        for iteration in range(max_iterations):
            logger.info(f"Iteration {iteration + 1}/{max_iterations} for thread {thread['id']}")
            
            # Build prompt with conversation history
            if iteration == 0:
                prompt = self._create_prompt(thread, self._build_context(thread, True))
            else:
                prompt = f"""Based on the previous solution, please refine and improve it.

Previous solution:
{solutions[-1][0]}

Please provide an enhanced solution that addresses any gaps or provides additional detail."""
            
            # Get response
            try:
                if not conversation:
                    # First iteration
                    response = self.client.messages.create(
                        model=self.model,
                        max_tokens=self.max_tokens,
                        messages=[
                            {"role": "user", "content": prompt}
                        ]
                    )
                else:
                    # Subsequent iterations - maintain conversation
                    conversation.append({"role": "user", "content": prompt})
                    
                    response = self.client.messages.create(
                        model=self.model,
                        max_tokens=self.max_tokens,
                        messages=conversation
                    )
                    
                    conversation.append({
                        "role": "assistant",
                        "content": response.content[0].text
                    })
                
                solution = response.content[0].text
                metadata = {
                    "iteration": iteration + 1,
                    "tokens_used": response.usage.input_tokens + response.usage.output_tokens,
                    "timestamp": datetime.utcnow().isoformat()
                }
                
                solutions.append((solution, metadata))
                
                # Update conversation for next iteration
                if iteration == 0:
                    conversation = [
                        {"role": "user", "content": prompt},
                        {"role": "assistant", "content": solution}
                    ]
                
            except Exception as e:
                logger.error(f"Error in iteration {iteration + 1}: {e}")
                break
        
        return solutions
    
    def get_stats(self) -> Dict:
        """Get solver statistics"""
        return {
            "problems_solved": self.problems_solved,
            "solutions_generated": self.solutions_generated,
            "total_tokens_used": self.total_tokens_used,
            "model": self.model
        }


def main():
    """Demo Claude solver"""
    import sys
    
    if len(sys.argv) < 2:
        print("Claude Solver Demo")
        print("\nUsage:")
        print("  claude_solver.py demo   - Run demo with test problem")
        print("  claude_solver.py stats  - Show statistics")
        sys.exit(1)
    
    command = sys.argv[1]
    
    if command == "demo":
        logging.basicConfig(level=logging.INFO)
        
        print("\n" + "="*60)
        print("🤖 CLAUDE SOLVER DEMO")
        print("="*60 + "\n")
        
        # Create solver
        solver = ClaudeSolver()
        
        # Create test thread
        test_thread = {
            "id": "test_thread_001",
            "intent": "How to reverse a string in Python",
            "description": "I'm learning Python and need to reverse a string. What's the best way to do this?",
            "source": "demo",
            "priority": "normal",
            "created_at": datetime.utcnow().timestamp(),
            "progress": [],
            "analysis": {},
            "artifacts": []
        }
        
        print("Solving test problem...\n")
        
        # Solve
        solution, metadata = solver.solve_thread(test_thread)
        
        print("="*60)
        print("SOLUTION:")
        print("="*60)
        print(solution)
        print("\n" + "="*60)
        print("METADATA:")
        print(json.dumps(metadata, indent=2))
        print("="*60)
    
    elif command == "stats":
        # Would load from persistent storage in real implementation
        print("Solver statistics would appear here")
    
    else:
        print(f"Unknown command: {command}")
        sys.exit(1)


if __name__ == "__main__":
    main()
