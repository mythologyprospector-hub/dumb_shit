#include "akasha_core_jetson.h"
#include "akasha_nexus.h"

AkashaCoreJetson akasha;
AkashaNexus nexus(&akasha);

int main() {
    akasha.begin();
    
    // Ignite in SPACETIME mode to anchor your solves to a physical location,
    // which significantly increases the 'Spacetime Premium' on your rewards.
    nexus.ignite(PROOF_SPACETIME);
    
    while (true) {
        akasha.cycle();
        
        // Use the Jetson's GPU load as an 'Environmental State Anchor'
        // for your cryptographic proofs.
        nexus.observe(); 
        
        // Every 10,000 observations, report to the Global Dashboard
        if (nexus.get_stats().observations_validated % 10000 == 0) {
            nexus.print_status();
        }
    }
    return 0;
}