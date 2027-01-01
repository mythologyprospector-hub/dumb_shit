#!/usr/bin/env python3
"""
Akasha NetFlow Adapter - Polyform Module
Version 1.0 - Final Release

This adapter transforms network traffic analysis into Akasha events.
Specialized for PCAP, NetFlow, connection logs, and traffic patterns.

Philosophy:
  - Networks transmit data between endpoints
  - Protocols are observable behaviors
  - Patterns emerge from volume and timing
  - Human decides what traffic means

Architecture:
  - Parses network capture formats
  - Analyzes traffic patterns
  - Produces canonical Akasha events
  - Zero interpretation of intent

Legal/Ethical Posture:
  - Analysis of network metadata only
  - No content inspection beyond headers
  - Documents observable communications
  - No inference about purpose
"""

import json
from pathlib import Path
from typing import Dict, List, Optional, Tuple, Set
from datetime import datetime
from collections import Counter, defaultdict
import hashlib


class NetFlowAdapter:
    """
    Adapter for network traffic analysis producing Akasha events.
    
    Capabilities:
      - Connection flow analysis
      - Protocol distribution
      - Bandwidth analysis
      - Temporal patterns
      - Endpoint profiling
      - Port usage analysis
      
    Output:
      - Canonical Akasha event format
      - Compatible with akasha_gate.py → akasha_archive.py flow
    """
    
    # Well-known ports
    WELL_KNOWN_PORTS = {
        20: 'FTP-DATA', 21: 'FTP', 22: 'SSH', 23: 'TELNET',
        25: 'SMTP', 53: 'DNS', 80: 'HTTP', 110: 'POP3',
        143: 'IMAP', 443: 'HTTPS', 445: 'SMB', 993: 'IMAPS',
        995: 'POP3S', 3306: 'MySQL', 3389: 'RDP', 5432: 'PostgreSQL',
        8080: 'HTTP-ALT', 8443: 'HTTPS-ALT'
    }
    
    def __init__(self, analyst_id: str, case_id: Optional[str] = None):
        """
        Initialize NetFlow adapter.
        
        Args:
            analyst_id: ID of human analyst
            case_id: Optional case identifier
        """
        self.analyst_id = analyst_id
        self.case_id = case_id or "untitled"
        self.session_id = self._generate_session_id()
        
        # Statistics
        self.flows_analyzed = 0
        self.total_bytes = 0
        self.total_packets = 0
        self.protocols = Counter()
        self.endpoints = defaultdict(lambda: {'bytes_sent': 0, 'bytes_recv': 0, 'connections': 0})
    
    def _generate_session_id(self) -> str:
        """Generate unique session identifier."""
        timestamp = datetime.utcnow().isoformat()
        blob = f"{self.analyst_id}:{timestamp}"
        return hashlib.sha256(blob.encode()).hexdigest()[:16]
    
    def _classify_port(self, port: int) -> str:
        """Classify port number."""
        if port in self.WELL_KNOWN_PORTS:
            return self.WELL_KNOWN_PORTS[port]
        elif port < 1024:
            return 'SYSTEM'
        elif port < 49152:
            return 'REGISTERED'
        else:
            return 'DYNAMIC'
    
    def observe_flow(self,
                    src_ip: str,
                    src_port: int,
                    dst_ip: str,
                    dst_port: int,
                    protocol: str,
                    start_time: float,
                    end_time: float,
                    bytes_sent: int,
                    bytes_recv: int,
                    packets_sent: int,
                    packets_recv: int,
                    flags: Optional[List[str]] = None) -> Dict:
        """
        Record observation of a network flow.
        
        Args:
            src_ip: Source IP address
            src_port: Source port
            dst_ip: Destination IP address
            dst_port: Destination port
            protocol: Protocol (TCP, UDP, ICMP, etc.)
            start_time: Flow start timestamp
            end_time: Flow end timestamp
            bytes_sent: Bytes sent
            bytes_recv: Bytes received
            packets_sent: Packets sent
            packets_recv: Packets received
            flags: TCP flags or other indicators
            
        Returns:
            Akasha event dictionary
        """
        duration = end_time - start_time
        total_bytes = bytes_sent + bytes_recv
        total_packets = packets_sent + packets_recv
        
        # Classify ports
        src_port_class = self._classify_port(src_port)
        dst_port_class = self._classify_port(dst_port)
        
        # Calculate metrics
        bytes_per_second = total_bytes / duration if duration > 0 else 0
        packets_per_second = total_packets / duration if duration > 0 else 0
        avg_packet_size = total_bytes / total_packets if total_packets > 0 else 0
        
        event = {
            'event_type': 'network_flow_observed',
            'tool': 'netflow',
            'session_id': self.session_id,
            'analyst_id': self.analyst_id,
            'case_id': self.case_id,
            'timestamp': datetime.utcnow().isoformat() + 'Z',
            
            # Flow identifiers
            'src_ip': src_ip,
            'src_port': src_port,
            'src_port_class': src_port_class,
            'dst_ip': dst_ip,
            'dst_port': dst_port,
            'dst_port_class': dst_port_class,
            'protocol': protocol,
            
            # Timing
            'start_time': start_time,
            'end_time': end_time,
            'duration': round(duration, 3),
            
            # Volume
            'bytes_sent': bytes_sent,
            'bytes_recv': bytes_recv,
            'total_bytes': total_bytes,
            'packets_sent': packets_sent,
            'packets_recv': packets_recv,
            'total_packets': total_packets,
            
            # Metrics
            'bytes_per_second': round(bytes_per_second, 2),
            'packets_per_second': round(packets_per_second, 2),
            'avg_packet_size': round(avg_packet_size, 2),
            
            # Flags
            'flags': flags or []
        }
        
        # Update statistics
        self.flows_analyzed += 1
        self.total_bytes += total_bytes
        self.total_packets += total_packets
        self.protocols[protocol] += 1
        
        self.endpoints[src_ip]['bytes_sent'] += bytes_sent
        self.endpoints[src_ip]['connections'] += 1
        self.endpoints[dst_ip]['bytes_recv'] += bytes_recv
        
        return event
    
    def observe_dns_query(self,
                         src_ip: str,
                         query: str,
                         query_type: str,
                         response: Optional[List[str]] = None,
                         timestamp: Optional[float] = None) -> Dict:
        """
        Record observation of DNS query.
        
        Args:
            src_ip: Source IP making query
            query: Domain name queried
            query_type: Query type (A, AAAA, MX, etc.)
            response: List of resolved addresses
            timestamp: Query timestamp
            
        Returns:
            Akasha event dictionary
        """
        return {
            'event_type': 'dns_query_observed',
            'tool': 'netflow',
            'session_id': self.session_id,
            'analyst_id': self.analyst_id,
            'timestamp': timestamp or datetime.utcnow().timestamp(),
            
            'src_ip': src_ip,
            'query': query,
            'query_type': query_type,
            'response': response or [],
            'response_count': len(response) if response else 0
        }
    
    def analyze_temporal_pattern(self,
                                flows: List[Dict],
                                time_window: int = 60) -> Dict:
        """
        Analyze temporal patterns in network flows.
        
        Args:
            flows: List of flow observations
            time_window: Time window in seconds for bucketing
            
        Returns:
            Temporal pattern event
        """
        # Bucket flows by time window
        buckets = defaultdict(lambda: {'count': 0, 'bytes': 0, 'packets': 0})
        
        for flow in flows:
            start_time = flow.get('start_time', 0)
            bucket = int(start_time // time_window) * time_window
            
            buckets[bucket]['count'] += 1
            buckets[bucket]['bytes'] += flow.get('total_bytes', 0)
            buckets[bucket]['packets'] += flow.get('total_packets', 0)
        
        # Calculate statistics
        bucket_counts = [b['count'] for b in buckets.values()]
        if bucket_counts:
            avg_flows = sum(bucket_counts) / len(bucket_counts)
            max_flows = max(bucket_counts)
            min_flows = min(bucket_counts)
        else:
            avg_flows = max_flows = min_flows = 0
        
        return {
            'event_type': 'temporal_pattern_analyzed',
            'tool': 'netflow',
            'session_id': self.session_id,
            'timestamp': datetime.utcnow().isoformat() + 'Z',
            
            'time_window': time_window,
            'bucket_count': len(buckets),
            'avg_flows_per_window': round(avg_flows, 2),
            'max_flows_per_window': max_flows,
            'min_flows_per_window': min_flows,
            'total_flows': len(flows)
        }
    
    def profile_endpoint(self, ip_address: str, flows: List[Dict]) -> Dict:
        """
        Create profile of an endpoint based on its flows.
        
        Args:
            ip_address: IP address to profile
            flows: List of flows involving this endpoint
            
        Returns:
            Endpoint profile event
        """
        # Filter flows for this endpoint
        as_source = [f for f in flows if f.get('src_ip') == ip_address]
        as_dest = [f for f in flows if f.get('dst_ip') == ip_address]
        
        # Analyze protocols
        protocols_used = Counter()
        for flow in as_source + as_dest:
            protocols_used[flow.get('protocol', 'unknown')] += 1
        
        # Analyze ports
        dst_ports = Counter()
        src_ports = Counter()
        
        for flow in as_source:
            dst_ports[flow.get('dst_port')] += 1
        
        for flow in as_dest:
            src_ports[flow.get('dst_port')] += 1
        
        # Calculate totals
        total_sent = sum(f.get('bytes_sent', 0) for f in as_source)
        total_recv = sum(f.get('bytes_recv', 0) for f in as_dest)
        
        return {
            'event_type': 'endpoint_profiled',
            'tool': 'netflow',
            'session_id': self.session_id,
            'timestamp': datetime.utcnow().isoformat() + 'Z',
            
            'ip_address': ip_address,
            
            # Connection counts
            'connections_initiated': len(as_source),
            'connections_received': len(as_dest),
            'total_connections': len(as_source) + len(as_dest),
            
            # Volume
            'bytes_sent': total_sent,
            'bytes_received': total_recv,
            'total_bytes': total_sent + total_recv,
            
            # Protocols
            'protocols': dict(protocols_used.most_common()),
            
            # Ports
            'top_destination_ports': dict(dst_ports.most_common(10)),
            'top_source_ports': dict(src_ports.most_common(10))
        }
    
    def detect_port_scan(self, 
                        flows: List[Dict],
                        threshold: int = 10,
                        time_window: int = 60) -> List[Dict]:
        """
        Detect potential port scanning activity.
        
        Args:
            flows: List of flow observations
            threshold: Minimum unique ports to flag
            time_window: Time window for analysis
            
        Returns:
            List of port scan detection events
        """
        # Group flows by source IP and time window
        activity = defaultdict(lambda: defaultdict(set))
        
        for flow in flows:
            src_ip = flow.get('src_ip')
            dst_ip = flow.get('dst_ip')
            dst_port = flow.get('dst_port')
            start_time = flow.get('start_time', 0)
            
            bucket = int(start_time // time_window)
            activity[src_ip][bucket].add((dst_ip, dst_port))
        
        # Detect scanning patterns
        detections = []
        
        for src_ip, buckets in activity.items():
            for bucket, targets in buckets.items():
                unique_ports = len(set(port for _, port in targets))
                unique_hosts = len(set(ip for ip, _ in targets))
                
                if unique_ports >= threshold:
                    detections.append({
                        'event_type': 'port_scan_detected',
                        'tool': 'netflow',
                        'session_id': self.session_id,
                        'timestamp': datetime.utcnow().isoformat() + 'Z',
                        
                        'src_ip': src_ip,
                        'time_window_start': bucket * time_window,
                        'unique_ports_contacted': unique_ports,
                        'unique_hosts_contacted': unique_hosts,
                        'total_connections': len(targets),
                        
                        'scan_type': 'horizontal' if unique_hosts > unique_ports else 'vertical'
                    })
        
        return detections
    
    def generate_session_summary(self) -> Dict:
        """
        Generate summary of network analysis session.
        
        Returns:
            Session summary event
        """
        # Find top talkers
        top_senders = sorted(
            self.endpoints.items(),
            key=lambda x: x[1]['bytes_sent'],
            reverse=True
        )[:10]
        
        top_receivers = sorted(
            self.endpoints.items(),
            key=lambda x: x[1]['bytes_recv'],
            reverse=True
        )[:10]
        
        return {
            'event_type': 'netflow_session_summary',
            'tool': 'netflow',
            'session_id': self.session_id,
            'analyst_id': self.analyst_id,
            'case_id': self.case_id,
            'timestamp': datetime.utcnow().isoformat() + 'Z',
            
            'statistics': {
                'flows_analyzed': self.flows_analyzed,
                'total_bytes': self.total_bytes,
                'total_packets': self.total_packets,
                'unique_endpoints': len(self.endpoints),
                'protocols': dict(self.protocols)
            },
            
            'top_senders': [
                {'ip': ip, 'bytes': data['bytes_sent']}
                for ip, data in top_senders
            ],
            
            'top_receivers': [
                {'ip': ip, 'bytes': data['bytes_recv']}
                for ip, data in top_receivers
            ]
        }


def main():
    """Command-line interface for NetFlow adapter."""
    import sys
    
    if len(sys.argv) < 2:
        print("Akasha NetFlow Adapter v1.0 - Polyform Module")
        print("\nUsage:")
        print("  netflow_adapter.py flow <analyst> <src_ip> <src_port> <dst_ip> <dst_port> <protocol>")
        print("  netflow_adapter.py dns <analyst> <src_ip> <query> <type>")
        print("  netflow_adapter.py demo <analyst>")
        print("\nExamples:")
        print("  netflow_adapter.py flow alice 192.168.1.100 49152 10.0.0.1 443 TCP")
        print("  netflow_adapter.py dns alice 192.168.1.100 example.com A")
        print("  netflow_adapter.py demo alice")
        sys.exit(1)
    
    command = sys.argv[1]
    
    if command == "demo":
        if len(sys.argv) < 3:
            print("Usage: demo <analyst>")
            sys.exit(1)
        
        analyst = sys.argv[2]
        adapter = NetFlowAdapter(analyst, case_id="DEMO-001")
        
        print("🌐 NetFlow Adapter Demo\n")
        
        # Simulate some flows
        flows = []
        
        # Normal web traffic
        flow1 = adapter.observe_flow(
            src_ip='192.168.1.100',
            src_port=49152,
            dst_ip='93.184.216.34',
            dst_port=443,
            protocol='TCP',
            start_time=1704067200.0,
            end_time=1704067205.0,
            bytes_sent=1500,
            bytes_recv=45000,
            packets_sent=10,
            packets_recv=35
        )
        flows.append(flow1)
        print("✅ Observed HTTPS flow")
        
        # DNS query
        dns = adapter.observe_dns_query(
            src_ip='192.168.1.100',
            query='example.com',
            query_type='A',
            response=['93.184.216.34']
        )
        print("✅ Observed DNS query")
        
        # Potential scan
        for port in range(20, 100):
            scan_flow = adapter.observe_flow(
                src_ip='192.168.1.200',
                src_port=50000,
                dst_ip='10.0.0.1',
                dst_port=port,
                protocol='TCP',
                start_time=1704067200.0 + port,
                end_time=1704067200.0 + port + 0.1,
                bytes_sent=60,
                bytes_recv=0,
                packets_sent=1,
                packets_recv=0
            )
            flows.append(scan_flow)
        
        print("✅ Simulated port scan activity")
        
        # Detect scans
        scans = adapter.detect_port_scan(flows, threshold=10)
        print(f"🚨 Detected {len(scans)} potential port scans")
        
        # Profile endpoints
        profile = adapter.profile_endpoint('192.168.1.100', flows)
        print(f"📊 Profiled endpoint: {profile['connections_initiated']} connections")
        
        # Generate summary
        summary = adapter.generate_session_summary()
        print(f"\n📈 Session Summary:")
        print(f"   Flows: {summary['statistics']['flows_analyzed']}")
        print(f"   Bytes: {summary['statistics']['total_bytes']}")
        print(f"   Endpoints: {summary['statistics']['unique_endpoints']}")
        
        print("\n✅ Demo complete")
    
    else:
        print(f"Unknown command: {command}")
        sys.exit(1)


if __name__ == "__main__":
    main()
