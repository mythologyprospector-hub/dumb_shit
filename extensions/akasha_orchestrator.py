#!/usr/bin/env python3
"""
Akasha Master Orchestrator - Complete Workflow Automation
Version 1.0 - "The Conductor"

Coordinates all Akasha tools into unified analysis workflows.
Automates the complete reverse engineering and observation pipeline.

Workflow Examples:
  1. Mobile App Analysis: Frida → Events → ML Classification
  2. Binary RE: Ghidra + Radare2 + Unicorn → Correlation → Report
  3. Network Analysis: tshark → Pattern Detection → Oracle Submission
  4. IoT Swarm: ESP32 Mesh → Consensus → Blockchain Proof
  5. Full Stack: All tools → ML → Blockchain → Report

Philosophy:
  - One command, complete analysis
  - Intelligent tool selection
  - Automatic correlation
  - Human-readable output
"""

import json
import subprocess
import sys
from pathlib import Path
from typing import Dict, List, Optional
from datetime import datetime
import hashlib


class AkashaOrchestrator:
    """
    Master orchestrator for Akasha analysis workflows.
    """
    
    # Available workflows
    WORKFLOWS = {
        'mobile_app': 'Complete mobile app analysis (Frida + ML)',
        'binary_re': 'Binary reverse engineering (Ghidra + Radare2 + Unicorn)',
        'network_analysis': 'Network traffic analysis (tshark + correlation)',
        'memory_forensics': 'Memory dump analysis (Volatility + ML)',
        'iot_swarm': 'IoT device swarm observation (Mesh + Oracle)',
        'full_stack': 'Complete multi-tool analysis (Everything)',
        'malware_triage': 'Fast malware triage (YARA + Unicorn + ML)'
    }
    
    def __init__(self, analyst_id: str, output_dir: Path):
        self.analyst_id = analyst_id
        self.output_dir = Path(output_dir)
        self.output_dir.mkdir(parents=True, exist_ok=True)
        
        self.session_id = self._generate_session_id()
        self.events_collected: List[Dict] = []
        self.tools_used: List[str] = []
        
        print("╔═══════════════════════════════════════════════════╗")
        print("║      AKASHA MASTER ORCHESTRATOR                   ║")
        print("║      Complete Workflow Automation                 ║")
        print("╚═══════════════════════════════════════════════════╝\n")
        print(f"Session ID: {self.session_id}")
        print(f"Analyst: {self.analyst_id}")
        print(f"Output: {self.output_dir}\n")
    
    def _generate_session_id(self) -> str:
        timestamp = datetime.utcnow().isoformat()
        blob = f"{self.analyst_id}:{timestamp}"
        return hashlib.sha256(blob.encode()).hexdigest()[:16]
    
    def run_workflow(self, workflow: str, **kwargs):
        """Execute a complete workflow."""
        if workflow not in self.WORKFLOWS:
            print(f"❌ Unknown workflow: {workflow}")
            print(f"Available: {', '.join(self.WORKFLOWS.keys())}")
            return
        
        print(f"🚀 Starting workflow: {workflow}")
        print(f"   {self.WORKFLOWS[workflow]}\n")
        
        if workflow == 'mobile_app':
            self._workflow_mobile_app(**kwargs)
        elif workflow == 'binary_re':
            self._workflow_binary_re(**kwargs)
        elif workflow == 'malware_triage':
            self._workflow_malware_triage(**kwargs)
        elif workflow == 'full_stack':
            self._workflow_full_stack(**kwargs)
        else:
            print(f"⚠️  Workflow '{workflow}' not yet implemented")
    
    def _workflow_mobile_app(self, package: str, duration: int = 60):
        """Mobile app analysis workflow."""
        print("📱 MOBILE APP ANALYSIS WORKFLOW\n")
        
        # Step 1: Frida dynamic analysis
        print("Step 1: Frida instrumentation...")
        self._run_tool('frida_adapter.py', [
            'attach', package, self.analyst_id
        ])
        
        # Step 2: Collect events
        frida_events = self._load_events('frida_observations.json')
        if frida_events:
            self.events_collected.extend(frida_events)
            print(f"   ✅ Collected {len(frida_events)} Frida events")
        
        # Step 3: ML classification
        print("\nStep 2: ML classification...")
        if self.events_collected:
            self._run_ml_classification(self.events_collected)
        
        # Step 4: Generate report
        print("\nStep 3: Generating report...")
        self._generate_report('mobile_app_report.md')
    
    def _workflow_binary_re(self, binary: str):
        """Binary reverse engineering workflow."""
        print("🔧 BINARY REVERSE ENGINEERING WORKFLOW\n")
        
        binary_path = Path(binary)
        if not binary_path.exists():
            print(f"❌ Binary not found: {binary}")
            return
        
        # Step 1: Static analysis with Ghidra
        print("Step 1: Ghidra static analysis...")
        self._run_tool('ghidra_adapter.py', [
            'analyze', str(binary_path), self.analyst_id
        ])
        
        # Step 2: Radare2 analysis
        print("\nStep 2: Radare2 analysis...")
        self._run_tool('radare2_adapter.py', [
            'analyze', str(binary_path), self.analyst_id
        ])
        
        # Step 3: Emulation with Unicorn
        print("\nStep 3: Unicorn emulation...")
        self._run_tool('unicorn_adapter.py', [
            'emulate', str(binary_path), self.analyst_id
        ])
        
        # Step 4: Collect and correlate
        print("\nStep 4: Correlating observations...")
        self._correlate_events()
        
        # Step 5: Report
        print("\nStep 5: Generating report...")
        self._generate_report('binary_re_report.md')
    
    def _workflow_malware_triage(self, sample: str):
        """Fast malware triage workflow."""
        print("🚨 MALWARE TRIAGE WORKFLOW\n")
        
        sample_path = Path(sample)
        if not sample_path.exists():
            print(f"❌ Sample not found: {sample}")
            return
        
        # Step 1: YARA scan
        print("Step 1: YARA pattern matching...")
        yara_rules = Path('rules/malware.yar')
        if yara_rules.exists():
            self._run_tool('yara_adapter.py', [
                'scan-file', self.analyst_id, str(yara_rules), str(sample_path)
            ])
        
        # Step 2: Quick emulation
        print("\nStep 2: Quick emulation (1000 instructions)...")
        self._run_tool('unicorn_adapter.py', [
            'emulate', str(sample_path), self.analyst_id
        ])
        
        # Step 3: ML classification
        print("\nStep 3: ML classification...")
        if self.events_collected:
            self._run_ml_classification(self.events_collected)
        
        # Step 4: Fast report
        print("\nStep 4: Triage report...")
        self._generate_triage_report(sample_path)
    
    def _workflow_full_stack(self, target: str):
        """Complete analysis with all tools."""
        print("🌌 FULL STACK ANALYSIS\n")
        print("Running ALL available tools...\n")
        
        # Static analysis
        print("=== STATIC ANALYSIS ===")
        self._run_tool('ghidra_adapter.py', ['analyze', target, self.analyst_id])
        self._run_tool('radare2_adapter.py', ['analyze', target, self.analyst_id])
        self._run_tool('yara_adapter.py', ['scan-file', self.analyst_id, 'rules.yar', target])
        
        # Dynamic analysis
        print("\n=== DYNAMIC ANALYSIS ===")
        self._run_tool('unicorn_adapter.py', ['emulate', target, self.analyst_id])
        self._run_tool('frida_adapter.py', ['attach', target, self.analyst_id])
        
        # Correlation
        print("\n=== CORRELATION ===")
        self._correlate_events()
        
        # ML
        print("\n=== MACHINE LEARNING ===")
        if self.events_collected:
            self._run_ml_classification(self.events_collected)
        
        # Final report
        print("\n=== FINAL REPORT ===")
        self._generate_report('full_stack_report.md')
    
    def _run_tool(self, script: str, args: List[str]) -> bool:
        """Run an Akasha tool."""
        try:
            result = subprocess.run(
                ['python', script] + args,
                capture_output=True,
                text=True,
                timeout=300
            )
            
            # Parse JSONL output
            for line in result.stdout.split('\n'):
                if line.strip():
                    try:
                        event = json.loads(line)
                        self.events_collected.append(event)
                    except:
                        pass
            
            tool_name = Path(script).stem
            if tool_name not in self.tools_used:
                self.tools_used.append(tool_name)
            
            return result.returncode == 0
            
        except subprocess.TimeoutExpired:
            print(f"   ⚠️  Tool timeout: {script}")
            return False
        except FileNotFoundError:
            print(f"   ⚠️  Tool not found: {script}")
            return False
        except Exception as e:
            print(f"   ❌ Error running {script}: {e}")
            return False
    
    def _load_events(self, filename: str) -> List[Dict]:
        """Load events from JSON file."""
        path = Path(filename)
        if not path.exists():
            return []
        
        try:
            with open(path) as f:
                return json.load(f)
        except:
            return []
    
    def _run_ml_classification(self, events: List[Dict]):
        """Run ML classification on collected events."""
        # Save events for ML
        events_file = self.output_dir / 'ml_input.json'
        with open(events_file, 'w') as f:
            json.dump([events], f)
        
        # Load pre-trained model if exists
        model_file = Path('models/akasha_model.pkl')
        if model_file.exists():
            self._run_tool('ml_classifier.py', [
                'classify', str(events_file), str(model_file)
            ])
        else:
            print("   ⚠️  No trained model found, skipping ML classification")
    
    def _correlate_events(self):
        """Correlate events across tools."""
        print("   Analyzing cross-tool correlations...")
        
        # Group by target
        by_target = {}
        for event in self.events_collected:
            target = event.get('target', event.get('target_binary', 'unknown'))
            if target not in by_target:
                by_target[target] = []
            by_target[target].append(event)
        
        print(f"   Found {len(by_target)} unique targets")
        
        # Analyze patterns
        patterns = {
            'crypto_operations': 0,
            'network_activity': 0,
            'suspicious_api_calls': 0,
            'memory_manipulation': 0
        }
        
        for events in by_target.values():
            for event in events:
                event_type = event.get('event_type', '')
                if 'crypto' in event_type:
                    patterns['crypto_operations'] += 1
                if 'network' in event_type:
                    patterns['network_activity'] += 1
                if event.get('suspicious_flags'):
                    patterns['suspicious_api_calls'] += 1
                if 'memory' in event_type:
                    patterns['memory_manipulation'] += 1
        
        print(f"   Patterns detected:")
        for pattern, count in patterns.items():
            if count > 0:
                print(f"      • {pattern}: {count}")
    
    def _generate_report(self, filename: str):
        """Generate comprehensive analysis report."""
        report_path = self.output_dir / filename
        
        with open(report_path, 'w') as f:
            f.write("# Akasha Analysis Report\n\n")
            f.write(f"**Session ID:** `{self.session_id}`\n")
            f.write(f"**Analyst:** {self.analyst_id}\n")
            f.write(f"**Date:** {datetime.utcnow().isoformat()}\n\n")
            
            f.write("## Summary\n\n")
            f.write(f"- **Tools Used:** {', '.join(self.tools_used)}\n")
            f.write(f"- **Events Collected:** {len(self.events_collected)}\n\n")
            
            f.write("## Event Breakdown\n\n")
            event_types = {}
            for event in self.events_collected:
                et = event.get('event_type', 'unknown')
                event_types[et] = event_types.get(et, 0) + 1
            
            for et, count in sorted(event_types.items(), key=lambda x: x[1], reverse=True):
                f.write(f"- **{et}:** {count}\n")
            
            f.write("\n## Detailed Events\n\n")
            for i, event in enumerate(self.events_collected[:50]):  # First 50
                f.write(f"### Event {i+1}: {event.get('event_type')}\n\n")
                f.write(f"```json\n{json.dumps(event, indent=2)}\n```\n\n")
            
            if len(self.events_collected) > 50:
                f.write(f"\n*... and {len(self.events_collected) - 50} more events*\n")
        
        print(f"   ✅ Report saved: {report_path}")
    
    def _generate_triage_report(self, sample_path: Path):
        """Generate quick triage report."""
        report_path = self.output_dir / 'triage_report.txt'
        
        with open(report_path, 'w') as f:
            f.write("=== AKASHA MALWARE TRIAGE REPORT ===\n\n")
            f.write(f"Sample: {sample_path}\n")
            f.write(f"Analyst: {self.analyst_id}\n")
            f.write(f"Date: {datetime.utcnow()}\n\n")
            
            f.write("VERDICT: ")
            
            # Simple heuristic
            suspicious_count = 0
            for event in self.events_collected:
                if event.get('suspicious_flags'):
                    suspicious_count += 1
            
            if suspicious_count > 5:
                f.write("⚠️  SUSPICIOUS\n")
            elif suspicious_count > 0:
                f.write("⚡ REQUIRES REVIEW\n")
            else:
                f.write("✅ LIKELY BENIGN\n")
            
            f.write(f"\nSuspicious indicators: {suspicious_count}\n")
            f.write(f"Total events: {len(self.events_collected)}\n")
        
        print(f"   ✅ Triage report: {report_path}")


def main():
    if len(sys.argv) < 2:
        print("Akasha Master Orchestrator v1.0\n")
        print("Available Workflows:")
        for name, desc in AkashaOrchestrator.WORKFLOWS.items():
            print(f"  • {name}: {desc}")
        print("\nUsage:")
        print("  orchestrate.py <workflow> <analyst> [args...]\n")
        print("Examples:")
        print("  orchestrate.py mobile_app alice --package com.example.app")
        print("  orchestrate.py binary_re alice --binary /bin/ls")
        print("  orchestrate.py malware_triage alice --sample malware.exe")
        print("  orchestrate.py full_stack alice --target app.apk")
        sys.exit(1)
    
    workflow = sys.argv[1]
    analyst = sys.argv[2] if len(sys.argv) > 2 else 'analyst'
    
    orchestrator = AkashaOrchestrator(analyst, Path('akasha_output'))
    
    # Parse args
    kwargs = {}
    for i in range(3, len(sys.argv), 2):
        if i + 1 < len(sys.argv):
            key = sys.argv[i].lstrip('-')
            value = sys.argv[i + 1]
            kwargs[key] = value
    
    # Run workflow
    orchestrator.run_workflow(workflow, **kwargs)
    
    print("\n" + "="*60)
    print("✅ WORKFLOW COMPLETE")
    print("="*60)


if __name__ == '__main__':
    main()
