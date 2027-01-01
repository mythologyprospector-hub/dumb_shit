#!/usr/bin/env python3
"""
Akasha Self-Learning Core
The AI That Learns YOU

This is the grail. The AI that:
- Never forgets
- Gets better at understanding you
- Improves itself automatically
- Needs zero technical knowledge from you

Just use it. It handles the rest.
"""

import json
import time
from pathlib import Path
from datetime import datetime
from typing import Dict, List, Optional
from collections import defaultdict, Counter
import hashlib


class PersonalityProfile:
    """
    Everything Akasha learns about YOU specifically
    
    This is what makes it YOUR AI, not generic AI
    """
    
    def __init__(self, user_id: str):
        self.user_id = user_id
        self.profile_file = Path(f"profiles/{user_id}_profile.json")
        self.profile_file.parent.mkdir(exist_ok=True)
        
        # Load or create profile
        if self.profile_file.exists():
            with open(self.profile_file) as f:
                data = json.load(f)
                self.__dict__.update(data)
        else:
            self._initialize_fresh_profile()
    
    def _initialize_fresh_profile(self):
        """Brand new user - start learning"""
        self.created_at = datetime.now().isoformat()
        self.total_interactions = 0
        self.learning_style = {}
        self.comprehension_patterns = {}
        self.struggle_points = []
        self.strength_areas = []
        self.preferred_explanation_types = Counter()
        self.question_patterns = []
        self.success_indicators = []
        self.time_patterns = {}
        self.topic_history = []
        self.improvement_over_time = []
    
    def save(self):
        """Save learned patterns"""
        with open(self.profile_file, 'w') as f:
            json.dump({
                k: v for k, v in self.__dict__.items() 
                if not k.startswith('_') and k != 'profile_file'
            }, f, indent=2)


class InteractionObserver:
    """
    Silently watches and learns from every interaction
    
    You don't even know it's learning.
    But it is. Always.
    """
    
    def __init__(self, user_id: str):
        self.user_id = user_id
        self.profile = PersonalityProfile(user_id)
        self.session_log = Path(f"sessions/{user_id}_sessions.jsonl")
        self.session_log.parent.mkdir(exist_ok=True)
    
    def observe_interaction(self, 
                          user_query: str,
                          akasha_response: str,
                          user_feedback: Optional[str] = None,
                          success: bool = True):
        """
        Record ONE interaction and learn from it
        
        This happens EVERY time you talk to Akasha
        """
        
        interaction = {
            "timestamp": datetime.now().isoformat(),
            "query": user_query,
            "response": akasha_response,
            "feedback": user_feedback,
            "success": success,
            "session_number": self.profile.total_interactions
        }
        
        # Save raw interaction
        with open(self.session_log, 'a') as f:
            f.write(json.dumps(interaction) + "\n")
        
        # Learn from it
        self._extract_patterns(interaction)
        
        # Update profile
        self.profile.total_interactions += 1
        self.profile.save()
        
        return interaction
    
    def _extract_patterns(self, interaction: Dict):
        """
        What can we learn from this ONE interaction?
        
        This is where the magic happens
        """
        
        query = interaction["query"].lower()
        success = interaction["success"]
        
        # What type of question?
        question_type = self._classify_question(query)
        self.profile.question_patterns.append(question_type)
        
        # Did it work?
        if success:
            self.profile.success_indicators.append({
                "what_worked": interaction["response"][:100],
                "question_type": question_type,
                "timestamp": interaction["timestamp"]
            })
        else:
            self.profile.struggle_points.append({
                "what_failed": interaction["response"][:100],
                "question_type": question_type,
                "timestamp": interaction["timestamp"]
            })
        
        # Time of day pattern
        hour = datetime.now().hour
        if hour not in self.profile.time_patterns:
            self.profile.time_patterns[hour] = {"count": 0, "success_rate": 0}
        
        self.profile.time_patterns[hour]["count"] += 1
        if success:
            self.profile.time_patterns[hour]["success_rate"] += 1
        
        # Topic tracking
        topic = self._extract_topic(query)
        self.profile.topic_history.append({
            "topic": topic,
            "timestamp": interaction["timestamp"],
            "success": success
        })
    
    def _classify_question(self, query: str) -> str:
        """What kind of question is this?"""
        if any(word in query for word in ["how", "explain", "what is"]):
            return "conceptual"
        elif any(word in query for word in ["why", "because"]):
            return "reasoning"
        elif any(word in query for word in ["code", "implement", "build"]):
            return "practical"
        elif "?" not in query and any(word in query for word in ["help", "stuck", "error"]):
            return "debugging"
        else:
            return "exploratory"
    
    def _extract_topic(self, query: str) -> str:
        """What's this about?"""
        # Simple keyword extraction
        tech_keywords = [
            "python", "javascript", "git", "async", "api", "database",
            "docker", "kubernetes", "react", "node", "rust", "go"
        ]
        
        for keyword in tech_keywords:
            if keyword in query.lower():
                return keyword
        
        return "general"


class PatternAnalyzer:
    """
    Analyzes all your interactions to find DEEP patterns
    
    This runs periodically (weekly) to understand YOU better
    """
    
    def __init__(self, profile: PersonalityProfile):
        self.profile = profile
    
    def analyze_learning_style(self) -> Dict:
        """
        How does this person learn best?
        
        Returns insights like:
        - Prefers examples over theory
        - Needs visual diagrams
        - Gets it after 2-3 attempts
        - Works best in morning
        """
        
        insights = {
            "most_active_hours": self._find_peak_hours(),
            "preferred_question_types": self._analyze_question_preferences(),
            "comprehension_pattern": self._analyze_comprehension(),
            "struggle_areas": self._identify_struggle_areas(),
            "strength_areas": self._identify_strengths()
        }
        
        return insights
    
    def _find_peak_hours(self) -> List[int]:
        """When do they work best?"""
        if not self.profile.time_patterns:
            return []
        
        # Sort by success rate
        sorted_hours = sorted(
            self.profile.time_patterns.items(),
            key=lambda x: x[1]["success_rate"] / max(x[1]["count"], 1),
            reverse=True
        )
        
        return [hour for hour, _ in sorted_hours[:3]]
    
    def _analyze_question_preferences(self) -> Dict:
        """What kinds of questions do they ask?"""
        patterns = Counter(self.profile.question_patterns)
        total = sum(patterns.values())
        
        return {
            qtype: count / total 
            for qtype, count in patterns.most_common()
        }
    
    def _analyze_comprehension(self) -> str:
        """How do they understand things?"""
        success_count = len(self.profile.success_indicators)
        total_count = self.profile.total_interactions
        
        if total_count == 0:
            return "learning"
        
        success_rate = success_count / total_count
        
        if success_rate > 0.8:
            return "fast_learner"
        elif success_rate > 0.6:
            return "steady_learner"
        elif success_rate > 0.4:
            return "needs_multiple_attempts"
        else:
            return "struggling"
    
    def _identify_struggle_areas(self) -> List[str]:
        """What do they keep struggling with?"""
        # Extract topics from struggle points
        struggle_topics = [
            s.get("question_type", "unknown") 
            for s in self.profile.struggle_points[-20:]  # Recent struggles
        ]
        
        return [
            topic for topic, count in Counter(struggle_topics).most_common(3)
        ]
    
    def _identify_strengths(self) -> List[str]:
        """What are they good at?"""
        # Extract topics from successes
        success_topics = []
        for topic_entry in self.profile.topic_history[-50:]:
            if topic_entry["success"]:
                success_topics.append(topic_entry["topic"])
        
        return [
            topic for topic, count in Counter(success_topics).most_common(3)
        ]


class SelfTrainingEngine:
    """
    Generates training data to make Akasha BETTER at helping YOU
    
    This is the recursion. The snake eating its tail.
    """
    
    def __init__(self, user_id: str):
        self.user_id = user_id
        self.profile = PersonalityProfile(user_id)
        self.analyzer = PatternAnalyzer(self.profile)
        self.training_data_file = Path(f"training/{user_id}_training.jsonl")
        self.training_data_file.parent.mkdir(exist_ok=True)
    
    def should_trigger_training(self) -> bool:
        """
        When should we train a better version?
        
        Criteria:
        - At least 100 interactions
        - At least 1 week since last training
        - Identified clear patterns
        """
        
        if self.profile.total_interactions < 100:
            return False
        
        # Check if enough time passed
        if self.profile.improvement_over_time:
            last_training = self.profile.improvement_over_time[-1]["timestamp"]
            days_since = (datetime.now() - datetime.fromisoformat(last_training)).days
            if days_since < 7:
                return False
        
        return True
    
    def generate_training_data(self) -> List[Dict]:
        """
        Create training examples that will make Akasha better at YOU
        
        Format:
        {
            "input": "User query + their context",
            "ideal_output": "What Akasha SHOULD say",
            "why_better": "Reasoning"
        }
        """
        
        insights = self.analyzer.analyze_learning_style()
        training_examples = []
        
        # Generate examples based on learned patterns
        
        # Example 1: Personalized greeting
        training_examples.append({
            "input": f"Hello (Context: User works best at {insights['most_active_hours']})",
            "ideal_output": self._generate_personalized_greeting(insights),
            "why_better": "Acknowledges their peak hours and current context"
        })
        
        # Example 2: Explain based on their style
        for struggle_area in insights.get("struggle_areas", []):
            training_examples.append({
                "input": f"Explain {struggle_area} (Context: User struggles with this)",
                "ideal_output": self._generate_tailored_explanation(struggle_area, insights),
                "why_better": f"Uses their preferred learning style for difficult topics"
            })
        
        # Example 3: Proactive suggestions
        for strength in insights.get("strength_areas", []):
            training_examples.append({
                "input": f"Working on {strength} project",
                "ideal_output": self._generate_proactive_suggestion(strength, insights),
                "why_better": "Leverages their existing strengths"
            })
        
        # Save training data
        with open(self.training_data_file, 'w') as f:
            for example in training_examples:
                f.write(json.dumps(example) + "\n")
        
        return training_examples
    
    def _generate_personalized_greeting(self, insights: Dict) -> str:
        """How should Akasha greet THIS person?"""
        peak_hours = insights.get("most_active_hours", [])
        current_hour = datetime.now().hour
        
        if current_hour in peak_hours:
            return f"You're in your peak hours ({current_hour}:00). Let's make them count."
        else:
            return f"Not your usual time (your peak is around {peak_hours[0] if peak_hours else 10}:00). What's up?"
    
    def _generate_tailored_explanation(self, topic: str, insights: Dict) -> str:
        """How to explain something to THIS person?"""
        comp_pattern = insights.get("comprehension_pattern", "steady_learner")
        
        if comp_pattern == "fast_learner":
            return f"Quick {topic} overview: [technical details]"
        elif comp_pattern == "needs_multiple_attempts":
            return f"Let's break {topic} down step-by-step with examples..."
        else:
            return f"Here's {topic} explained with an analogy first, then code..."
    
    def _generate_proactive_suggestion(self, strength: str, insights: Dict) -> str:
        """Leverage their strengths"""
        return f"You're strong with {strength}. Here's how to apply that to this problem..."
    
    def trigger_evolution(self) -> Dict:
        """
        Actually train the next version of Akasha
        
        Returns info about the new version
        """
        
        if not self.should_trigger_training():
            return {"status": "not_ready", "reason": "Need more data or time"}
        
        # Generate training data
        training_data = self.generate_training_data()
        
        # In production: This would call fine-tuning API
        # For now: Just log that we're ready
        
        evolution_record = {
            "timestamp": datetime.now().isoformat(),
            "generation": len(self.profile.improvement_over_time) + 1,
            "training_examples": len(training_data),
            "improvements": self.analyzer.analyze_learning_style(),
            "status": "training_ready"
        }
        
        self.profile.improvement_over_time.append(evolution_record)
        self.profile.save()
        
        return evolution_record


class AkashaSelfLearning:
    """
    The complete self-learning system
    
    YOU use Akasha.
    AKASHA learns you.
    AKASHA trains better versions.
    
    No manual work needed.
    """
    
    def __init__(self, user_id: str = "jimmydev"):
        self.user_id = user_id
        self.observer = InteractionObserver(user_id)
        self.trainer = SelfTrainingEngine(user_id)
        
        print(f"🧠 Akasha Self-Learning initialized for {user_id}")
        print(f"   Total interactions: {self.observer.profile.total_interactions}")
    
    def chat(self, user_message: str, akasha_response: str, 
             feedback: Optional[str] = None, helpful: bool = True):
        """
        Record one interaction
        
        Call this EVERY time user talks to Akasha
        """
        
        # Observe and learn
        interaction = self.observer.observe_interaction(
            user_message, 
            akasha_response,
            feedback,
            helpful
        )
        
        # Check if ready to evolve
        if self.trainer.should_trigger_training():
            print("\n🌟 Akasha is ready to evolve!")
            print("   Generating improved training data...")
            evolution = self.trainer.trigger_evolution()
            print(f"   Generation {evolution['generation']} ready for training")
        
        return interaction
    
    def get_insights(self) -> Dict:
        """
        What has Akasha learned about you?
        """
        
        analyzer = PatternAnalyzer(self.observer.profile)
        insights = analyzer.analyze_learning_style()
        
        return {
            "user_id": self.user_id,
            "total_interactions": self.observer.profile.total_interactions,
            "insights": insights,
            "generations_trained": len(self.observer.profile.improvement_over_time),
            "learning_progress": self._calculate_progress()
        }
    
    def _calculate_progress(self) -> str:
        """How much has Akasha learned about you?"""
        interactions = self.observer.profile.total_interactions
        
        if interactions < 50:
            return "getting_to_know_you"
        elif interactions < 200:
            return "understanding_your_patterns"
        elif interactions < 500:
            return "knows_you_well"
        else:
            return "digital_twin_level"
    
    def print_status(self):
        """Show what Akasha knows about you"""
        insights = self.get_insights()
        
        print("\n" + "="*60)
        print("🧠 AKASHA SELF-LEARNING STATUS")
        print("="*60)
        print(f"\nUser: {self.user_id}")
        print(f"Interactions: {insights['total_interactions']}")
        print(f"Progress: {insights['learning_progress']}")
        print(f"Generations: {insights['generations_trained']}")
        
        if insights['insights']:
            print("\n📊 What I've Learned About You:")
            for key, value in insights['insights'].items():
                print(f"   {key}: {value}")
        
        print("\n" + "="*60)


# ============================================
# DEMO / USAGE
# ============================================

if __name__ == "__main__":
    # Initialize for a user
    akasha = AkashaSelfLearning(user_id="jimmydev")
    
    # Simulate some interactions
    print("\n📝 Simulating interactions...\n")
    
    interactions = [
        ("How does async work in Python?", "Async allows concurrent execution...", True),
        ("Still confused about async", "Let me try with an analogy...", True),
        ("Oh! That makes sense now", "Great! Here's an example...", True),
        ("How do I use git branches?", "Git branches are like...", True),
        ("Help me debug this error", "Let's look at the stack trace...", False),
        ("How do I connect to a database?", "Here's how to use SQLAlchemy...", False),
        ("I'm stuck on database connections", "Let's try a different approach...", True),
    ]
    
    for user_msg, akasha_msg, helpful in interactions:
        akasha.chat(user_msg, akasha_msg, helpful=helpful)
        time.sleep(0.1)  # Simulate time between
    
    # Show what was learned
    akasha.print_status()
    
    # Get detailed insights
    insights = akasha.get_insights()
    
    print("\n💡 ACTIONABLE INSIGHTS:")
    print(f"   Akasha should focus on: {insights['insights'].get('struggle_areas', [])}")
    print(f"   You're strong with: {insights['insights'].get('strength_areas', [])}")
    print(f"   Best interaction times: {insights['insights'].get('most_active_hours', [])}")
    
    print("\n✨ Next Steps:")
    print("   1. Keep using Akasha normally")
    print("   2. Akasha observes and learns automatically")
    print("   3. After 100 interactions, training data is generated")
    print("   4. Fine-tune next generation of Akasha")
    print("   5. New Akasha is better at helping YOU specifically")
    print("\n🐍 The Ouroboros turns. The snake learns itself.")
