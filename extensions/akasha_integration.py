#!/usr/bin/env python3
"""
Akasha Integration Layer
Bridges collectors, adapters, and core Akasha system
"""

import json
import logging
from pathlib import Path
from typing import Dict, List, Optional
from datetime import datetime
import hashlib

from mirror import reflect
from archive import append, recall

logger = logging.getLogger(__name__)


class AkashaIntegration:
    """
    Integration layer that connects:
    - API Collectors (problem discovery)
    - Polyform Adapters (analysis tools)
    - Akasha Core (thread management)
    - Worker Nodes (distributed execution)
    """
    
    def __init__(self, repo_path: str = "."):
        self.repo_path = Path(repo_path)
        self.records_dir = self.repo_path / "records"
        self.records_dir.mkdir(exist_ok=True)
        
        # Initialize event log
        self.event_log = self.repo_path / "akasha.log"
        
        logger.info("Akasha Integration initialized")
    
    def begin(self, intent: str, description: str = "", 
              source: Optional[str] = None,
              priority: str = "normal",
              metadata: Optional[Dict] = None) -> str:
        """
        Begin a new thread (from collector or manual)
        
        Args:
            intent: What we're trying to do
            description: Full problem description
            source: Where this came from (github, hn, reddit, etc.)
            priority: normal, high, urgent
            metadata: Additional data
            
        Returns:
            Thread ID
        """
        # Validate intent through gate
        mirrored = reflect(intent)
        normalized = mirrored["normalized"]
        
        # Create thread record
        thread_id = f"{normalized}_{int(datetime.utcnow().timestamp())}"
        thread_file = self.records_dir / f"{thread_id}.json"
        
        thread = {
            "id": thread_id,
            "intent": intent,
            "normalized": normalized,
            "description": description,
            "source": source,
            "priority": priority,
            "status": "pending",  # pending -> active -> completed
            "created_at": datetime.utcnow().timestamp(),
            "created_by": "integration",
            "progress": [],
            "locked_by": None,
            "locked_at": None,
            "metadata": metadata or {},
            "analysis": {},  # Will hold adapter results
            "artifacts": []  # Will hold generated artifacts
        }
        
        # Save thread
        with open(thread_file, 'w') as f:
            json.dump(thread, f, indent=2)
        
        # Log event
        event = {
            "event_type": "thread_created",
            "thread_id": thread_id,
            "intent": intent,
            "source": source,
            "timestamp": datetime.utcnow().isoformat()
        }
        append(event)
        
        logger.info(f"✨ Created thread: {thread_id}")
        return thread_id
    
    def attach_analysis(self, 
                       thread_id: str, 
                       adapter: str,
                       results: Dict) -> bool:
        """
        Attach analysis results from an adapter to a thread
        
        Args:
            thread_id: Thread to attach to
            adapter: Which adapter produced this (shiva, yara, etc.)
            results: Analysis results
            
        Returns:
            Success boolean
        """
        thread_file = self.records_dir / f"{thread_id}.json"
        
        if not thread_file.exists():
            logger.error(f"Thread not found: {thread_id}")
            return False
        
        # Load thread
        with open(thread_file, 'r') as f:
            thread = json.load(f)
        
        # Attach analysis
        if "analysis" not in thread:
            thread["analysis"] = {}
        
        thread["analysis"][adapter] = {
            "timestamp": datetime.utcnow().isoformat(),
            "results": results
        }
        
        # Add progress entry
        thread["progress"].append({
            "node": "integration",
            "timestamp": datetime.utcnow().timestamp(),
            "step": len(thread["progress"]),
            "message": f"Attached {adapter} analysis"
        })
        
        # Save
        with open(thread_file, 'w') as f:
            json.dump(thread, f, indent=2)
        
        logger.info(f"📎 Attached {adapter} analysis to {thread_id}")
        return True
    
    def attach_artifact(self,
                       thread_id: str,
                       artifact_type: str,
                       content: str,
                       metadata: Optional[Dict] = None) -> bool:
        """
        Attach a generated artifact to a thread
        
        Args:
            thread_id: Thread to attach to
            artifact_type: code, document, visualization, etc.
            content: The artifact content
            metadata: Additional info
            
        Returns:
            Success boolean
        """
        thread_file = self.records_dir / f"{thread_id}.json"
        
        if not thread_file.exists():
            logger.error(f"Thread not found: {thread_id}")
            return False
        
        # Load thread
        with open(thread_file, 'r') as f:
            thread = json.load(f)
        
        # Create artifact record
        artifact_id = hashlib.sha256(
            f"{thread_id}{artifact_type}{datetime.utcnow().isoformat()}".encode()
        ).hexdigest()[:16]
        
        artifact = {
            "id": artifact_id,
            "type": artifact_type,
            "content": content,
            "created_at": datetime.utcnow().isoformat(),
            "metadata": metadata or {}
        }
        
        # Attach
        if "artifacts" not in thread:
            thread["artifacts"] = []
        
        thread["artifacts"].append(artifact)
        
        # Add progress entry
        thread["progress"].append({
            "node": "integration",
            "timestamp": datetime.utcnow().timestamp(),
            "step": len(thread["progress"]),
            "message": f"Generated {artifact_type} artifact"
        })
        
        # Save
        with open(thread_file, 'w') as f:
            json.dump(thread, f, indent=2)
        
        logger.info(f"🎨 Attached {artifact_type} artifact to {thread_id}")
        return True
    
    def get_thread(self, thread_id: str) -> Optional[Dict]:
        """Get a thread by ID"""
        thread_file = self.records_dir / f"{thread_id}.json"
        
        if not thread_file.exists():
            return None
        
        with open(thread_file, 'r') as f:
            return json.load(f)
    
    def list_threads(self, 
                    status: Optional[str] = None,
                    source: Optional[str] = None,
                    limit: int = 100) -> List[Dict]:
        """
        List threads with optional filters
        
        Args:
            status: Filter by status
            source: Filter by source
            limit: Max threads to return
            
        Returns:
            List of thread summaries
        """
        threads = []
        
        for thread_file in self.records_dir.glob("*.json"):
            if "_conversation" in thread_file.name:
                continue
            
            try:
                with open(thread_file) as f:
                    thread = json.load(f)
                
                # Apply filters
                if status and thread.get("status") != status:
                    continue
                
                if source and thread.get("source") != source:
                    continue
                
                threads.append(thread)
                
                if len(threads) >= limit:
                    break
                
            except Exception as e:
                logger.error(f"Error loading {thread_file}: {e}")
        
        # Sort by creation time
        threads.sort(key=lambda t: t.get("created_at", 0), reverse=True)
        
        return threads
    
    def promote_to_active(self, thread_id: str) -> bool:
        """
        Promote a pending thread to active status
        Makes it available for worker nodes to pick up
        
        Args:
            thread_id: Thread to promote
            
        Returns:
            Success boolean
        """
        thread_file = self.records_dir / f"{thread_id}.json"
        
        if not thread_file.exists():
            logger.error(f"Thread not found: {thread_id}")
            return False
        
        with open(thread_file, 'r') as f:
            thread = json.load(f)
        
        thread["status"] = "active"
        
        thread["progress"].append({
            "node": "integration",
            "timestamp": datetime.utcnow().timestamp(),
            "step": len(thread["progress"]),
            "message": "Thread promoted to active"
        })
        
        with open(thread_file, 'w') as f:
            json.dump(thread, f, indent=2)
        
        logger.info(f"⬆️  Promoted {thread_id} to active")
        return True
    
    def complete_thread(self, thread_id: str, solution: str) -> bool:
        """
        Mark a thread as completed with solution
        
        Args:
            thread_id: Thread to complete
            solution: The solution/resolution
            
        Returns:
            Success boolean
        """
        thread_file = self.records_dir / f"{thread_id}.json"
        
        if not thread_file.exists():
            logger.error(f"Thread not found: {thread_id}")
            return False
        
        with open(thread_file, 'r') as f:
            thread = json.load(f)
        
        thread["status"] = "completed"
        thread["completed_at"] = datetime.utcnow().timestamp()
        thread["solution"] = solution
        
        thread["progress"].append({
            "node": "integration",
            "timestamp": datetime.utcnow().timestamp(),
            "step": len(thread["progress"]),
            "message": f"Thread completed: {solution[:100]}"
        })
        
        with open(thread_file, 'w') as f:
            json.dump(thread, f, indent=2)
        
        logger.info(f"✅ Completed {thread_id}")
        return True
    
    def get_stats(self) -> Dict:
        """Get statistics about the Akasha system"""
        threads = self.list_threads(limit=10000)
        
        stats = {
            "total_threads": len(threads),
            "by_status": {},
            "by_source": {},
            "by_priority": {},
            "total_progress_steps": 0,
            "threads_with_analysis": 0,
            "threads_with_artifacts": 0
        }
        
        for thread in threads:
            # Count by status
            status = thread.get("status", "unknown")
            stats["by_status"][status] = stats["by_status"].get(status, 0) + 1
            
            # Count by source
            source = thread.get("source", "unknown")
            stats["by_source"][source] = stats["by_source"].get(source, 0) + 1
            
            # Count by priority
            priority = thread.get("priority", "normal")
            stats["by_priority"][priority] = stats["by_priority"].get(priority, 0) + 1
            
            # Count progress steps
            stats["total_progress_steps"] += len(thread.get("progress", []))
            
            # Count threads with analysis
            if thread.get("analysis"):
                stats["threads_with_analysis"] += 1
            
            # Count threads with artifacts
            if thread.get("artifacts"):
                stats["threads_with_artifacts"] += 1
        
        return stats
    
    def export_for_training(self, output_file: Path) -> int:
        """
        Export completed threads as training data
        
        Args:
            output_file: Where to save training data
            
        Returns:
            Number of examples exported
        """
        threads = self.list_threads(status="completed", limit=10000)
        
        training_data = []
        
        for thread in threads:
            # Only export threads with solutions
            if not thread.get("solution"):
                continue
            
            example = {
                "problem": {
                    "intent": thread.get("intent"),
                    "description": thread.get("description"),
                    "source": thread.get("source"),
                    "metadata": thread.get("metadata")
                },
                "solution": thread.get("solution"),
                "process": {
                    "steps": len(thread.get("progress", [])),
                    "analysis_used": list(thread.get("analysis", {}).keys()),
                    "artifacts_generated": len(thread.get("artifacts", []))
                },
                "completed_at": thread.get("completed_at")
            }
            
            training_data.append(example)
        
        # Save
        with open(output_file, 'w') as f:
            json.dump(training_data, f, indent=2)
        
        logger.info(f"📚 Exported {len(training_data)} training examples to {output_file}")
        return len(training_data)


def main():
    """Demo/test integration"""
    logging.basicConfig(level=logging.INFO)
    
    print("\n" + "="*60)
    print("🌌 AKASHA INTEGRATION LAYER")
    print("="*60 + "\n")
    
    integration = AkashaIntegration()
    
    # Create a test thread
    thread_id = integration.begin(
        intent="Test problem from demo",
        description="This is a test problem to demonstrate the integration layer",
        source="demo",
        priority="normal",
        metadata={"demo": True}
    )
    
    print(f"✨ Created thread: {thread_id}\n")
    
    # Simulate attaching analysis
    integration.attach_analysis(
        thread_id,
        "shiva",
        {
            "file_hash": "abc123",
            "entropy": 7.2,
            "file_type": "PE executable"
        }
    )
    
    print("📎 Attached SHIVA analysis\n")
    
    # Simulate generating an artifact
    integration.attach_artifact(
        thread_id,
        "code",
        "def solve():\n    return 'solution'",
        metadata={"language": "python"}
    )
    
    print("🎨 Generated code artifact\n")
    
    # Promote to active
    integration.promote_to_active(thread_id)
    print("⬆️  Promoted to active\n")
    
    # Complete the thread
    integration.complete_thread(
        thread_id,
        "Successfully demonstrated integration layer"
    )
    
    print("✅ Completed thread\n")
    
    # Show stats
    stats = integration.get_stats()
    print("📊 System Stats:")
    print(json.dumps(stats, indent=2))
    print()
    
    # Export training data
    training_file = Path("training_data.json")
    count = integration.export_for_training(training_file)
    print(f"📚 Exported {count} training examples\n")
    
    print("="*60)
    print("✅ INTEGRATION TEST COMPLETE")
    print("="*60)


if __name__ == "__main__":
    main()
