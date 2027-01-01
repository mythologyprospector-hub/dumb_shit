#!/usr/bin/env python3
"""
Akasha - The Complete Akashic Records System
Unified interface for all operations
"""

import sys
import time
from pathlib import Path

# Import all components
from gate import invoke
from mirror import reflect
from archive import append, recall
from librarian import Librarian
from orchestrator import AkashicOrchestrator
from node import AkashicNode
from conversation import ConversationManager, AkashicConversation

class Akasha:
    """
    The Akasha System
    Everything that can be frozen, queried, and resumed
    """
    
    def __init__(self, repo_path="."):
        self.repo_path = Path(repo_path)
        self.orchestrator = AkashicOrchestrator(repo_path)
        self.librarian = Librarian(repo_path)
        self.conversation_manager = ConversationManager()
        
        # Initialize repo structure if needed
        self._init_repo()
    
    def _init_repo(self):
        """Initialize Akasha repository structure"""
        dirs = [
            self.repo_path / "records",
            self.repo_path / "checkpoints",
            self.repo_path / "exports",
            self.repo_path / "logs"
        ]
        
        for d in dirs:
            d.mkdir(exist_ok=True)
        
        # Create .gitignore
        gitignore = self.repo_path / ".gitignore"
        if not gitignore.exists():
            gitignore.write_text("*.pyc\n__pycache__/\n.DS_Store\nlogs/*.log\n")
        
        # Create README if it doesn't exist
        readme = self.repo_path / "README.md"
        if not readme.exists():
            readme.write_text("""# Akashic Records

This repository contains the immutable records of all intentions, work, and progress.

## Structure

- `records/` - Thread data and conversation logs
- `checkpoints/` - Saved states for resumption
- `exports/` - Exported reports and summaries
- `logs/` - System logs

## Usage

```bash
# Start a new thread
python akasha.py begin "your intention here"

# Work on a thread
python akasha.py work <thread_id>

# Query records
python akasha.py query "search terms"

# View status
python akasha.py status
```

## The Invariant

1. If it was not recorded, it did not happen.
2. If it happened, it can be recalled.
3. If it can be recalled, it can be resumed.

Truth built on truth, one conversation at a time.
""")
    
    def begin(self, intent: str, description: str = "") -> str:
        """Begin a new thread of work"""
        print(f"\nBeginning: {intent}")
        
        # Validate through gate
        try:
            mirrored = reflect(intent)
            print(f"  Normalized: {mirrored['normalized']}")
        except Exception as e:
            print(f"  Error: {e}")
            return None
        
        # Create thread
        thread_id = self.orchestrator.create_thread(intent, description)
        print(f"  Thread ID: {thread_id}")
        
        # Record in archive
        record = {
            "action": "thread_created",
            "intent": intent,
            "thread_id": thread_id
        }
        hash_val = append(record)
        print(f"  Hash: {hash_val[:16]}...")
        
        return thread_id
    
    def work(self, thread_id: str, duration: int = 30, mode: str = "manual"):
        """Work on a thread"""
        print(f"\nWorking on thread: {thread_id}")
        print(f"Duration: {duration} minutes")
        print(f"Mode: {mode}\n")
        
        self.conversation_manager.work_on_thread(thread_id, duration, mode)
        
        # Record work session in archive
        record = {
            "action": "work_session",
            "thread_id": thread_id,
            "duration": duration
        }
        append(record)
    
    def query(self, query_str: str):
        """Query the records"""
        print(f"\nQuerying: {query_str}")
        results = self.librarian.query(query_str)
        
        print(f"\nFound {len(results)} results:\n")
        for r in results[:10]:  # Show top 10
            if r.get("type") == "statistics":
                # Special handling for stats
                stats = r["data"]
                print("Statistics:")
                for key, value in stats.items():
                    if not key.startswith("_"):
                        print(f"  {key}: {value}")
            else:
                intent = r.get("intent", "Unknown")[:60]
                status = r.get("status", "unknown")
                steps = len(r.get("progress", []))
                print(f"  [{status:10}] {intent:60} ({steps} steps)")
    
    def status(self):
        """Show overall system status"""
        self.orchestrator.show_status()
        
        # Show recent activity
        print("\nRECENT ACTIVITY:")
        print("-" * 70)
        
        records = recall()
        if records:
            for record in records[-10:]:
                action = record.get("action", "unknown")
                ts = time.strftime("%Y-%m-%d %H:%M:%S", 
                                  time.localtime(record.get("time", 0)))
                print(f"  [{ts}] {action}")
        else:
            print("  No activity yet")
        print()
    
    def resume(self, thread_id: str):
        """Resume work on a thread"""
        print(f"\nResuming thread: {thread_id}\n")
        
        # Load thread info
        thread = self.librarian._load_all_threads()
        thread = next((t for t in thread if t["id"] == thread_id), None)
        
        if not thread:
            print(f"Thread not found: {thread_id}")
            return
        
        print(f"Intent: {thread.get('intent')}")
        print(f"Status: {thread.get('status')}")
        print(f"Progress: {len(thread.get('progress', []))} steps")
        print()
        
        # Show recent progress
        recent = thread.get('progress', [])[-5:]
        if recent:
            print("Recent progress:")
            for p in recent:
                print(f"  - {p.get('message', '')[:60]}")
            print()
        
        # Ask if user wants to continue
        print("Continue working? (y/n): ", end="")
        choice = input().strip().lower()
        
        if choice == 'y':
            self.work(thread_id)
    
    def export(self, thread_id: str, format: str = "markdown"):
        """Export a thread"""
        output = self.librarian.export_thread(thread_id, format)
        
        # Save to file
        export_file = self.repo_path / "exports" / f"{thread_id}.{format}"
        export_file.write_text(output)
        
        print(f"\nExported to: {export_file}")
        return str(export_file)
    
    def timeline(self, thread_id: str):
        """Show thread timeline"""
        timeline = self.librarian.get_timeline(thread_id)
        
        print(f"\nTimeline for {thread_id}:")
        print("=" * 70)
        
        for event in timeline:
            ts = time.strftime("%Y-%m-%d %H:%M:%S", 
                             time.localtime(event.get("timestamp", 0)))
            event_type = event.get("event", "unknown")
            
            if event_type == "created":
                print(f"[{ts}] CREATED")
                print(f"  {event.get('details')}")
            elif event_type == "progress":
                node = event.get('node', 'unknown')
                step = event.get('step', '?')
                msg = event.get('message', '')[:50]
                print(f"[{ts}] PROGRESS (step {step}) by {node}")
                print(f"  {msg}...")
            
            print()
    
    def related(self, thread_id: str):
        """Find related threads"""
        related = self.librarian.find_related(thread_id)
        
        print(f"\nThreads related to {thread_id}:\n")
        
        if not related:
            print("  No related threads found")
        else:
            for t in related:
                intent = t.get('intent')
                status = t.get('status')
                steps = len(t.get('progress', []))
                print(f"  • {t['id']}")
                print(f"    {intent}")
                print(f"    Status: {status}, Steps: {steps}")
                print()


def print_help():
    """Print usage information"""
    print("""
Akasha - The Akashic Records System

COMMANDS:

  begin <intent> [description]  - Start a new thread
  work <thread_id> [minutes]    - Work on a thread
  resume <thread_id>            - Resume a paused thread
  
  query <search>                - Search the records
  status                        - Show system status
  timeline <thread_id>          - Show thread timeline
  related <thread_id>           - Find related threads
  
  export <thread_id> [format]   - Export thread (markdown/json)
  
EXAMPLES:

  # Start working on a problem
  python akasha.py begin "derive quantum gravity theory"
  
  # Work on it for an hour
  python akasha.py work quantum_gravity_theory_1234567890 60
  
  # Search for related work
  python akasha.py query "quantum"
  
  # Resume later
  python akasha.py resume quantum_gravity_theory_1234567890

THE INVARIANT:

  1. If it was not recorded, it did not happen.
  2. If it happened, it can be recalled.
  3. If it can be recalled, it can be resumed.

Truth built on truth, one conversation at a time.
""")


def main():
    if len(sys.argv) < 2:
        print_help()
        sys.exit(0)
    
    command = sys.argv[1]
    
    # Special commands that don't need Akasha instance
    if command in ["help", "-h", "--help"]:
        print_help()
        sys.exit(0)
    
    # Initialize Akasha
    akasha = Akasha()
    
    # Route commands
    if command == "begin":
        if len(sys.argv) < 3:
            print("Usage: akasha.py begin <intent> [description]")
            sys.exit(1)
        intent = sys.argv[2]
        description = sys.argv[3] if len(sys.argv) > 3 else ""
        akasha.begin(intent, description)
    
    elif command == "work":
        if len(sys.argv) < 3:
            print("Usage: akasha.py work <thread_id> [minutes]")
            sys.exit(1)
        thread_id = sys.argv[2]
        duration = int(sys.argv[3]) if len(sys.argv) > 3 else 30
        akasha.work(thread_id, duration)
    
    elif command == "resume":
        if len(sys.argv) < 3:
            print("Usage: akasha.py resume <thread_id>")
            sys.exit(1)
        thread_id = sys.argv[2]
        akasha.resume(thread_id)
    
    elif command == "query":
        if len(sys.argv) < 3:
            print("Usage: akasha.py query <search>")
            sys.exit(1)
        query = " ".join(sys.argv[2:])
        akasha.query(query)
    
    elif command == "status":
        akasha.status()
    
    elif command == "timeline":
        if len(sys.argv) < 3:
            print("Usage: akasha.py timeline <thread_id>")
            sys.exit(1)
        akasha.timeline(sys.argv[2])
    
    elif command == "related":
        if len(sys.argv) < 3:
            print("Usage: akasha.py related <thread_id>")
            sys.exit(1)
        akasha.related(sys.argv[2])
    
    elif command == "export":
        if len(sys.argv) < 3:
            print("Usage: akasha.py export <thread_id> [markdown|json]")
            sys.exit(1)
        thread_id = sys.argv[2]
        format = sys.argv[3] if len(sys.argv) > 3 else "markdown"
        akasha.export(thread_id, format)
    
    else:
        print(f"Unknown command: {command}")
        print("Run 'python akasha.py help' for usage")
        sys.exit(1)


if __name__ == "__main__":
    main()
