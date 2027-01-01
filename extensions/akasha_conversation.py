#!/usr/bin/env python3
"""
Akashic Conversation Handler
Manages AI conversations with context preservation and resumption
"""

import json
import time
import hashlib
from pathlib import Path
from typing import List, Dict, Optional

class AkashicConversation:
    """
    Manages a conversation thread with AI
    Handles context limits, checkpointing, and resumption
    """
    
    def __init__(self, thread_id: str, repo_path: Path = Path(".")):
        self.thread_id = thread_id
        self.repo_path = repo_path
        self.records_dir = repo_path / "records"
        self.thread_file = self.records_dir / f"{thread_id}.json"
        self.conversation_file = self.records_dir / f"{thread_id}_conversation.json"
        
        self.messages: List[Dict] = []
        self.max_context_tokens = 100000  # Approximate
        self.current_tokens = 0
        self.checkpoint_interval = 10
        self.message_count = 0
        
        self.load()
    
    def load(self):
        """Load existing conversation state"""
        if self.conversation_file.exists():
            with open(self.conversation_file) as f:
                data = json.load(f)
                self.messages = data.get("messages", [])
                self.current_tokens = data.get("current_tokens", 0)
                self.message_count = data.get("message_count", 0)
    
    def save(self):
        """Save conversation state"""
        data = {
            "thread_id": self.thread_id,
            "messages": self.messages,
            "current_tokens": self.current_tokens,
            "message_count": self.message_count,
            "last_updated": time.time()
        }
        
        with open(self.conversation_file, 'w') as f:
            json.dump(data, f, indent=2)
    
    def estimate_tokens(self, text: str) -> int:
        """Rough token estimate (4 chars ≈ 1 token)"""
        return len(text) // 4
    
    def add_message(self, role: str, content: str) -> bool:
        """
        Add a message to the conversation
        Returns False if context limit reached
        """
        tokens = self.estimate_tokens(content)
        
        # Check if we're approaching context limit
        if self.current_tokens + tokens > self.max_context_tokens * 0.9:
            return False
        
        message = {
            "role": role,
            "content": content,
            "timestamp": time.time(),
            "tokens": tokens
        }
        
        self.messages.append(message)
        self.current_tokens += tokens
        self.message_count += 1
        
        # Auto-save periodically
        if self.message_count % self.checkpoint_interval == 0:
            self.save()
        
        return True
    
    def get_context_summary(self) -> str:
        """Generate a summary of conversation so far for resumption"""
        if not self.messages:
            return "New conversation."
        
        # Get thread info
        thread = self.get_thread_info()
        intent = thread.get("intent", "Unknown")
        progress_count = len(thread.get("progress", []))
        
        # Get recent messages
        recent = self.messages[-10:] if len(self.messages) > 10 else self.messages
        
        summary = f"""RESUMING THREAD: {intent}

Previous Progress: {progress_count} steps completed
Messages in this session: {len(self.messages)}

Recent conversation:
"""
        for msg in recent:
            role = msg["role"].upper()
            content = msg["content"][:200]  # Truncate long messages
            summary += f"\n{role}: {content}...\n"
        
        return summary
    
    def get_thread_info(self) -> Dict:
        """Get thread metadata"""
        if self.thread_file.exists():
            with open(self.thread_file) as f:
                return json.load(f)
        return {}
    
    def needs_compression(self) -> bool:
        """Check if conversation needs compression/summarization"""
        return self.current_tokens > self.max_context_tokens * 0.8
    
    def compress_context(self) -> str:
        """
        Compress old messages into a summary
        Returns summary text
        """
        if len(self.messages) < 20:
            return ""
        
        # Keep recent messages, compress the rest
        keep_recent = 10
        to_compress = self.messages[:-keep_recent]
        
        summary = f"[COMPRESSED CONTEXT - {len(to_compress)} messages]\n"
        summary += f"Key points discussed:\n"
        
        # Extract key insights (simple version - just sample messages)
        for i, msg in enumerate(to_compress[::5]):  # Every 5th message
            if msg["role"] == "assistant":
                summary += f"- {msg['content'][:100]}...\n"
        
        # Keep only recent messages
        recent = self.messages[-keep_recent:]
        self.messages = [{
            "role": "system",
            "content": summary,
            "timestamp": time.time(),
            "tokens": self.estimate_tokens(summary)
        }] + recent
        
        # Recalculate tokens
        self.current_tokens = sum(m["tokens"] for m in self.messages)
        self.save()
        
        return summary
    
    def get_messages_for_api(self) -> List[Dict]:
        """Get messages in format for AI API"""
        return [{"role": m["role"], "content": m["content"]} for m in self.messages]
    
    def reset(self):
        """Start fresh (for when continuing from checkpoint)"""
        self.messages = []
        self.current_tokens = 0
        self.message_count = 0
        self.save()


class ConversationManager:
    """
    High-level manager for AI conversations
    Handles API calls, rate limiting, and error recovery
    """
    
    def __init__(self, api_key: Optional[str] = None):
        self.api_key = api_key
        self.rate_limit_delay = 1.0  # seconds between requests
        self.last_request_time = 0
    
    def wait_for_rate_limit(self):
        """Respect rate limits"""
        elapsed = time.time() - self.last_request_time
        if elapsed < self.rate_limit_delay:
            time.sleep(self.rate_limit_delay - elapsed)
        self.last_request_time = time.time()
    
    def call_api(self, messages: List[Dict], model: str = "gpt-3.5-turbo") -> Optional[str]:
        """
        Call AI API (placeholder - implement with actual API)
        For free tier, this could use web scraping or manual input
        """
        self.wait_for_rate_limit()
        
        # TODO: Implement actual API call
        # For now, this is a placeholder that would be replaced with:
        # - OpenAI API call
        # - Anthropic API call
        # - Web scraping of free ChatGPT
        # - Manual input mode
        
        raise NotImplementedError(
            "API integration needed. Options:\n"
            "1. Add API key for paid tier\n"
            "2. Implement web scraping for free tier\n"
            "3. Use manual input mode\n"
            "4. Use local model (llama, etc)"
        )
    
    def manual_mode(self, conversation: AkashicConversation, prompt: str) -> str:
        """
        Manual input mode - user copies prompt to AI and pastes response
        """
        print("\n" + "="*70)
        print("MANUAL MODE")
        print("="*70)
        print("\nCopy this prompt to ChatGPT/Claude:\n")
        print("-" * 70)
        print(prompt)
        print("-" * 70)
        print("\nPaste the AI's response below (type END on new line when done):")
        
        lines = []
        while True:
            line = input()
            if line.strip() == "END":
                break
            lines.append(line)
        
        response = "\n".join(lines)
        return response
    
    def auto_mode(self, conversation: AkashicConversation, prompt: str, 
                   api_key: str, model: str = "gpt-3.5-turbo") -> str:
        """
        Automatic mode - uses API
        """
        messages = conversation.get_messages_for_api()
        messages.append({"role": "user", "content": prompt})
        
        try:
            response = self.call_api(messages, model)
            return response
        except Exception as e:
            print(f"API call failed: {e}")
            print("Falling back to manual mode...")
            return self.manual_mode(conversation, prompt)
    
    def work_on_thread(self, thread_id: str, duration_minutes: int = 30,
                       mode: str = "manual", api_key: Optional[str] = None):
        """
        Work on a thread for specified duration
        """
        conversation = AkashicConversation(thread_id)
        thread = conversation.get_thread_info()
        
        print(f"\nWorking on: {thread.get('intent', thread_id)}")
        print(f"Mode: {mode}")
        print(f"Duration: {duration_minutes} minutes")
        print(f"Messages so far: {len(conversation.messages)}")
        
        # Generate initial prompt or resumption context
        if conversation.messages:
            initial_prompt = conversation.get_context_summary()
            initial_prompt += "\n\nContinue working on this thread."
        else:
            initial_prompt = f"Begin working on: {thread.get('intent')}\n"
            initial_prompt += f"Description: {thread.get('description', 'None')}\n"
            initial_prompt += "Please start by analyzing this problem and proposing an approach."
        
        start_time = time.time()
        
        while time.time() - start_time < duration_minutes * 60:
            # Check if context limit approaching
            if conversation.needs_compression():
                print("\n⚠ Context limit approaching - compressing...")
                conversation.compress_context()
            
            # Get AI response
            if mode == "manual":
                response = self.manual_mode(conversation, initial_prompt)
            elif mode == "auto":
                response = self.auto_mode(conversation, initial_prompt, api_key)
            else:
                print(f"Unknown mode: {mode}")
                break
            
            # Add to conversation
            if not conversation.add_message("user", initial_prompt):
                print("\n⚠ Context limit reached - checkpoint needed")
                break
            
            if not conversation.add_message("assistant", response):
                print("\n⚠ Context limit reached - checkpoint needed")
                break
            
            # For next iteration, ask AI to continue
            initial_prompt = "Continue. What's the next step?"
            
            # Check if user wants to stop
            print("\nContinue? (y/n/pause): ", end="")
            choice = input().strip().lower()
            if choice == 'n':
                break
            elif choice == 'pause':
                print("Pausing...")
                break
        
        # Save final state
        conversation.save()
        print(f"\nSession complete. Total messages: {len(conversation.messages)}")


def main():
    import sys
    
    if len(sys.argv) < 2:
        print("Akashic Conversation Manager")
        print("\nUsage:")
        print("  conversation.py work <thread_id> [duration] [mode]")
        print("  conversation.py compress <thread_id>")
        print("  conversation.py show <thread_id>")
        print("\nModes: manual (default), auto")
        sys.exit(1)
    
    command = sys.argv[1]
    
    if command == "work":
        if len(sys.argv) < 3:
            print("Usage: conversation.py work <thread_id> [duration] [mode]")
            sys.exit(1)
        
        thread_id = sys.argv[2]
        duration = int(sys.argv[3]) if len(sys.argv) > 3 else 30
        mode = sys.argv[4] if len(sys.argv) > 4 else "manual"
        
        manager = ConversationManager()
        manager.work_on_thread(thread_id, duration, mode)
    
    elif command == "compress":
        if len(sys.argv) < 3:
            print("Usage: conversation.py compress <thread_id>")
            sys.exit(1)
        
        thread_id = sys.argv[2]
        conversation = AkashicConversation(thread_id)
        summary = conversation.compress_context()
        print("Compressed. Summary:")
        print(summary)
    
    elif command == "show":
        if len(sys.argv) < 3:
            print("Usage: conversation.py show <thread_id>")
            sys.exit(1)
        
        thread_id = sys.argv[2]
        conversation = AkashicConversation(thread_id)
        print(f"\nThread: {thread_id}")
        print(f"Messages: {len(conversation.messages)}")
        print(f"Tokens: {conversation.current_tokens}")
        print(f"\nRecent messages:")
        for msg in conversation.messages[-5:]:
            print(f"\n{msg['role'].upper()}:")
            print(msg['content'][:200])
    
    else:
        print(f"Unknown command: {command}")
        sys.exit(1)


if __name__ == "__main__":
    main()
