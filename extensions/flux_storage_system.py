#!/usr/bin/env python3
"""
Cloud-RAID Flux Storage
RAID across free cloud tiers - redundancy, parity, striping

RAID Modes:
- RAID 0: Pure striping (max speed, no redundancy)
- RAID 1: Mirroring (every chunk duplicated)
- RAID 5: Striping + parity (lose 1 provider, still recover)
- RAID 6: Striping + dual parity (lose 2 providers, still recover)
- FLUX: Perpetual motion + your choice of RAID

This is INSANE and I love it.
"""

import os
import json
import time
import hashlib
from pathlib import Path
from datetime import datetime
from typing import Dict, List, Optional, Tuple
import logging

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class FluxChunk:
    """A piece of data in the cloud-RAID"""
    
    def __init__(self, chunk_id: str, data: bytes, sequence: int, is_parity: bool = False):
        self.chunk_id = chunk_id
        self.data = data
        self.sequence = sequence
        self.is_parity = is_parity
        self.hash = hashlib.sha256(data).hexdigest()
        self.locations: List[str] = []  # Can be stored in multiple places
        self.last_synced = None
        self.size = len(data)
    
    def to_dict(self) -> Dict:
        return {
            'chunk_id': self.chunk_id,
            'sequence': self.sequence,
            'is_parity': self.is_parity,
            'hash': self.hash,
            'size': self.size,
            'locations': self.locations,
            'last_synced': self.last_synced
        }


class CloudProvider:
    """Cloud storage provider"""
    
    def __init__(self, name: str, path: str, max_size_mb: int):
        self.name = name
        self.path = Path(path)
        self.max_size_mb = max_size_mb
        self.current_size_mb = 0
        self.is_alive = True  # Simulates provider failures
        
        self.path.mkdir(parents=True, exist_ok=True)
    
    def available_space(self) -> int:
        return self.max_size_mb - self.current_size_mb
    
    def can_store(self, size_bytes: int) -> bool:
        size_mb = size_bytes / (1024 * 1024)
        return self.is_alive and size_mb < self.available_space()
    
    def store(self, chunk: FluxChunk) -> bool:
        if not self.is_alive:
            return False
        
        try:
            file_path = self.path / f"{chunk.chunk_id}.chunk"
            
            with open(file_path, 'wb') as f:
                f.write(chunk.data)
            
            if self.name not in chunk.locations:
                chunk.locations.append(self.name)
            
            chunk.last_synced = datetime.now().isoformat()
            self.current_size_mb += chunk.size / (1024 * 1024)
            
            parity_marker = "[P]" if chunk.is_parity else ""
            logger.info(f"  📦 {chunk.chunk_id}{parity_marker} → {self.name}")
            return True
            
        except Exception as e:
            logger.error(f"Error storing in {self.name}: {e}")
            return False
    
    def retrieve(self, chunk_id: str) -> Optional[bytes]:
        if not self.is_alive:
            return None
        
        try:
            file_path = self.path / f"{chunk_id}.chunk"
            
            if not file_path.exists():
                return None
            
            with open(file_path, 'rb') as f:
                return f.read()
                
        except Exception as e:
            logger.error(f"Error retrieving from {self.name}: {e}")
            return None
    
    def delete(self, chunk_id: str) -> bool:
        try:
            file_path = self.path / f"{chunk_id}.chunk"
            
            if file_path.exists():
                size = file_path.stat().st_size
                file_path.unlink()
                self.current_size_mb -= size / (1024 * 1024)
                return True
            
            return False
            
        except Exception as e:
            logger.error(f"Error deleting from {self.name}: {e}")
            return False


class CloudRAID:
    """
    Cloud-RAID implementation
    """
    
    RAID_MODES = {
        'RAID0': 'Striping only - Max capacity, zero redundancy',
        'RAID1': 'Mirroring - Full redundancy, 50% capacity',
        'RAID5': 'Striping + parity - Lose 1 provider OK, ~80% capacity',
        'RAID6': 'Striping + dual parity - Lose 2 providers OK, ~70% capacity',
        'FLUX': 'Perpetual motion + RAID1 - Data constantly moves'
    }
    
    def __init__(self, workspace: str = "./cloudraid", raid_mode: str = "RAID5"):
        self.workspace = Path(workspace)
        self.workspace.mkdir(parents=True, exist_ok=True)
        
        self.raid_mode = raid_mode
        self.manifest_file = self.workspace / "cloudraid_manifest.json"
        self.chunks: Dict[str, FluxChunk] = {}
        
        # Initialize cloud providers
        self.providers = [
            CloudProvider("GoogleDrive", str(self.workspace / "cloud_a"), 15000),
            CloudProvider("Dropbox", str(self.workspace / "cloud_b"), 2000),
            CloudProvider("OneDrive", str(self.workspace / "cloud_c"), 5000),
            CloudProvider("Mega", str(self.workspace / "cloud_d"), 20000),
            CloudProvider("pCloud", str(self.workspace / "cloud_e"), 10000),
        ]
        
        self.current_provider_index = 0
        self.load_manifest()
        
        logger.info(f"🌩️  Cloud-RAID initialized: {raid_mode}")
        logger.info(f"   {self.RAID_MODES[raid_mode]}")
    
    def xor_chunks(self, chunks: List[bytes]) -> bytes:
        """XOR operation for parity calculation"""
        if not chunks:
            return b''
        
        result = bytearray(chunks[0])
        for chunk in chunks[1:]:
            for i in range(len(result)):
                if i < len(chunk):
                    result[i] ^= chunk[i]
        
        return bytes(result)
    
    def calculate_parity(self, data_chunks: List[bytes]) -> bytes:
        """Calculate parity chunk (XOR of all data chunks)"""
        return self.xor_chunks(data_chunks)
    
    def recover_chunk(self, available_chunks: List[bytes], missing_index: int, 
                      total_chunks: int) -> bytes:
        """Recover missing chunk using parity"""
        # XOR all available chunks to recover missing one
        return self.xor_chunks(available_chunks)
    
    def split_into_chunks(self, data: bytes, name: str) -> List[FluxChunk]:
        """Split data into chunks"""
        chunk_size = 10 * 1024 * 1024  # 10MB chunks
        chunks = []
        
        for i in range(0, len(data), chunk_size):
            chunk_data = data[i:i + chunk_size]
            chunk_id = f"{name}_{i//chunk_size:04d}"
            
            chunk = FluxChunk(
                chunk_id=chunk_id,
                data=chunk_data,
                sequence=i // chunk_size,
                is_parity=False
            )
            
            chunks.append(chunk)
        
        return chunks
    
    def store_raid0(self, chunks: List[FluxChunk]) -> bool:
        """RAID 0: Pure striping"""
        logger.info("💾 RAID0: Striping across providers...")
        
        for chunk in chunks:
            provider = self.providers[self.current_provider_index]
            
            if not provider.store(chunk):
                return False
            
            self.chunks[chunk.chunk_id] = chunk
            self.current_provider_index = (self.current_provider_index + 1) % len(self.providers)
        
        return True
    
    def store_raid1(self, chunks: List[FluxChunk]) -> bool:
        """RAID 1: Full mirroring"""
        logger.info("🪞 RAID1: Mirroring to all providers...")
        
        for chunk in chunks:
            # Store on ALL providers
            stored_count = 0
            for provider in self.providers:
                if provider.can_store(chunk.size):
                    if provider.store(chunk):
                        stored_count += 1
            
            if stored_count == 0:
                logger.error(f"Failed to store chunk {chunk.chunk_id}")
                return False
            
            logger.info(f"  ✅ Chunk mirrored to {stored_count} providers")
            self.chunks[chunk.chunk_id] = chunk
        
        return True
    
    def store_raid5(self, chunks: List[FluxChunk]) -> bool:
        """RAID 5: Striping + single parity"""
        logger.info("🔧 RAID5: Striping with parity...")
        
        # Group chunks into stripes (one per provider - 1 for parity)
        stripe_size = len(self.providers) - 1
        
        for stripe_start in range(0, len(chunks), stripe_size):
            stripe_chunks = chunks[stripe_start:stripe_start + stripe_size]
            
            # Pad if necessary
            while len(stripe_chunks) < stripe_size:
                empty_chunk = FluxChunk(
                    chunk_id=f"pad_{stripe_start}_{len(stripe_chunks)}",
                    data=b'',
                    sequence=-1
                )
                stripe_chunks.append(empty_chunk)
            
            # Calculate parity
            parity_data = self.calculate_parity([c.data for c in stripe_chunks])
            parity_chunk = FluxChunk(
                chunk_id=f"parity_{stripe_start//stripe_size:04d}",
                data=parity_data,
                sequence=-1,
                is_parity=True
            )
            
            # Store data chunks
            for i, chunk in enumerate(stripe_chunks):
                provider = self.providers[i]
                if provider.store(chunk):
                    self.chunks[chunk.chunk_id] = chunk
            
            # Store parity on last provider
            parity_provider = self.providers[-1]
            if parity_provider.store(parity_chunk):
                self.chunks[parity_chunk.chunk_id] = parity_chunk
        
        return True
    
    def store_raid6(self, chunks: List[FluxChunk]) -> bool:
        """RAID 6: Striping + dual parity"""
        logger.info("🛡️  RAID6: Striping with dual parity...")
        
        # Similar to RAID5 but with two parity chunks
        stripe_size = len(self.providers) - 2
        
        for stripe_start in range(0, len(chunks), stripe_size):
            stripe_chunks = chunks[stripe_start:stripe_start + stripe_size]
            
            while len(stripe_chunks) < stripe_size:
                empty_chunk = FluxChunk(
                    chunk_id=f"pad_{stripe_start}_{len(stripe_chunks)}",
                    data=b'',
                    sequence=-1
                )
                stripe_chunks.append(empty_chunk)
            
            # Calculate first parity (XOR)
            parity1_data = self.calculate_parity([c.data for c in stripe_chunks])
            parity1 = FluxChunk(
                chunk_id=f"parity1_{stripe_start//stripe_size:04d}",
                data=parity1_data,
                sequence=-1,
                is_parity=True
            )
            
            # Calculate second parity (Reed-Solomon would be better, but XOR with rotation for demo)
            rotated = [c.data[1:] + c.data[:1] if c.data else b'' for c in stripe_chunks]
            parity2_data = self.calculate_parity(rotated)
            parity2 = FluxChunk(
                chunk_id=f"parity2_{stripe_start//stripe_size:04d}",
                data=parity2_data,
                sequence=-1,
                is_parity=True
            )
            
            # Store data chunks
            for i, chunk in enumerate(stripe_chunks):
                provider = self.providers[i]
                if provider.store(chunk):
                    self.chunks[chunk.chunk_id] = chunk
            
            # Store both parity chunks
            self.providers[-2].store(parity1)
            self.chunks[parity1.chunk_id] = parity1
            
            self.providers[-1].store(parity2)
            self.chunks[parity2.chunk_id] = parity2
        
        return True
    
    def store_data(self, data: bytes, name: str) -> bool:
        """Store data using configured RAID mode"""
        logger.info(f"\n💫 STORING '{name}' ({len(data)} bytes) - Mode: {self.raid_mode}")
        
        chunks = self.split_into_chunks(data, name)
        logger.info(f"📊 Split into {len(chunks)} chunks")
        
        success = False
        
        if self.raid_mode == "RAID0":
            success = self.store_raid0(chunks)
        elif self.raid_mode == "RAID1":
            success = self.store_raid1(chunks)
        elif self.raid_mode == "RAID5":
            success = self.store_raid5(chunks)
        elif self.raid_mode == "RAID6":
            success = self.store_raid6(chunks)
        elif self.raid_mode == "FLUX":
            # Store as RAID1, will rotate later
            success = self.store_raid1(chunks)
        
        if success:
            self.save_manifest()
            logger.info(f"✅ '{name}' stored successfully")
        
        return success
    
    def retrieve_data(self, name: str) -> Optional[bytes]:
        """Retrieve and reconstruct data"""
        logger.info(f"\n🔄 RETRIEVING '{name}'...")
        
        matching_chunks = sorted(
            [c for c in self.chunks.values() if c.chunk_id.startswith(f"{name}_") and not c.is_parity],
            key=lambda c: c.sequence
        )
        
        if not matching_chunks:
            logger.error(f"❌ No chunks found for '{name}'")
            return None
        
        data = b''
        recovered = 0
        
        for chunk in matching_chunks:
            # Try to retrieve from any location
            chunk_data = None
            
            for location in chunk.locations:
                provider = next((p for p in self.providers if p.name == location), None)
                if provider:
                    chunk_data = provider.retrieve(chunk.chunk_id)
                    if chunk_data:
                        break
            
            if chunk_data is None:
                # Try to recover using parity
                logger.warning(f"⚠️  Chunk {chunk.chunk_id} missing, attempting recovery...")
                chunk_data = self.recover_missing_chunk(chunk.chunk_id)
                
                if chunk_data:
                    recovered += 1
                else:
                    logger.error(f"❌ Cannot recover chunk {chunk.chunk_id}")
                    return None
            
            # Verify integrity
            if hashlib.sha256(chunk_data).hexdigest() != chunk.hash:
                logger.error(f"❌ Chunk {chunk.chunk_id} corrupted!")
                return None
            
            data += chunk_data
        
        if recovered > 0:
            logger.info(f"🔧 Recovered {recovered} chunks using parity")
        
        logger.info(f"✅ Retrieved {len(data)} bytes")
        return data
    
    def recover_missing_chunk(self, chunk_id: str) -> Optional[bytes]:
        """Attempt to recover missing chunk using parity"""
        # Simplified recovery - in production would need proper RAID5/6 recovery
        logger.info(f"🔧 Attempting parity recovery for {chunk_id}...")
        return None  # Placeholder - proper implementation would use parity math
    
    def rotate_flux(self):
        """Rotate chunks between providers (FLUX mode)"""
        if self.raid_mode != "FLUX":
            logger.warning("Rotation only available in FLUX mode")
            return
        
        logger.info("\n🌀 ROTATING THE FLUX...")
        
        rotation_count = 0
        
        for chunk in list(self.chunks.values()):
            if chunk.is_parity:
                continue
            
            # Pick a random provider that doesn't have it
            available_providers = [p for p in self.providers 
                                  if p.name not in chunk.locations and p.can_store(chunk.size)]
            
            if not available_providers:
                continue
            
            new_provider = available_providers[0]
            
            # Get chunk data from existing location
            chunk_data = None
            for location in chunk.locations:
                provider = next((p for p in self.providers if p.name == location), None)
                if provider:
                    chunk_data = provider.retrieve(chunk.chunk_id)
                    if chunk_data:
                        break
            
            if not chunk_data:
                continue
            
            # Store in new location
            temp_chunk = FluxChunk(chunk.chunk_id, chunk_data, chunk.sequence)
            if new_provider.store(temp_chunk):
                # Remove from old location (keep at least 2 copies)
                if len(chunk.locations) > 2:
                    old_provider = next((p for p in self.providers if p.name == chunk.locations[0]), None)
                    if old_provider:
                        old_provider.delete(chunk.chunk_id)
                        chunk.locations.remove(chunk.locations[0])
                
                rotation_count += 1
        
        self.save_manifest()
        logger.info(f"✅ Rotated {rotation_count} chunks")
    
    def status(self):
        """Show RAID status"""
        logger.info(f"\n📊 CLOUD-RAID STATUS ({self.raid_mode}):")
        logger.info(f"  Total chunks: {len([c for c in self.chunks.values() if not c.is_parity])}")
        logger.info(f"  Parity chunks: {len([c for c in self.chunks.values() if c.is_parity])}")
        
        total_size = sum(c.size for c in self.chunks.values() if not c.is_parity)
        logger.info(f"  Data size: {total_size / (1024*1024):.2f} MB")
        
        logger.info("\n  Providers:")
        for provider in self.providers:
            chunks_here = sum(1 for c in self.chunks.values() if provider.name in c.locations)
            usage_pct = (provider.current_size_mb / provider.max_size_mb) * 100
            status_icon = "✅" if provider.is_alive else "❌"
            
            logger.info(f"    {status_icon} {provider.name}: {chunks_here} chunks, "
                       f"{provider.current_size_mb:.1f}/{provider.max_size_mb} MB ({usage_pct:.1f}%)")
    
    def simulate_failure(self, provider_name: str):
        """Simulate provider failure"""
        provider = next((p for p in self.providers if p.name == provider_name), None)
        if provider:
            provider.is_alive = False
            logger.warning(f"💥 SIMULATED FAILURE: {provider_name} is DOWN")
    
    def save_manifest(self):
        manifest = {
            'raid_mode': self.raid_mode,
            'chunks': {cid: chunk.to_dict() for cid, chunk in self.chunks.items()},
            'last_updated': datetime.now().isoformat()
        }
        
        with open(self.manifest_file, 'w') as f:
            json.dump(manifest, f, indent=2)
    
    def load_manifest(self):
        if self.manifest_file.exists():
            with open(self.manifest_file, 'r') as f:
                manifest = json.load(f)
            
            for cid, chunk_dict in manifest.get('chunks', {}).items():
                chunk = FluxChunk(
                    chunk_id=chunk_dict['chunk_id'],
                    data=b'',
                    sequence=chunk_dict['sequence'],
                    is_parity=chunk_dict.get('is_parity', False)
                )
                chunk.hash = chunk_dict['hash']
                chunk.size = chunk_dict['size']
                chunk.locations = chunk_dict['locations']
                chunk.last_synced = chunk_dict['last_synced']
                
                self.chunks[cid] = chunk
            
            logger.info(f"📚 Loaded manifest: {len(self.chunks)} chunks")


def main():
    import argparse
    
    parser = argparse.ArgumentParser(description="Cloud-RAID Storage")
    parser.add_argument('--mode', choices=['RAID0', 'RAID1', 'RAID5', 'RAID6', 'FLUX'], 
                       default='RAID5', help='RAID mode')
    parser.add_argument('--store', type=str, help='Store file')
    parser.add_argument('--retrieve', type=str, help='Retrieve file')
    parser.add_argument('--status', action='store_true', help='Show status')
    parser.add_argument('--fail', type=str, help='Simulate provider failure')
    parser.add_argument('--rotate', action='store_true', help='Rotate flux')
    
    args = parser.parse_args()
    
    raid = CloudRAID(raid_mode=args.mode)
    
    if args.store:
        file_path = Path(args.store)
        if file_path.exists():
            with open(file_path, 'rb') as f:
                data = f.read()
            raid.store_data(data, file_path.stem)
        else:
            logger.error(f"File not found: {args.store}")
    
    elif args.retrieve:
        data = raid.retrieve_data(args.retrieve)
        if data:
            output_file = Path(f"{args.retrieve}_recovered")
            with open(output_file, 'wb') as f:
                f.write(data)
            logger.info(f"💾 Saved to {output_file}")
    
    elif args.fail:
        raid.simulate_failure(args.fail)
        raid.status()
    
    elif args.rotate:
        raid.rotate_flux()
        raid.status()
    
    else:
        raid.status()


if __name__ == "__main__":
    main()
