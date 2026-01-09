"""Simple test for Byzantine Broadcast"""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))

from blockchain.core.node import ConsensusNode, NodeRole
from blockchain.consensus.byzantine_broadcast import ByzantineBroadcast
from blockchain.network.network_sim import SynchronousNetwork

# Create 3 nodes
nodes = [ConsensusNode(node_id=f"node_{i}", role=NodeRole.VALIDATOR) for i in range(3)]

# Connect peers
for node in nodes:
    for other in nodes:
        if node.node_id != other.node_id:
            node.add_peer(other.node_id)

print(f"Nodes: {[n.node_id for n in nodes]}")
print(f"All honest: {all(n.is_honest() for n in nodes)}")

network = SynchronousNetwork()
sender_value = "TEST"

decisions, stats = ByzantineBroadcast.run_dolev_strong(
    nodes=nodes,
    sender_id="node_0",
    sender_value=sender_value,
    max_byzantine=0,
    network=network
)

print(f"\nStats: {stats}")
print(f"\nDecisions:")
for node_id, decision in decisions.items():
    print(f"  {node_id}: {decision}")

print(f"\nConsensus: {stats.get('honest_consensus')}")
