#!/usr/bin/env python3
"""
Akasha tshark Adapter - Polyform Module
Version 1.0 - Final Release

This adapter transforms tshark/Wireshark captures into Akasha events.
Specialized for network behavior observation.

Philosophy:
  - Network-level ground truth
  - Captures actual traffic, not assumptions
  - No interpretation of intent
  - Human remains in control loop

Architecture:
  - Parses tshark JSON output
  - Can process pcap files
  - Produces canonical Akasha events
  - Zero coupling to live capture

Legal/Ethical Posture:
  - Capture analysis ONLY (not live interception)
  - No packet modification
  - No interpretation of "malicious" traffic
  - Pure behavioral documentation
"""

import json
from pathlib import Path
from typing import Dict, List, Optional, Iterator, Set, Tuple
from datetime import datetime
import hashlib
from collections import defaultdict
import subprocess


class TsharkAdapter:
    """
    Adapter for transforming tshark captures into Akasha events.
    
    Supports:
      - Parsing tshark JSON output
      - Processing pcap files
      - Protocol-level observation
      
    Output:
      - Canonical Akasha event format
      - Compatible with akasha_gate.py → akasha_archive.py flow
    """
    
    # Protocol categories for observation
    PROTOCOL_CATEGORIES = {
        'network': {'ip', 'ipv6', 'icmp', 'icmpv6', 'arp'},
        'transport': {'tcp', 'udp', 'sctp'},
        'application': {
            'http', 'https', 'tls', 'ssl', 'dns', 'ssh',
            'ftp', 'smtp', 'pop', 'imap'
        },
        'security': {'tls', 'ssl', 'ipsec', 'ssh'},
        'file_transfer': {'ftp', 'sftp', 'smb', 'nfs'},
        'messaging': {'smtp', 'pop', 'imap', 'xmpp'},
        'media': {'rtp', 'rtcp', 'sip', 'h323'}
    }
    
    def __init__(self, capture_source: str, analyst_id: str):
        """
        Initialize the tshark adapter.
        
        Args:
            capture_source: PCAP file or capture description
            analyst_id: ID of human analyst (for provenance)
        """
        self.capture_source = capture_source
        self.analyst_id = analyst_id
        self.session_id = self._generate_session_id()
        
        # Statistics tracking
        self.packet_count = 0
        self.protocol_counts = defaultdict(int)
        self.connections_observed = set()
        self.hosts_observed = set()
        self.dns_queries = []
        self.tls_handshakes = []
    
    def _generate_session_id(self) -> str:
        """Generate unique session identifier."""
        timestamp = datetime.utcnow().isoformat()
        blob = f"{self.capture_source}:{self.analyst_id}:{timestamp}"
        return hashlib.sha256(blob.encode()).hexdigest()[:16]
    
    def _categorize_protocol(self, protocol: str) -> str:
        """
        Categorize protocol by layer (descriptive only).
        
        Args:
            protocol: Protocol name
            
        Returns:
            Category name
        """
        protocol_lower = protocol.lower()
        
        for category, protocols in self.PROTOCOL_CATEGORIES.items():
            if protocol_lower in protocols:
                return category
        return 'other'
    
    def observe_packet(self,
                      packet_number: int,
                      timestamp: float,
                      protocols: List[str],
                      src_ip: Optional[str] = None,
                      dst_ip: Optional[str] = None,
                      src_port: Optional[int] = None,
                      dst_port: Optional[int] = None,
                      length: Optional[int] = None) -> Dict:
        """
        Record observation of a network packet.
        
        Args:
            packet_number: Packet number in capture
            timestamp: Packet timestamp
            protocols: Protocol stack
            src_ip: Source IP address
            dst_ip: Destination IP address
            src_port: Source port
            dst_port: Destination port
            length: Packet length
            
        Returns:
            Akasha event dictionary
        """
        self.packet_count += 1
        
        # Track protocols
        for protocol in protocols:
            self.protocol_counts[protocol] += 1
        
        # Track hosts
        if src_ip:
            self.hosts_observed.add(src_ip)
        if dst_ip:
            self.hosts_observed.add(dst_ip)
        
        # Track connection
        if src_ip and dst_ip and src_port and dst_port:
            conn = (src_ip, src_port, dst_ip, dst_port)
            self.connections_observed.add(conn)
        
        return {
            "event_type": "network_packet_observed",
            "tool": "tshark",
            "session": self.session_id,
            "capture_source": self.capture_source,
            "analyst": self.analyst_id,
            "timestamp": datetime.utcnow().isoformat() + "Z",
            "confidence": "certain",
            "payload": {
                "packet_number": packet_number,
                "packet_timestamp": timestamp,
                "protocols": protocols,
                "src_ip": src_ip,
                "dst_ip": dst_ip,
                "src_port": src_port,
                "dst_port": dst_port,
                "length": length
            }
        }
    
    def observe_connection(self,
                          src_ip: str,
                          src_port: int,
                          dst_ip: str,
                          dst_port: int,
                          protocol: str,
                          packets: int,
                          bytes_transferred: int,
                          duration: Optional[float] = None) -> Dict:
        """
        Record observation of a network connection.
        
        Args:
            src_ip: Source IP
            src_port: Source port
            dst_ip: Destination IP
            dst_port: Destination port
            protocol: Transport protocol
            packets: Number of packets
            bytes_transferred: Bytes transferred
            duration: Connection duration in seconds
            
        Returns:
            Akasha event dictionary
        """
        return {
            "event_type": "network_connection_observed",
            "tool": "tshark",
            "session": self.session_id,
            "capture_source": self.capture_source,
            "analyst": self.analyst_id,
            "timestamp": datetime.utcnow().isoformat() + "Z",
            "confidence": "high",
            "payload": {
                "src_ip": src_ip,
                "src_port": src_port,
                "dst_ip": dst_ip,
                "dst_port": dst_port,
                "protocol": protocol,
                "packets": packets,
                "bytes": bytes_transferred,
                "duration": duration
            }
        }
    
    def observe_dns_query(self,
                         query_name: str,
                         query_type: str,
                         response: Optional[str] = None,
                         response_time: Optional[float] = None,
                         server: Optional[str] = None) -> Dict:
        """
        Record observation of DNS query.
        
        Args:
            query_name: Domain being queried
            query_type: Query type (A, AAAA, MX, etc.)
            response: Response data
            response_time: Query response time
            server: DNS server queried
            
        Returns:
            Akasha event dictionary
        """
        query_record = {
            'name': query_name,
            'type': query_type,
            'response': response
        }
        self.dns_queries.append(query_record)
        
        return {
            "event_type": "dns_query_observed",
            "tool": "tshark",
            "session": self.session_id,
            "capture_source": self.capture_source,
            "analyst": self.analyst_id,
            "timestamp": datetime.utcnow().isoformat() + "Z",
            "confidence": "certain",
            "payload": {
                "query_name": query_name,
                "query_type": query_type,
                "response": response,
                "response_time": response_time,
                "dns_server": server
            }
        }
    
    def observe_tls_handshake(self,
                             client_ip: str,
                             server_ip: str,
                             server_name: Optional[str] = None,
                             cipher_suite: Optional[str] = None,
                             tls_version: Optional[str] = None,
                             certificate_cn: Optional[str] = None) -> Dict:
        """
        Record observation of TLS handshake.
        
        Args:
            client_ip: Client IP address
            server_ip: Server IP address
            server_name: SNI server name
            cipher_suite: Negotiated cipher suite
            tls_version: TLS version
            certificate_cn: Server certificate CN
            
        Returns:
            Akasha event dictionary
        """
        handshake_record = {
            'client': client_ip,
            'server': server_ip,
            'sni': server_name
        }
        self.tls_handshakes.append(handshake_record)
        
        return {
            "event_type": "tls_handshake_observed",
            "tool": "tshark",
            "session": self.session_id,
            "capture_source": self.capture_source,
            "analyst": self.analyst_id,
            "timestamp": datetime.utcnow().isoformat() + "Z",
            "confidence": "high",
            "payload": {
                "client_ip": client_ip,
                "server_ip": server_ip,
                "server_name": server_name,
                "cipher_suite": cipher_suite,
                "tls_version": tls_version,
                "certificate_cn": certificate_cn
            }
        }
    
    def observe_http_request(self,
                            client_ip: str,
                            server_ip: str,
                            method: str,
                            uri: str,
                            host: Optional[str] = None,
                            user_agent: Optional[str] = None) -> Dict:
        """
        Record observation of HTTP request.
        
        Args:
            client_ip: Client IP
            server_ip: Server IP
            method: HTTP method (GET, POST, etc.)
            uri: Request URI
            host: Host header
            user_agent: User-Agent header
            
        Returns:
            Akasha event dictionary
        """
        return {
            "event_type": "http_request_observed",
            "tool": "tshark",
            "session": self.session_id,
            "capture_source": self.capture_source,
            "analyst": self.analyst_id,
            "timestamp": datetime.utcnow().isoformat() + "Z",
            "confidence": "certain",
            "payload": {
                "client_ip": client_ip,
                "server_ip": server_ip,
                "method": method,
                "uri": uri,
                "host": host,
                "user_agent": user_agent
            }
        }
    
    def parse_tshark_json(self, json_path: Path) -> Iterator[Dict]:
        """
        Parse tshark JSON output and yield events.
        
        Generate tshark JSON with:
          tshark -r capture.pcap -T json > output.json
        
        Args:
            json_path: Path to tshark JSON output
            
        Yields:
            Akasha events
        """
        with open(json_path) as f:
            packets = json.load(f)
        
        for packet in packets:
            layers = packet.get('_source', {}).get('layers', {})
            
            # Extract frame info
            frame = layers.get('frame', {})
            packet_number = int(frame.get('frame.number', 0))
            timestamp = float(frame.get('frame.time_epoch', 0))
            length = int(frame.get('frame.len', 0))
            
            # Extract IP info
            ip_layer = layers.get('ip', {})
            src_ip = ip_layer.get('ip.src')
            dst_ip = ip_layer.get('ip.dst')
            
            # Extract transport info
            tcp_layer = layers.get('tcp', {})
            udp_layer = layers.get('udp', {})
            
            src_port = None
            dst_port = None
            
            if tcp_layer:
                src_port = int(tcp_layer.get('tcp.srcport', 0))
                dst_port = int(tcp_layer.get('tcp.dstport', 0))
            elif udp_layer:
                src_port = int(udp_layer.get('udp.srcport', 0))
                dst_port = int(udp_layer.get('udp.dstport', 0))
            
            # Extract protocols
            protocols = frame.get('frame.protocols', '').split(':')
            
            # Generate packet event
            yield self.observe_packet(
                packet_number=packet_number,
                timestamp=timestamp,
                protocols=protocols,
                src_ip=src_ip,
                dst_ip=dst_ip,
                src_port=src_port,
                dst_port=dst_port,
                length=length
            )
            
            # Generate protocol-specific events
            
            # DNS
            dns_layer = layers.get('dns', {})
            if dns_layer:
                query_name = dns_layer.get('dns.qry.name')
                query_type = dns_layer.get('dns.qry.type')
                
                if query_name:
                    yield self.observe_dns_query(
                        query_name=query_name,
                        query_type=query_type or 'A',
                        server=dst_ip
                    )
            
            # TLS
            tls_layer = layers.get('tls', {}) or layers.get('ssl', {})
            if tls_layer:
                handshake = tls_layer.get('tls.handshake', {})
                if handshake:
                    server_name = handshake.get('tls.handshake.extensions_server_name')
                    cipher = handshake.get('tls.handshake.ciphersuite')
                    version = tls_layer.get('tls.record.version')
                    
                    if src_ip and dst_ip:
                        yield self.observe_tls_handshake(
                            client_ip=src_ip,
                            server_ip=dst_ip,
                            server_name=server_name,
                            cipher_suite=cipher,
                            tls_version=version
                        )
            
            # HTTP
            http_layer = layers.get('http', {})
            if http_layer:
                method = http_layer.get('http.request.method')
                uri = http_layer.get('http.request.uri')
                host = http_layer.get('http.host')
                user_agent = http_layer.get('http.user_agent')
                
                if method and uri and src_ip and dst_ip:
                    yield self.observe_http_request(
                        client_ip=src_ip,
                        server_ip=dst_ip,
                        method=method,
                        uri=uri,
                        host=host,
                        user_agent=user_agent
                    )
    
    def parse_pcap_file(self, pcap_path: Path) -> Iterator[Dict]:
        """
        Parse pcap file using tshark and yield events.
        
        Args:
            pcap_path: Path to pcap file
            
        Yields:
            Akasha events
        """
        # Export to JSON
        import tempfile
        
        with tempfile.NamedTemporaryFile(mode='w', suffix='.json', delete=False) as tmp:
            tmp_path = Path(tmp.name)
        
        try:
            # Run tshark to convert pcap to JSON
            subprocess.run([
                'tshark',
                '-r', str(pcap_path),
                '-T', 'json'
            ], stdout=open(tmp_path, 'w'), check=True)
            
            # Parse the JSON
            yield from self.parse_tshark_json(tmp_path)
        
        finally:
            tmp_path.unlink()
    
    def generate_capture_summary(self) -> Dict:
        """
        Generate summary of network capture analysis.
        
        Returns:
            Summary event
        """
        # Categorize protocols
        categories = defaultdict(int)
        for protocol, count in self.protocol_counts.items():
            category = self._categorize_protocol(protocol)
            categories[category] += count
        
        return {
            "event_type": "capture_summary",
            "tool": "tshark",
            "session": self.session_id,
            "capture_source": self.capture_source,
            "analyst": self.analyst_id,
            "timestamp": datetime.utcnow().isoformat() + "Z",
            "confidence": "certain",
            "payload": {
                "total_packets": self.packet_count,
                "protocols_observed": dict(self.protocol_counts),
                "protocol_categories": dict(categories),
                "unique_hosts": len(self.hosts_observed),
                "connections_observed": len(self.connections_observed),
                "dns_queries": len(self.dns_queries),
                "tls_handshakes": len(self.tls_handshakes),
                "top_protocols": [
                    {"protocol": p, "count": c}
                    for p, c in sorted(
                        self.protocol_counts.items(),
                        key=lambda x: x[1],
                        reverse=True
                    )[:10]
                ]
            }
        }


def main():
    """Command-line interface for tshark adapter."""
    import sys
    
    if len(sys.argv) < 2:
        print("Akasha tshark Adapter v1.0 - Polyform Module")
        print("\nUsage:")
        print("  tshark_adapter.py parse-json <analyst> <tshark.json>")
        print("  tshark_adapter.py parse-pcap <analyst> <capture.pcap>")
        print("\nExamples:")
        print("  tshark_adapter.py parse-json alice capture.json")
        print("  tshark_adapter.py parse-pcap alice capture.pcap")
        print("\nGenerate tshark JSON with:")
        print("  tshark -r capture.pcap -T json > output.json")
        print("\nNote: parse-pcap requires tshark installed")
        sys.exit(1)
    
    command = sys.argv[1]
    
    if command == "parse-json":
        if len(sys.argv) < 4:
            print("Usage: parse-json <analyst> <tshark.json>")
            sys.exit(1)
        
        analyst = sys.argv[2]
        json_path = Path(sys.argv[3])
        
        adapter = TsharkAdapter(str(json_path), analyst)
        
        event_count = 0
        for event in adapter.parse_tshark_json(json_path):
            print(json.dumps(event))
            event_count += 1
        
        # Generate summary
        summary = adapter.generate_capture_summary()
        print(json.dumps(summary))
        
        print(f"\n✓ Processed {event_count} events", file=sys.stderr)
    
    elif command == "parse-pcap":
        if len(sys.argv) < 4:
            print("Usage: parse-pcap <analyst> <capture.pcap>")
            sys.exit(1)
        
        analyst = sys.argv[2]
        pcap_path = Path(sys.argv[3])
        
        adapter = TsharkAdapter(str(pcap_path), analyst)
        
        try:
            event_count = 0
            for event in adapter.parse_pcap_file(pcap_path):
                print(json.dumps(event))
                event_count += 1
            
            # Generate summary
            summary = adapter.generate_capture_summary()
            print(json.dumps(summary))
            
            print(f"\n✓ Processed {event_count} events", file=sys.stderr)
        
        except FileNotFoundError:
            print("Error: tshark not found. Install Wireshark/tshark first.", file=sys.stderr)
            sys.exit(1)
        except subprocess.CalledProcessError as e:
            print(f"Error running tshark: {e}", file=sys.stderr)
            sys.exit(1)
    
    else:
        print(f"Unknown command: {command}")
        sys.exit(1)


if __name__ == "__main__":
    main()
