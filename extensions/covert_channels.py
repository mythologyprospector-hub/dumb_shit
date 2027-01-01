#!/usr/bin/env python3
"""
Covert Channels - Hidden Communication Framework
Version 1.0 - "Whispers in the Wire"

Hide data in plain sight using steganography, timing channels,
protocol manipulation, and other covert communication methods.

Philosophy:
  - Security through obscurity + encryption
  - Multiple layers of concealment
  - Plausible deniability
  - Resistant to deep packet inspection

Channels Supported:
  - DNS tunneling
  - ICMP echo payload
  - HTTP header manipulation
  - TCP timing channel
  - Image steganography
  - Audio steganography
  - Whitespace encoding

Legal Notice:
  - For authorized penetration testing only
  - Educational and research purposes
  - Requires explicit permission
"""

import base64
import hashlib
import zlib
import struct
import random
import time
from typing import Dict, List, Optional, Tuple, Union
from datetime import datetime
import logging

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class CovertChannel:
    """Base class for covert communication channels."""
    
    def __init__(self, key: bytes):
        """
        Initialize covert channel.
        
        Args:
            key: Encryption key (32 bytes for AES-256)
        """
        self.key = key
        self.channel_id = self._generate_channel_id()
    
    def _generate_channel_id(self) -> str:
        """Generate unique channel identifier."""
        h = hashlib.sha256(self.key + str(time.time()).encode())
        return h.hexdigest()[:8]
    
    def _xor_encrypt(self, data: bytes) -> bytes:
        """Simple XOR encryption (layer 1)."""
        key_repeated = (self.key * (len(data) // len(self.key) + 1))[:len(data)]
        return bytes(a ^ b for a, b in zip(data, key_repeated))
    
    def _compress(self, data: bytes) -> bytes:
        """Compress data to reduce size."""
        return zlib.compress(data, level=9)
    
    def _decompress(self, data: bytes) -> bytes:
        """Decompress data."""
        return zlib.decompress(data)
    
    def encode(self, data: bytes) -> bytes:
        """
        Encode data for transmission.
        
        Steps:
        1. Compress
        2. XOR encrypt
        3. Add checksum
        
        Args:
            data: Raw data to encode
            
        Returns:
            Encoded data ready for covert transmission
        """
        # Compress
        compressed = self._compress(data)
        
        # Encrypt
        encrypted = self._xor_encrypt(compressed)
        
        # Add checksum
        checksum = hashlib.sha256(encrypted).digest()[:4]
        
        return checksum + encrypted
    
    def decode(self, encoded: bytes) -> Optional[bytes]:
        """
        Decode received data.
        
        Args:
            encoded: Encoded data from covert channel
            
        Returns:
            Original data or None if checksum fails
        """
        # Extract checksum
        checksum = encoded[:4]
        encrypted = encoded[4:]
        
        # Verify checksum
        expected = hashlib.sha256(encrypted).digest()[:4]
        if checksum != expected:
            logger.error("Checksum mismatch - data corrupted")
            return None
        
        # Decrypt
        compressed = self._xor_encrypt(encrypted)
        
        # Decompress
        try:
            data = self._decompress(compressed)
            return data
        except Exception as e:
            logger.error(f"Decompression failed: {e}")
            return None


class DNSTunnelChannel(CovertChannel):
    """
    Hide data in DNS queries.
    
    Technique:
      - Encode data as subdomain labels
      - Use TXT record responses for return channel
      - Looks like normal DNS traffic
      - Bypasses many firewalls
    """
    
    def __init__(self, key: bytes, domain: str):
        """
        Initialize DNS tunnel channel.
        
        Args:
            key: Encryption key
            domain: Base domain (e.g., 'example.com')
        """
        super().__init__(key)
        self.domain = domain
        self.max_label_length = 63  # DNS label max
        self.max_query_length = 253  # DNS name max
    
    def create_query(self, data: bytes) -> List[str]:
        """
        Create DNS queries containing data.
        
        Args:
            data: Data to transmit
            
        Returns:
            List of DNS queries
        """
        # Encode data
        encoded = self.encode(data)
        
        # Base32 encode for DNS-safe characters
        b32 = base64.b32encode(encoded).decode().lower().rstrip('=')
        
        # Split into DNS labels
        queries = []
        pos = 0
        
        while pos < len(b32):
            # Build query with multiple labels
            labels = []
            query_len = len(self.domain) + 1  # +1 for final dot
            
            while pos < len(b32) and query_len < self.max_query_length:
                # Take chunk that fits in label
                chunk_size = min(self.max_label_length, len(b32) - pos)
                chunk = b32[pos:pos + chunk_size]
                
                if query_len + len(chunk) + 1 > self.max_query_length:
                    break
                
                labels.append(chunk)
                query_len += len(chunk) + 1  # +1 for dot
                pos += chunk_size
            
            # Construct full query
            query = '.'.join(labels) + '.' + self.domain
            queries.append(query)
        
        logger.info(f"📡 Created {len(queries)} DNS queries")
        return queries
    
    def extract_from_query(self, query: str) -> Optional[bytes]:
        """
        Extract data from DNS query.
        
        Args:
            query: DNS query string
            
        Returns:
            Decoded data or None
        """
        # Remove domain
        if not query.endswith('.' + self.domain):
            logger.error("Invalid domain")
            return None
        
        subdomain = query[:-len(self.domain)-1]
        
        # Remove dots
        b32 = subdomain.replace('.', '')
        
        # Pad base32
        padding = (8 - len(b32) % 8) % 8
        b32 += '=' * padding
        
        # Decode
        try:
            encoded = base64.b32decode(b32.upper())
            return self.decode(encoded)
        except Exception as e:
            logger.error(f"Decoding failed: {e}")
            return None


class ICMPPayloadChannel(CovertChannel):
    """
    Hide data in ICMP echo request/reply payloads.
    
    Technique:
      - Standard ICMP packets have data payload
      - Usually ignored by firewalls
      - Looks like normal ping traffic
    """
    
    def __init__(self, key: bytes):
        super().__init__(key)
        self.sequence = 0
    
    def create_packet(self, data: bytes) -> Dict:
        """
        Create ICMP packet containing data.
        
        Args:
            data: Data to transmit
            
        Returns:
            ICMP packet specification
        """
        # Encode data
        encoded = self.encode(data)
        
        # Split into MTU-sized chunks (typically 1500 bytes)
        mtu = 1472  # 1500 - IP header (20) - ICMP header (8)
        chunks = [encoded[i:i+mtu] for i in range(0, len(encoded), mtu)]
        
        packets = []
        for chunk in chunks:
            self.sequence += 1
            
            packet = {
                'type': 8,  # Echo request
                'code': 0,
                'sequence': self.sequence,
                'identifier': 0x4B5A,  # Magic identifier
                'payload': chunk
            }
            packets.append(packet)
        
        logger.info(f"📡 Created {len(packets)} ICMP packets")
        return packets
    
    def extract_from_packet(self, packet: Dict) -> Optional[bytes]:
        """
        Extract data from ICMP packet.
        
        Args:
            packet: ICMP packet dict
            
        Returns:
            Decoded data or None
        """
        if packet.get('identifier') != 0x4B5A:
            logger.error("Invalid magic identifier")
            return None
        
        payload = packet.get('payload', b'')
        return self.decode(payload)


class HTTPHeaderChannel(CovertChannel):
    """
    Hide data in HTTP headers.
    
    Technique:
      - Use custom or modified headers
      - Looks like normal HTTP traffic
      - Hard to detect without deep inspection
    """
    
    def __init__(self, key: bytes):
        super().__init__(key)
        self.header_name = 'X-Request-ID'  # Innocuous header name
    
    def create_headers(self, data: bytes) -> Dict[str, str]:
        """
        Create HTTP headers containing data.
        
        Args:
            data: Data to transmit
            
        Returns:
            HTTP headers dict
        """
        # Encode data
        encoded = self.encode(data)
        
        # Base64 encode for header safety
        b64 = base64.b64encode(encoded).decode()
        
        # Split across multiple headers if needed
        max_header_len = 4096
        headers = {}
        
        if len(b64) <= max_header_len:
            headers[self.header_name] = b64
        else:
            # Split into multiple headers
            for i in range(0, len(b64), max_header_len):
                chunk = b64[i:i+max_header_len]
                headers[f"{self.header_name}-{i//max_header_len}"] = chunk
        
        # Add decoy headers for camouflage
        headers.update({
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64)',
            'Accept': 'text/html,application/json',
            'Accept-Language': 'en-US,en;q=0.9',
            'Accept-Encoding': 'gzip, deflate',
            'Connection': 'keep-alive'
        })
        
        logger.info(f"📡 Created HTTP headers with {len(headers)} entries")
        return headers
    
    def extract_from_headers(self, headers: Dict[str, str]) -> Optional[bytes]:
        """
        Extract data from HTTP headers.
        
        Args:
            headers: HTTP headers dict
            
        Returns:
            Decoded data or None
        """
        # Find our headers
        data_headers = {}
        for name, value in headers.items():
            if name.startswith(self.header_name):
                data_headers[name] = value
        
        if not data_headers:
            logger.error("No data headers found")
            return None
        
        # Reconstruct data
        if self.header_name in data_headers:
            b64 = data_headers[self.header_name]
        else:
            # Multiple headers - sort and concatenate
            sorted_headers = sorted(data_headers.items())
            b64 = ''.join(v for k, v in sorted_headers)
        
        # Decode
        try:
            encoded = base64.b64decode(b64)
            return self.decode(encoded)
        except Exception as e:
            logger.error(f"Decoding failed: {e}")
            return None


class TimingChannel(CovertChannel):
    """
    Hide data in timing of packets.
    
    Technique:
      - Vary inter-packet delays
      - Binary encoding: short delay = 0, long delay = 1
      - Very hard to detect
      - Low bandwidth but highly covert
    """
    
    def __init__(self, key: bytes, short_delay: float = 0.1, long_delay: float = 0.5):
        """
        Initialize timing channel.
        
        Args:
            key: Encryption key
            short_delay: Delay for bit 0 (seconds)
            long_delay: Delay for bit 1 (seconds)
        """
        super().__init__(key)
        self.short_delay = short_delay
        self.long_delay = long_delay
        self.threshold = (short_delay + long_delay) / 2
    
    def create_timing_sequence(self, data: bytes) -> List[float]:
        """
        Create timing sequence for data.
        
        Args:
            data: Data to transmit
            
        Returns:
            List of delays (seconds)
        """
        # Encode data
        encoded = self.encode(data)
        
        # Convert to bits
        bits = ''.join(format(byte, '08b') for byte in encoded)
        
        # Create timing sequence
        delays = []
        for bit in bits:
            if bit == '0':
                delays.append(self.short_delay)
            else:
                delays.append(self.long_delay)
        
        logger.info(f"📡 Created timing sequence: {len(delays)} bits")
        logger.info(f"   Transmission time: ~{sum(delays):.1f}s")
        
        return delays
    
    def extract_from_timing(self, timestamps: List[float]) -> Optional[bytes]:
        """
        Extract data from timing measurements.
        
        Args:
            timestamps: List of packet timestamps
            
        Returns:
            Decoded data or None
        """
        if len(timestamps) < 2:
            return None
        
        # Calculate inter-packet delays
        delays = [timestamps[i+1] - timestamps[i] for i in range(len(timestamps)-1)]
        
        # Convert delays to bits
        bits = []
        for delay in delays:
            if delay < self.threshold:
                bits.append('0')
            else:
                bits.append('1')
        
        # Convert bits to bytes
        bit_string = ''.join(bits)
        
        # Pad to byte boundary
        padding = (8 - len(bit_string) % 8) % 8
        bit_string += '0' * padding
        
        # Convert to bytes
        encoded = bytes(int(bit_string[i:i+8], 2) for i in range(0, len(bit_string), 8))
        
        return self.decode(encoded)


class ImageSteganography(CovertChannel):
    """
    Hide data in image pixels (LSB steganography).
    
    Technique:
      - Modify least significant bit of pixels
      - Imperceptible to human eye
      - High capacity
    """
    
    def __init__(self, key: bytes):
        super().__init__(key)
    
    def embed_in_pixels(self, image_data: bytes, secret_data: bytes) -> bytes:
        """
        Embed data in image pixels.
        
        Args:
            image_data: Raw image pixel data
            secret_data: Data to hide
            
        Returns:
            Modified image data
        """
        # Encode data
        encoded = self.encode(secret_data)
        
        # Add length header
        length = len(encoded)
        header = struct.pack('>I', length)
        full_data = header + encoded
        
        # Convert to bits
        bits = ''.join(format(byte, '08b') for byte in full_data)
        
        # Check capacity
        max_bits = len(image_data)
        if len(bits) > max_bits:
            raise ValueError(f"Data too large: {len(bits)} bits > {max_bits} pixels")
        
        # Modify LSB of each pixel
        modified = bytearray(image_data)
        for i, bit in enumerate(bits):
            modified[i] = (modified[i] & 0xFE) | int(bit)
        
        logger.info(f"🖼️  Embedded {len(secret_data)} bytes in {len(image_data)} pixels")
        logger.info(f"   Capacity used: {len(bits) / max_bits * 100:.2f}%")
        
        return bytes(modified)
    
    def extract_from_pixels(self, image_data: bytes) -> Optional[bytes]:
        """
        Extract data from image pixels.
        
        Args:
            image_data: Image pixel data
            
        Returns:
            Hidden data or None
        """
        # Extract length header (first 32 bits)
        length_bits = ''.join(str(image_data[i] & 1) for i in range(32))
        length = struct.unpack('>I', bytes(int(length_bits[i:i+8], 2) for i in range(0, 32, 8)))[0]
        
        # Extract data
        data_bits = ''.join(str(image_data[i] & 1) for i in range(32, 32 + length * 8))
        encoded = bytes(int(data_bits[i:i+8], 2) for i in range(0, len(data_bits), 8))
        
        return self.decode(encoded)


class WhitespaceChannel(CovertChannel):
    """
    Hide data in whitespace (spaces vs tabs).
    
    Technique:
      - Use spaces and tabs to encode binary
      - Invisible in most text
      - Works in source code, documents, etc.
    """
    
    def __init__(self, key: bytes):
        super().__init__(key)
        self.space = ' '
        self.tab = '\t'
    
    def embed_in_text(self, cover_text: str, secret_data: bytes) -> str:
        """
        Embed data in text whitespace.
        
        Args:
            cover_text: Original text
            secret_data: Data to hide
            
        Returns:
            Modified text with hidden data
        """
        # Encode data
        encoded = self.encode(secret_data)
        
        # Convert to bits
        bits = ''.join(format(byte, '08b') for byte in encoded)
        
        # Add whitespace encoding to end of each line
        lines = cover_text.split('\n')
        modified_lines = []
        bit_index = 0
        
        for line in lines:
            if bit_index < len(bits):
                # Encode bits in trailing whitespace
                ws = ''
                while bit_index < len(bits) and len(ws) < 40:  # Max 40 chars per line
                    if bits[bit_index] == '0':
                        ws += self.space
                    else:
                        ws += self.tab
                    bit_index += 1
                
                modified_lines.append(line + ws)
            else:
                modified_lines.append(line)
        
        logger.info(f"📝 Embedded {len(secret_data)} bytes in text whitespace")
        logger.info(f"   Lines modified: {bit_index // 40 + 1}")
        
        return '\n'.join(modified_lines)
    
    def extract_from_text(self, text: str) -> Optional[bytes]:
        """
        Extract data from text whitespace.
        
        Args:
            text: Text with hidden data
            
        Returns:
            Hidden data or None
        """
        # Extract trailing whitespace from each line
        bits = []
        for line in text.split('\n'):
            # Get trailing whitespace
            stripped = line.rstrip()
            ws = line[len(stripped):]
            
            # Convert to bits
            for char in ws:
                if char == self.space:
                    bits.append('0')
                elif char == self.tab:
                    bits.append('1')
        
        if not bits:
            return None
        
        # Convert to bytes
        bit_string = ''.join(bits)
        padding = (8 - len(bit_string) % 8) % 8
        bit_string += '0' * padding
        
        encoded = bytes(int(bit_string[i:i+8], 2) for i in range(0, len(bit_string), 8))
        
        return self.decode(encoded)


def main():
    """Demo covert channels."""
    
    print("\n" + "="*70)
    print("🕵️  COVERT CHANNELS - Hidden Communication")
    print("="*70)
    
    key = b'MySecretKey12345' * 2  # 32 bytes
    secret_message = b"The package is ready for pickup at midnight"
    
    print(f"\n📨 Secret Message: {secret_message.decode()}")
    print(f"📏 Length: {len(secret_message)} bytes")
    
    # Demo 1: DNS Tunnel
    print("\n" + "-"*70)
    print("1. DNS TUNNEL CHANNEL")
    print("-"*70)
    
    dns = DNSTunnelChannel(key, 'example.com')
    queries = dns.create_query(secret_message)
    
    print(f"\n📡 Generated DNS queries:")
    for q in queries[:3]:  # Show first 3
        print(f"   {q}")
    if len(queries) > 3:
        print(f"   ... and {len(queries) - 3} more")
    
    # Simulate transmission and extraction
    extracted = dns.extract_from_query(queries[0])
    if extracted:
        print(f"\n✅ Extracted: {extracted.decode()}")
    
    # Demo 2: ICMP Payload
    print("\n" + "-"*70)
    print("2. ICMP PAYLOAD CHANNEL")
    print("-"*70)
    
    icmp = ICMPPayloadChannel(key)
    packets = icmp.create_packet(secret_message)
    
    print(f"\n📡 Generated {len(packets)} ICMP packets")
    print(f"   First packet: seq={packets[0]['sequence']}, size={len(packets[0]['payload'])} bytes")
    
    # Demo 3: HTTP Headers
    print("\n" + "-"*70)
    print("3. HTTP HEADER CHANNEL")
    print("-"*70)
    
    http = HTTPHeaderChannel(key)
    headers = http.create_headers(secret_message)
    
    print(f"\n📡 Generated HTTP headers:")
    for name, value in list(headers.items())[:5]:
        display_value = value[:50] + '...' if len(value) > 50 else value
        print(f"   {name}: {display_value}")
    
    extracted = http.extract_from_headers(headers)
    if extracted:
        print(f"\n✅ Extracted: {extracted.decode()}")
    
    # Demo 4: Timing Channel
    print("\n" + "-"*70)
    print("4. TIMING CHANNEL")
    print("-"*70)
    
    timing = TimingChannel(key, short_delay=0.05, long_delay=0.15)
    delays = timing.create_timing_sequence(secret_message)
    
    print(f"\n📡 Timing pattern (first 20 bits):")
    print(f"   {delays[:20]}")
    
    # Demo 5: Whitespace Steganography
    print("\n" + "-"*70)
    print("5. WHITESPACE CHANNEL")
    print("-"*70)
    
    cover_text = """# Example Python Code
def hello_world():
    print("Hello, World!")
    return True

if __name__ == "__main__":
    hello_world()"""
    
    ws = WhitespaceChannel(key)
    stego_text = ws.embed_in_text(cover_text, secret_message)
    
    print(f"\n📝 Original text: {len(cover_text)} chars")
    print(f"📝 Stego text: {len(stego_text)} chars")
    print(f"📝 Overhead: {len(stego_text) - len(cover_text)} chars")
    
    extracted = ws.extract_from_text(stego_text)
    if extracted:
        print(f"\n✅ Extracted: {extracted.decode()}")
    
    print("\n" + "="*70)
    print("✅ ALL DEMOS COMPLETE")
    print("="*70)
    print("\n💡 These channels can be combined for redundancy and stealth")
    print("💡 Always encrypt before hiding (defense in depth)")
    print("💡 Use multiple channels to avoid single point of detection")


if __name__ == "__main__":
    main()
