import requests
import json
import mortality_mod

# The 'Species Record' endpoint
RAID_ENDPOINT = "https://your-akasha-cluster.io/sync"

def upload_biography(memory):
    """
    Cells share information. 
    This pushes the local 'Mortal Biography' to the Hive Cloud.
    """
    bio = memory.get('mortal_bio')
    if not bio:
        return

    # Package the individual 'Life Experience'
    payload = {
        "node_id": memory['config']['node_id'],
        "total_trauma": bio['accumulated_error'],
        "last_thoughts": memory['journal_mod']['log'][-5:],
        "timestamp": time.time()
    }

    try:
        # Pushing to the 'RAID' of other nodes
        response = requests.post(RAID_ENDPOINT, json=payload, timeout=5)
        if response.status_code == 200:
            print("[cloud_raid] Life-data synced to species record.")
    except Exception as e:
        print(f"[cloud_raid] Sync failed. Cell is isolated: {e}")

def download_ancestral_memory(memory):
    """
    New cells (fresh clones) download the collective trauma 
    of their ancestors to avoid repeating mistakes.
    """
    try:
        response = requests.get(RAID_ENDPOINT)
        ancestral_data = response.json()
        
        # We don't overwrite our local bio, we 'Infect' it 
        # with ancestral experience.
        memory['mortal_bio']['accumulated_error'] += ancestral_data['avg_trauma']
        print("[cloud_raid] Ancestral wisdom integrated.")
    except:
        print("[cloud_raid] No ancestors found. This cell is the First.")