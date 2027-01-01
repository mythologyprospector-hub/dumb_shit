#!/usr/bin/env python3
"""
Akasha Timeline Correlator
Version 1.0 - Final Release

This module correlates events from multiple adapters into unified timelines.
Produces temporal analysis and identifies temporal relationships.

Philosophy:
  - Time is the universal correlator
  - Events have temporal proximity
  - Patterns emerge from sequencing
  - Human interprets significance

Architecture:
  - Ingests events from all adapters
  - Builds unified temporal index
  - Discovers temporal patterns
  - Produces correlation events
  - Zero causal interpretation
"""

import json
from pathlib import Path
from typing import Dict, List, Optional, Tuple, Set, Iterator
from datetime import datetime, timedelta
from collections import defaultdict, Counter
import hashlib


class TimelineCorrelator:
    """
    Correlator for building unified timelines from Akasha events.
    
    Capabilities:
      - Multi-source event ingestion
      - Temporal indexing
      - Proximity detection
      - Pattern identification
      - Timeline visualization export
      
    Output:
      - Correlation events
      - Timeline snapshots
      - Pattern reports
    """
    
    def __init__(self, analyst_id: str, case_id: Optional[str] = None):
        """
        Initialize timeline correlator.
        
        Args:
            analyst_id: ID of human analyst
            case_id: Optional case identifier
        """
        self.analyst_id = analyst_id
        self.case_id = case_id or "untitled"
        self.session_id = self._generate_session_id()
        
        # Event storage
        self.events = []  # All events
        self.events_by_time = defaultdict(list)  # Timestamp -> events
        self.events_by_type = defaultdict(list)  # Type -> events
        self.events_by_source = defaultdict(list)  # Source -> events
        
        # Statistics
        self.total_events = 0
        self.time_range = None
        self.sources = set()
        self.event_types = Counter()
    
    def _generate_session_id(self) -> str:
        """Generate unique session identifier."""
        timestamp = datetime.utcnow().isoformat()
        blob = f"{self.analyst_id}:{timestamp}"
        return hashlib.sha256(blob.encode()).hexdigest()[:16]
    
    def _parse_timestamp(self, event: Dict) -> Optional[float]:
        """
        Extract timestamp from event.
        
        Args:
            event: Event dictionary
            
        Returns:
            Unix timestamp or None
        """
        # Try various timestamp fields
        for field in ['timestamp', 'start_time', 'created_at', 'time']:
            if field in event:
                value = event[field]
                
                # Handle various formats
                if isinstance(value, (int, float)):
                    return float(value)
                elif isinstance(value, str):
                    try:
                        # ISO format
                        dt = datetime.fromisoformat(value.replace('Z', '+00:00'))
                        return dt.timestamp()
                    except:
                        continue
        
        return None
    
    def ingest_event(self, event: Dict):
        """
        Ingest a single event into the timeline.
        
        Args:
            event: Event dictionary
        """
        # Extract metadata
        timestamp = self._parse_timestamp(event)
        event_type = event.get('event_type', 'unknown')
        source = event.get('tool', 'unknown')
        
        # Add to indices
        self.events.append(event)
        
        if timestamp:
            bucket = int(timestamp)
            self.events_by_time[bucket].append(event)
        
        self.events_by_type[event_type].append(event)
        self.events_by_source[source].append(event)
        
        # Update statistics
        self.total_events += 1
        self.sources.add(source)
        self.event_types[event_type] += 1
        
        # Update time range
        if timestamp:
            if self.time_range is None:
                self.time_range = (timestamp, timestamp)
            else:
                self.time_range = (
                    min(self.time_range[0], timestamp),
                    max(self.time_range[1], timestamp)
                )
    
    def ingest_file(self, file_path: Path):
        """
        Ingest events from a JSON file.
        
        Args:
            file_path: Path to JSON file containing events
        """
        with open(file_path) as f:
            data = json.load(f)
        
        # Handle both single event and arrays
        if isinstance(data, list):
            for event in data:
                self.ingest_event(event)
        else:
            self.ingest_event(data)
    
    def ingest_directory(self, dir_path: Path):
        """
        Ingest all JSON files from a directory.
        
        Args:
            dir_path: Path to directory
        """
        for file_path in dir_path.rglob('*.json'):
            try:
                self.ingest_file(file_path)
            except Exception as e:
                print(f"Error ingesting {file_path}: {e}")
    
    def get_events_in_range(self, 
                           start: float, 
                           end: float,
                           event_type: Optional[str] = None) -> List[Dict]:
        """
        Get events within a time range.
        
        Args:
            start: Start timestamp
            end: End timestamp
            event_type: Optional event type filter
            
        Returns:
            List of events
        """
        events = []
        
        for bucket in range(int(start), int(end) + 1):
            for event in self.events_by_time.get(bucket, []):
                timestamp = self._parse_timestamp(event)
                if timestamp and start <= timestamp <= end:
                    if event_type is None or event.get('event_type') == event_type:
                        events.append(event)
        
        return sorted(events, key=lambda e: self._parse_timestamp(e) or 0)
    
    def find_temporal_proximity(self,
                               time_window: int = 60,
                               min_events: int = 3) -> List[Dict]:
        """
        Find clusters of events in temporal proximity.
        
        Args:
            time_window: Time window in seconds
            min_events: Minimum events to form cluster
            
        Returns:
            List of proximity events
        """
        proximities = []
        
        # Slide window across timeline
        if not self.time_range:
            return proximities
        
        start, end = self.time_range
        current = start
        
        while current <= end:
            window_end = current + time_window
            events = self.get_events_in_range(current, window_end)
            
            if len(events) >= min_events:
                # Analyze cluster
                sources = set(e.get('tool') for e in events)
                types = set(e.get('event_type') for e in events)
                
                proximities.append({
                    'event_type': 'temporal_proximity_detected',
                    'tool': 'timeline_correlator',
                    'session_id': self.session_id,
                    'analyst_id': self.analyst_id,
                    'timestamp': datetime.utcnow().isoformat() + 'Z',
                    
                    'window_start': current,
                    'window_end': window_end,
                    'window_size': time_window,
                    
                    'event_count': len(events),
                    'unique_sources': len(sources),
                    'unique_types': len(types),
                    
                    'sources': list(sources),
                    'event_types': list(types),
                    
                    'events': [
                        {
                            'type': e.get('event_type'),
                            'tool': e.get('tool'),
                            'timestamp': self._parse_timestamp(e)
                        }
                        for e in events[:10]  # First 10
                    ]
                })
            
            current += time_window
        
        return proximities
    
    def find_event_sequences(self,
                            pattern: List[str],
                            max_gap: int = 300) -> List[Dict]:
        """
        Find sequences matching a pattern.
        
        Args:
            pattern: List of event types in sequence
            max_gap: Maximum time gap between events
            
        Returns:
            List of sequence matches
        """
        sequences = []
        
        if not pattern or not self.events:
            return sequences
        
        # Sort events by time
        sorted_events = sorted(
            [e for e in self.events if self._parse_timestamp(e)],
            key=lambda e: self._parse_timestamp(e)
        )
        
        # Search for pattern
        i = 0
        while i < len(sorted_events):
            # Try to match pattern starting at position i
            match_events = []
            pattern_idx = 0
            j = i
            
            while pattern_idx < len(pattern) and j < len(sorted_events):
                event = sorted_events[j]
                
                if event.get('event_type') == pattern[pattern_idx]:
                    match_events.append(event)
                    pattern_idx += 1
                    
                    # Check time gap
                    if pattern_idx < len(pattern) and j + 1 < len(sorted_events):
                        gap = (self._parse_timestamp(sorted_events[j + 1]) - 
                               self._parse_timestamp(event))
                        if gap > max_gap:
                            break
                
                j += 1
            
            # Complete match?
            if pattern_idx == len(pattern):
                first_time = self._parse_timestamp(match_events[0])
                last_time = self._parse_timestamp(match_events[-1])
                
                sequences.append({
                    'event_type': 'event_sequence_detected',
                    'tool': 'timeline_correlator',
                    'session_id': self.session_id,
                    'timestamp': datetime.utcnow().isoformat() + 'Z',
                    
                    'pattern': pattern,
                    'start_time': first_time,
                    'end_time': last_time,
                    'duration': last_time - first_time,
                    
                    'matched_events': [
                        {
                            'type': e.get('event_type'),
                            'tool': e.get('tool'),
                            'timestamp': self._parse_timestamp(e)
                        }
                        for e in match_events
                    ]
                })
            
            i += 1
        
        return sequences
    
    def analyze_periodicity(self,
                           event_type: str,
                           sample_period: int = 3600) -> Dict:
        """
        Analyze periodicity of specific event type.
        
        Args:
            event_type: Event type to analyze
            sample_period: Period for sampling in seconds
            
        Returns:
            Periodicity analysis event
        """
        events = self.events_by_type.get(event_type, [])
        
        if not events or not self.time_range:
            return {
                'event_type': 'periodicity_analyzed',
                'tool': 'timeline_correlator',
                'session_id': self.session_id,
                'timestamp': datetime.utcnow().isoformat() + 'Z',
                'analyzed_type': event_type,
                'result': 'insufficient_data'
            }
        
        # Count events per period
        start, end = self.time_range
        period_counts = []
        
        current = start
        while current <= end:
            period_end = current + sample_period
            count = len(self.get_events_in_range(current, period_end, event_type))
            period_counts.append(count)
            current += sample_period
        
        # Calculate statistics
        avg = sum(period_counts) / len(period_counts) if period_counts else 0
        max_count = max(period_counts) if period_counts else 0
        min_count = min(period_counts) if period_counts else 0
        
        # Check for periodicity
        non_zero = [c for c in period_counts if c > 0]
        is_periodic = len(non_zero) > 0 and len(set(non_zero)) == 1
        
        return {
            'event_type': 'periodicity_analyzed',
            'tool': 'timeline_correlator',
            'session_id': self.session_id,
            'timestamp': datetime.utcnow().isoformat() + 'Z',
            
            'analyzed_type': event_type,
            'sample_period': sample_period,
            'total_periods': len(period_counts),
            
            'avg_events_per_period': round(avg, 2),
            'max_events_per_period': max_count,
            'min_events_per_period': min_count,
            
            'is_periodic': is_periodic,
            'period_distribution': period_counts
        }
    
    def export_timeline(self,
                       output_path: Path,
                       format: str = 'json') -> None:
        """
        Export timeline to file.
        
        Args:
            output_path: Output file path
            format: Output format (json, csv, markdown)
        """
        if format == 'json':
            with open(output_path, 'w') as f:
                json.dump({
                    'metadata': {
                        'analyst_id': self.analyst_id,
                        'case_id': self.case_id,
                        'session_id': self.session_id,
                        'total_events': self.total_events,
                        'time_range': self.time_range,
                        'sources': list(self.sources)
                    },
                    'events': sorted(
                        self.events,
                        key=lambda e: self._parse_timestamp(e) or 0
                    )
                }, f, indent=2)
        
        elif format == 'markdown':
            with open(output_path, 'w') as f:
                f.write(f"# Timeline Analysis\n\n")
                f.write(f"**Case:** {self.case_id}\n")
                f.write(f"**Analyst:** {self.analyst_id}\n")
                f.write(f"**Total Events:** {self.total_events}\n\n")
                
                if self.time_range:
                    start = datetime.fromtimestamp(self.time_range[0])
                    end = datetime.fromtimestamp(self.time_range[1])
                    f.write(f"**Time Range:** {start} to {end}\n\n")
                
                f.write(f"## Events by Type\n\n")
                for event_type, count in self.event_types.most_common():
                    f.write(f"- {event_type}: {count}\n")
                
                f.write(f"\n## Timeline\n\n")
                sorted_events = sorted(
                    self.events,
                    key=lambda e: self._parse_timestamp(e) or 0
                )
                
                for event in sorted_events:
                    timestamp = self._parse_timestamp(event)
                    if timestamp:
                        dt = datetime.fromtimestamp(timestamp)
                        f.write(f"### {dt.isoformat()}\n")
                        f.write(f"**Type:** {event.get('event_type')}\n")
                        f.write(f"**Tool:** {event.get('tool')}\n\n")
    
    def generate_correlation_report(self) -> Dict:
        """
        Generate comprehensive correlation report.
        
        Returns:
            Report event
        """
        # Find all proximities
        proximities = self.find_temporal_proximity()
        
        return {
            'event_type': 'correlation_report_generated',
            'tool': 'timeline_correlator',
            'session_id': self.session_id,
            'analyst_id': self.analyst_id,
            'case_id': self.case_id,
            'timestamp': datetime.utcnow().isoformat() + 'Z',
            
            'summary': {
                'total_events': self.total_events,
                'time_range': self.time_range,
                'duration': (self.time_range[1] - self.time_range[0]) if self.time_range else 0,
                'sources': list(self.sources),
                'event_types': dict(self.event_types.most_common())
            },
            
            'correlations': {
                'temporal_proximities': len(proximities),
                'proximity_details': proximities[:10]  # Top 10
            }
        }


def main():
    """Command-line interface for timeline correlator."""
    import sys
    
    if len(sys.argv) < 2:
        print("Akasha Timeline Correlator v1.0")
        print("\nUsage:")
        print("  akasha_timeline.py ingest <analyst> <file_or_dir>")
        print("  akasha_timeline.py proximity <analyst> <file_or_dir> [window_seconds]")
        print("  akasha_timeline.py sequence <analyst> <file_or_dir> <type1> <type2> ...")
        print("  akasha_timeline.py report <analyst> <file_or_dir>")
        print("  akasha_timeline.py export <analyst> <file_or_dir> <output> [format]")
        print("\nExamples:")
        print("  akasha_timeline.py ingest alice events/")
        print("  akasha_timeline.py proximity alice events/ 60")
        print("  akasha_timeline.py sequence alice events/ file_analyzed network_flow_observed")
        print("  akasha_timeline.py report alice events/")
        print("  akasha_timeline.py export alice events/ timeline.md markdown")
        sys.exit(1)
    
    command = sys.argv[1]
    
    if command == "ingest":
        if len(sys.argv) < 4:
            print("Usage: ingest <analyst> <file_or_dir>")
            sys.exit(1)
        
        analyst = sys.argv[2]
        path = Path(sys.argv[3])
        
        correlator = TimelineCorrelator(analyst)
        
        if path.is_file():
            correlator.ingest_file(path)
        else:
            correlator.ingest_directory(path)
        
        print(f"✅ Ingested {correlator.total_events} events")
        print(f"   Sources: {', '.join(correlator.sources)}")
        if correlator.time_range:
            duration = correlator.time_range[1] - correlator.time_range[0]
            print(f"   Duration: {duration:.0f} seconds")
    
    elif command == "proximity":
        if len(sys.argv) < 4:
            print("Usage: proximity <analyst> <file_or_dir> [window_seconds]")
            sys.exit(1)
        
        analyst = sys.argv[2]
        path = Path(sys.argv[3])
        window = int(sys.argv[4]) if len(sys.argv) > 4 else 60
        
        correlator = TimelineCorrelator(analyst)
        
        if path.is_file():
            correlator.ingest_file(path)
        else:
            correlator.ingest_directory(path)
        
        proximities = correlator.find_temporal_proximity(time_window=window)
        
        print(f"🔍 Found {len(proximities)} temporal proximities")
        for prox in proximities:
            print(json.dumps(prox, indent=2))
    
    elif command == "report":
        if len(sys.argv) < 4:
            print("Usage: report <analyst> <file_or_dir>")
            sys.exit(1)
        
        analyst = sys.argv[2]
        path = Path(sys.argv[3])
        
        correlator = TimelineCorrelator(analyst)
        
        if path.is_file():
            correlator.ingest_file(path)
        else:
            correlator.ingest_directory(path)
        
        report = correlator.generate_correlation_report()
        print(json.dumps(report, indent=2))
    
    elif command == "export":
        if len(sys.argv) < 5:
            print("Usage: export <analyst> <file_or_dir> <output> [format]")
            sys.exit(1)
        
        analyst = sys.argv[2]
        path = Path(sys.argv[3])
        output = Path(sys.argv[4])
        format = sys.argv[5] if len(sys.argv) > 5 else 'json'
        
        correlator = TimelineCorrelator(analyst)
        
        if path.is_file():
            correlator.ingest_file(path)
        else:
            correlator.ingest_directory(path)
        
        correlator.export_timeline(output, format=format)
        print(f"✅ Exported timeline to {output}")
    
    else:
        print(f"Unknown command: {command}")
        sys.exit(1)


if __name__ == "__main__":
    main()
