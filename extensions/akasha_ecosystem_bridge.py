#!/usr/bin/env python3
"""
Akasha-Ecosystem Integration Bridge
Connects the Akasha reverse engineering framework with the living Ecosystem

This bridge allows:
  - Akasha forensics observations → Ecosystem intelligence flow
  - Binary Ninja findings → Neural pattern detection
  - Security events → AkashaOS awareness and desires
  - RE discoveries → Mobile notifications and GitHub issues

Architecture:
  Akasha Tools → Bridge Adapter → Ecosystem Bus → Neural Network → Actions
"""

import json
import time
import logging
from pathlib import Path
from typing import Dict, List, Optional, Any
from datetime import datetime
from collections import defaultdict

# Import ecosystem components
try:
    from ecosystem_circulatory_system import EcosystemComponent, EcosystemBus, EcosystemNeuralNetwork, EcosystemEvent
    ECOSYSTEM_AVAILABLE = True
except ImportError:
    ECOSYSTEM_AVAILABLE = False
    print("Warning: Ecosystem not available. Running in standalone mode.")

logger = logging.getLogger(__name__)


class AkashaEcosystemBridge(EcosystemComponent if ECOSYSTEM_AVAILABLE else object):
    """
    Bridge between Akasha reverse engineering framework and Ecosystem.
    
    Flow:
      1. Akasha tools generate observations (Frida, Binja, Volatility, etc.)
      2. Bridge converts observations to Ecosystem events
      3. Neural network detects patterns and opportunities
      4. AkashaOS processes findings into awareness/desires
      5. Results flow to Nexus (tasks) and Mobile (notifications)
    """
    
    def __init__(self, bus=None, neural=None):
        """Initialize the bridge."""
        if ECOSYSTEM_AVAILABLE and bus and neural:
            super().__init__("akasha_bridge", bus, neural)
            self.capabilities = {
                "task_types": [
                    "binary_analysis", "memory_forensics", "dynamic_analysis",
                    "malware_analysis", "reverse_engineering", "security_research"
                ],
                "capabilities": [
                    "observe_binaries", "track_functions", "detect_malware",
                    "analyze_memory", "instrument_processes", "discover_vulnerabilities"
                ],
                "tools": [
                    "binaryninja", "frida", "volatility", "ghidra", 
                    "radare2", "unicorn", "yara"
                ]
            }
            
            # Subscribe to relevant ecosystem events
            self.bus.subscribe("aetherius.issue_discovered", self._handle_github_issue, self.name)
            self.bus.subscribe("nexus.problem_selected", self._handle_problem_selection, self.name)
            self.bus.subscribe("akasha_os.desire_created", self._handle_akasha_desire, self.name)
        else:
            # Standalone mode
            self.name = "akasha_bridge"
            self.bus = None
            self.neural = None
        
        # Observation tracking
        self.observations = []
        self.suspicious_findings = []
        self.malware_candidates = []
        self.vulnerability_candidates = []
        
        # Analysis session tracking
        self.active_sessions: Dict[str, Dict] = {}
        
        # Statistics
        self.stats = {
            'total_observations': 0,
            'suspicious_findings': 0,
            'malware_detected': 0,
            'vulnerabilities_found': 0,
            'binaries_analyzed': 0,
            'processes_instrumented': 0,
            'memory_dumps_analyzed': 0
        }
        
        print(f"🌉 Akasha-Ecosystem Bridge Initialized")
        print(f"   Mode: {'Integrated' if ECOSYSTEM_AVAILABLE else 'Standalone'}")
    
    def ingest_akasha_observation(self, observation: Dict) -> str:
        """
        Ingest an observation from any Akasha tool.
        
        Args:
            observation: Akasha event dictionary
            
        Returns:
            Correlation ID for tracking
        """
        self.observations.append(observation)
        self.stats['total_observations'] += 1
        
        # Extract metadata
        tool = observation.get('tool', 'unknown')
        event_type = observation.get('event_type', 'unknown')
        timestamp = observation.get('timestamp', datetime.utcnow().isoformat())
        
        # Generate correlation ID
        correlation_id = observation.get('session_id') or f"akasha_{int(time.time())}"
        
        # Analyze observation for intelligence
        analysis = self._analyze_observation(observation)
        
        # Publish to ecosystem if available
        if self.bus:
            self._publish_to_ecosystem(observation, analysis, correlation_id)
        
        # Handle based on severity
        if analysis.get('severity') == 'critical':
            self._handle_critical_finding(observation, analysis)
        elif analysis.get('severity') == 'high':
            self._handle_high_priority_finding(observation, analysis)
        
        logger.info(f"📥 Ingested {event_type} from {tool}")
        
        return correlation_id
    
    def _analyze_observation(self, obs: Dict) -> Dict:
        """
        Analyze an Akasha observation for intelligence value.
        
        Returns:
            Analysis dictionary with severity, tags, suggested_actions
        """
        analysis = {
            'severity': 'low',
            'tags': [],
            'suggested_actions': [],
            'intelligence_value': 0.0
        }
        
        event_type = obs.get('event_type', '')
        
        # Binary Ninja observations
        if 'binja' in event_type:
            if obs.get('suspicious_flags'):
                analysis['severity'] = 'medium'
                analysis['tags'].extend(['suspicious', 'static_analysis'])
                analysis['intelligence_value'] = 0.6
                
                if 'crypto_constants' in obs.get('suspicious_flags', []):
                    analysis['tags'].append('cryptography')
                    analysis['suggested_actions'].append('investigate_crypto_usage')
                
                if 'anti_analysis' in obs.get('suspicious_flags', []):
                    analysis['severity'] = 'high'
                    analysis['tags'].append('anti_analysis')
                    analysis['intelligence_value'] = 0.8
                    analysis['suggested_actions'].append('flag_as_malware_candidate')
        
        # Frida observations
        elif 'frida' in event_type:
            if obs.get('event_type') == 'frida_api_call_observation':
                api_name = obs.get('api_name', '').lower()
                
                # Check for dangerous APIs
                dangerous_apis = [
                    'virtualalloc', 'virtualprotect', 'createremotethread',
                    'writeprocessmemory', 'loadlibrary', 'getprocaddress'
                ]
                
                if any(api in api_name for api in dangerous_apis):
                    analysis['severity'] = 'high'
                    analysis['tags'].extend(['dangerous_api', 'code_injection'])
                    analysis['intelligence_value'] = 0.7
                    analysis['suggested_actions'].append('monitor_process_behavior')
        
        # Volatility observations
        elif 'volatility' in event_type:
            if obs.get('is_hidden') or obs.get('is_injected'):
                analysis['severity'] = 'critical'
                analysis['tags'].extend(['memory_forensics', 'rootkit', 'malware'])
                analysis['intelligence_value'] = 0.9
                analysis['suggested_actions'].extend([
                    'extract_process_memory',
                    'analyze_with_yara',
                    'create_ioc_report'
                ])
                
                self.malware_candidates.append(obs)
                self.stats['malware_detected'] += 1
        
        # YARA observations
        elif 'yara' in event_type:
            if obs.get('event_type') == 'yara_match_observation':
                severity_map = {
                    'critical': 'critical',
                    'high': 'high',
                    'medium': 'medium'
                }
                rule_severity = obs.get('rule_severity', 'medium')
                analysis['severity'] = severity_map.get(rule_severity, 'medium')
                analysis['tags'].extend(['yara_match', 'pattern_detection'])
                analysis['intelligence_value'] = 0.8
                analysis['suggested_actions'].append('investigate_matched_file')
        
        # ML classifier results
        elif 'ml_classification' in event_type:
            prediction = obs.get('prediction', {})
            if prediction.get('label') in ['malware', 'suspicious']:
                confidence = prediction.get('confidence', 0.0)
                if confidence > 0.8:
                    analysis['severity'] = 'high'
                    analysis['tags'].extend(['ml_detection', 'high_confidence'])
                    analysis['intelligence_value'] = confidence
                    analysis['suggested_actions'].append('manual_review_required')
        
        return analysis
    
    def _publish_to_ecosystem(self, observation: Dict, analysis: Dict, correlation_id: str):
        """Publish analyzed observation to ecosystem bus."""
        if not self.bus:
            return
        
        # Determine event type for ecosystem
        tool = observation.get('tool', 'unknown')
        severity = analysis.get('severity', 'low')
        
        # Build ecosystem event data
        event_data = {
            'observation': observation,
            'analysis': analysis,
            'tool': tool,
            'severity': severity,
            'tags': analysis.get('tags', []),
            'timestamp': observation.get('timestamp')
        }
        
        # Publish with appropriate priority
        priority_map = {
            'critical': 1,
            'high': 3,
            'medium': 5,
            'low': 7
        }
        priority = priority_map.get(severity, 5)
        
        self.publish_event(
            'observation_analyzed',
            event_data,
            priority=priority,
            correlation_id=correlation_id
        )
        
        # Publish specific alerts
        if analysis.get('severity') in ['critical', 'high']:
            self.publish_event(
                'security_alert',
                {
                    'severity': severity,
                    'observation': observation,
                    'suggested_actions': analysis.get('suggested_actions', [])
                },
                priority=priority,
                correlation_id=correlation_id
            )
    
    def _handle_critical_finding(self, observation: Dict, analysis: Dict):
        """Handle critical security findings."""
        self.suspicious_findings.append({
            'observation': observation,
            'analysis': analysis,
            'timestamp': time.time()
        })
        
        self.stats['suspicious_findings'] += 1
        
        # If ecosystem available, create high-priority desire in AkashaOS
        if self.bus:
            self.bus.publish(
                'akasha_os.desire_created',
                {
                    'key': f"investigate_{observation.get('session_id', 'unknown')}",
                    'description': f"Critical finding: {analysis.get('tags')}",
                    'intensity': 0.95,
                    'source': 'akasha_bridge',
                    'observation': observation
                },
                self.name,
                priority=1
            )
        
        logger.warning(f"🚨 CRITICAL FINDING: {observation.get('event_type')}")
        logger.warning(f"   Tags: {analysis.get('tags')}")
        logger.warning(f"   Actions: {analysis.get('suggested_actions')}")
    
    def _handle_high_priority_finding(self, observation: Dict, analysis: Dict):
        """Handle high-priority findings."""
        # If ecosystem available, potentially create GitHub issue
        if self.bus:
            self.bus.publish(
                'aetherius.security_finding',
                {
                    'observation': observation,
                    'analysis': analysis,
                    'suggested_github_issue': True
                },
                self.name,
                priority=3
            )
    
    def _handle_github_issue(self, event: EcosystemEvent):
        """Handle GitHub issues that might need RE analysis."""
        issue = event.data
        title = issue.get('title', '').lower()
        description = issue.get('description', '').lower()
        
        # Check if issue relates to security/RE
        re_keywords = [
            'malware', 'suspicious', 'vulnerability', 'exploit',
            'reverse engineer', 'binary', 'crash', 'memory corruption',
            'shellcode', 'obfuscation'
        ]
        
        if any(keyword in title or keyword in description for keyword in re_keywords):
            # This issue needs Akasha analysis
            self.publish_event(
                're_analysis_requested',
                {
                    'issue': issue,
                    'reason': 'Issue appears to require reverse engineering',
                    'suggested_tools': self._suggest_tools_for_issue(issue)
                },
                correlation_id=event.correlation_id
            )
    
    def _handle_problem_selection(self, event: EcosystemEvent):
        """Handle when Nexus selects a problem that might need RE."""
        problem = event.data
        
        if 'binary' in str(problem).lower() or 'malware' in str(problem).lower():
            self.publish_event(
                're_capabilities_available',
                {
                    'problem': problem,
                    'available_tools': list(self.capabilities['tools']),
                    'can_assist': True
                },
                correlation_id=event.correlation_id
            )
    
    def _handle_akasha_desire(self, event: EcosystemEvent):
        """Handle desires from AkashaOS that might trigger RE analysis."""
        desire = event.data
        
        if any(keyword in desire.get('description', '').lower() 
               for keyword in ['analyze', 'investigate', 'reverse', 'examine']):
            self.publish_event(
                're_analysis_triggered',
                {
                    'desire': desire,
                    'analysis_type': 'automated_triage'
                },
                correlation_id=event.correlation_id
            )
    
    def _suggest_tools_for_issue(self, issue: Dict) -> List[str]:
        """Suggest Akasha tools for a GitHub issue."""
        title = issue.get('title', '').lower()
        description = issue.get('description', '').lower()
        text = f"{title} {description}"
        
        suggested = []
        
        if 'crash' in text or 'memory' in text:
            suggested.append('volatility')
        if 'android' in text or 'apk' in text:
            suggested.append('frida')
        if 'binary' in text or 'exe' in text:
            suggested.extend(['binaryninja', 'ghidra'])
        if 'malware' in text or 'suspicious' in text:
            suggested.extend(['yara', 'ml_classifier'])
        
        return suggested or ['binaryninja']  # Default
    
    def start_analysis_session(self, target: str, tools: List[str], analyst_id: str) -> str:
        """
        Start a coordinated analysis session across multiple tools.
        
        Args:
            target: Target file/process to analyze
            tools: List of Akasha tools to use
            analyst_id: Human analyst ID
            
        Returns:
            Session ID
        """
        session_id = f"session_{int(time.time())}"
        
        session = {
            'session_id': session_id,
            'target': target,
            'tools': tools,
            'analyst_id': analyst_id,
            'started_at': time.time(),
            'status': 'active',
            'observations': [],
            'findings': []
        }
        
        self.active_sessions[session_id] = session
        
        # Publish session start to ecosystem
        if self.bus:
            self.publish_event(
                'analysis_session_started',
                {
                    'session_id': session_id,
                    'target': target,
                    'tools': tools,
                    'analyst': analyst_id
                },
                priority=3
            )
        
        logger.info(f"🔬 Analysis session started: {session_id}")
        logger.info(f"   Target: {target}")
        logger.info(f"   Tools: {', '.join(tools)}")
        
        return session_id
    
    def complete_analysis_session(self, session_id: str) -> Dict:
        """
        Complete an analysis session and generate report.
        
        Args:
            session_id: Session ID
            
        Returns:
            Session summary with findings
        """
        if session_id not in self.active_sessions:
            logger.error(f"Session not found: {session_id}")
            return {}
        
        session = self.active_sessions[session_id]
        session['status'] = 'completed'
        session['completed_at'] = time.time()
        
        # Generate session summary
        summary = {
            'session_id': session_id,
            'target': session['target'],
            'tools_used': session['tools'],
            'duration_seconds': session['completed_at'] - session['started_at'],
            'total_observations': len(session['observations']),
            'findings': session['findings'],
            'verdict': self._generate_verdict(session)
        }
        
        # Publish completion to ecosystem
        if self.bus:
            self.publish_event(
                'analysis_session_completed',
                summary,
                priority=4
            )
        
        logger.info(f"✅ Analysis session completed: {session_id}")
        logger.info(f"   Observations: {summary['total_observations']}")
        logger.info(f"   Verdict: {summary['verdict']}")
        
        return summary
    
    def _generate_verdict(self, session: Dict) -> str:
        """Generate analysis verdict for session."""
        findings = session.get('findings', [])
        
        if not findings:
            return "benign"
        
        severities = [f.get('analysis', {}).get('severity') for f in findings]
        
        if 'critical' in severities:
            return "malicious"
        elif 'high' in severities:
            return "suspicious"
        elif 'medium' in severities:
            return "potentially_unwanted"
        else:
            return "benign"
    
    def get_statistics(self) -> Dict:
        """Get bridge statistics."""
        return {
            'bridge_name': self.name,
            'mode': 'integrated' if self.bus else 'standalone',
            'statistics': self.stats,
            'active_sessions': len(self.active_sessions),
            'total_observations': len(self.observations),
            'suspicious_findings': len(self.suspicious_findings),
            'malware_candidates': len(self.malware_candidates)
        }


def integrate_akasha_with_ecosystem(bus: 'EcosystemBus', neural: 'EcosystemNeuralNetwork') -> AkashaEcosystemBridge:
    """
    Factory function to integrate Akasha with ecosystem.
    
    Usage:
        from ecosystem_circulatory_system import EcosystemBus, EcosystemNeuralNetwork
        
        bus = EcosystemBus()
        neural = EcosystemNeuralNetwork(bus)
        bridge = integrate_akasha_with_ecosystem(bus, neural)
    """
    bridge = AkashaEcosystemBridge(bus, neural)
    
    logger.info("🌉 Akasha integrated with ecosystem")
    logger.info(f"   Capabilities: {', '.join(bridge.capabilities['task_types'])}")
    logger.info(f"   Tools: {', '.join(bridge.capabilities['tools'])}")
    
    return bridge


def demo_integration():
    """Demo the Akasha-Ecosystem integration."""
    print("\n" + "="*70)
    print("🌉 AKASHA-ECOSYSTEM INTEGRATION DEMO")
    print("="*70)
    
    if ECOSYSTEM_AVAILABLE:
        from ecosystem_circulatory_system import EcosystemBus, EcosystemNeuralNetwork
        
        # Create ecosystem
        bus = EcosystemBus()
        neural = EcosystemNeuralNetwork(bus)
        
        # Create bridge
        bridge = integrate_akasha_with_ecosystem(bus, neural)
        
        print("\n📡 Simulating Binary Ninja observation...")
        
        # Simulate Binary Ninja finding
        binja_observation = {
            'event_type': 'binja_function_observation',
            'session_id': 'demo_session_001',
            'timestamp': datetime.utcnow().isoformat(),
            'tool': 'binaryninja',
            'address': '0x401000',
            'name': 'suspicious_function',
            'suspicious_flags': ['crypto_constants', 'anti_analysis'],
            'binary_hash': 'abc123...'
        }
        
        correlation_id = bridge.ingest_akasha_observation(binja_observation)
        print(f"   ✅ Observation ingested (correlation: {correlation_id})")
        
        time.sleep(1)
        
        # Show ecosystem health
        health = bus.get_ecosystem_health()
        print(f"\n📊 Ecosystem Events: {health['total_events_processed']}")
        
        # Show bridge stats
        stats = bridge.get_statistics()
        print(f"📈 Bridge Statistics:")
        print(f"   Observations: {stats['statistics']['total_observations']}")
        print(f"   Suspicious: {stats['statistics']['suspicious_findings']}")
        
    else:
        # Standalone mode
        bridge = AkashaEcosystemBridge()
        
        print("\n⚠️  Running in standalone mode (ecosystem not available)")
        print("   Install ecosystem_circulatory_system.py for full integration")
        
        # Demo standalone observation
        observation = {
            'event_type': 'yara_match_observation',
            'tool': 'yara',
            'rule_name': 'malware_generic',
            'rule_severity': 'critical'
        }
        
        bridge.ingest_akasha_observation(observation)
        print("   ✅ Observation processed in standalone mode")
    
    print("\n" + "="*70)
    print("✅ Demo complete!")
    print("="*70)


if __name__ == "__main__":
    demo_integration()
