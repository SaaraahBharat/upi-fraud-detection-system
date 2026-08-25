import networkx as nx

class FraudGraphEngine:
    def __init__(self):
        self.G = nx.DiGraph()
        self.blacklist = set()

    def add_transaction(self, sender, receiver, amount, is_fraud_ml):
        if self.G.has_edge(sender, receiver):
            self.G[sender][receiver]['weight'] += 1
            self.G[sender][receiver]['total_amount'] += amount
        else:
            self.G.add_edge(sender, receiver, weight=1, total_amount=amount)

        if is_fraud_ml:
            self.blacklist.add(receiver)
            self.G.nodes[receiver]['status'] = "CRIMINAL_HUB"
            return self.get_multi_hop_targets(receiver)
        
        return []

    def get_multi_hop_targets(self, criminal_node):
        """
        Traces back 2-Hops to find the coordinated 'feeder' network.
        """
        targets = set()
        
        # Hop 1: Find anyone who sent money TO the flagged hub
        hop_1_associates = list(self.G.predecessors(criminal_node))
        
        for associate in hop_1_associates:
            # Hop 2: Find anyone who sent money TO those associates
            hop_2_feeders = list(self.G.predecessors(associate))
            
            for feeder in hop_2_feeders:
                if feeder not in self.blacklist and feeder != criminal_node:
                    targets.add(feeder)
            
            # Also add the intermediate associate to the watch list
            if associate not in self.blacklist and associate != criminal_node:
                targets.add(associate)
        
        return list(targets)

    def get_network_summary(self):
        return {
            "total_accounts": self.G.number_of_nodes(),
            "total_connections": self.G.number_of_edges(),
            "fraud_hubs": len(self.blacklist)
        }

# --- THIS IS THE CRITICAL TEST BLOCK ---
if __name__ == "__main__":
    print("\n🚀 --- STARTING INTELLIGENCE ENGINE TEST --- 🚀")
    engine = FraudGraphEngine()
    
    # 1. Setup a coordinated chain: User_A -> Associate_1 -> Mule_1
    print("Step 1: Building a coordinated transaction chain...")
    engine.add_transaction("User_A", "Associate_1", 100, is_fraud_ml=False)
    engine.add_transaction("Associate_1", "Mule_1", 100, is_fraud_ml=False)
    
    # 2. Simulate the Fraud Hit on the end of the chain (Mule_1)
    print("Step 2: ⚠️ FRAUD DETECTED: A thief hit Mule_1!")
    # We trigger the fraud detection on Mule_1
    targets = engine.add_transaction("External_Thief", "Mule_1", 50000, is_fraud_ml=True)
    
    # 3. Output the results
    print("\n--- RESULTS ---")
    print(f"✅ Network Stats: {engine.get_network_summary()}")
    print(f"🎯 Next Targets Identified: {targets}")
    
    # The logic should find Associate_1 (1 hop) and User_A (2 hops)
    if "User_A" in targets and "Associate_1" in targets:
        print("\n🔥 TEST PASSED: Coordinated ring identified!")
    else:
        print("\n❌ TEST FAILED: Check the transaction chain.")