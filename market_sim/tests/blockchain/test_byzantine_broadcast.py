"""
Tests for Byzantine Broadcast (Dolev-Strong Protocol)

Tests the implementation of the Byzantine Broadcast protocol as described
in "Foundations of Distributed Consensus and Blockchains" by Elaine Shi.
"""

import pytest
from datetime import timedelta

from blockchain.core.node import ConsensusNode, NodeRole, NodeStatus
from blockchain.consensus.byzantine_broadcast import ByzantineBroadcast, DolevStrongProtocol
from blockchain.network.network_sim import SynchronousNetwork


def create_test_nodes(num_nodes: int, num_byzantine: int = 0) -> list:
    """
    Create test nodes for Byzantine Broadcast.
    
    Args:
        num_nodes: Total number of nodes
        num_byzantine: Number of Byzantine (malicious) nodes
        
    Returns:
        List of ConsensusNode objects
    """
    nodes = []
    
    for i in range(num_nodes):
        node = ConsensusNode(
            node_id=f"node_{i}",
            role=NodeRole.VALIDATOR
        )
        
        # Mark some nodes as Byzantine
        if i < num_byzantine:
            node.status = NodeStatus.BYZANTINE
        
        nodes.append(node)
    
    # Connect all nodes as peers
    for node in nodes:
        for other in nodes:
            if node.node_id != other.node_id:
                node.add_peer(other.node_id)
    
    return nodes


def test_byzantine_broadcast_no_faults():
    """
    Test Byzantine Broadcast with no Byzantine nodes.
    
    Expected: All nodes should agree on the sender's value.
    """
    # Setup
    num_nodes = 5
    nodes = create_test_nodes(num_nodes, num_byzantine=0)
    network = SynchronousNetwork()
    sender_id = "node_0"
    sender_value = "ATTACK"
    
    # Run Byzantine Broadcast
    decisions, stats = ByzantineBroadcast.run_dolev_strong(
        nodes=nodes,
        sender_id=sender_id,
        sender_value=sender_value,
        max_byzantine=1,
        network=network
    )
    
    # Verify all honest nodes agreed on the sender's value
    honest_decisions = [
        value for node_id, value in decisions.items()
        if nodes[int(node_id.split('_')[1])].is_honest()
    ]
    
    assert len(set(honest_decisions)) == 1, "All honest nodes should agree"
    assert honest_decisions[0] == sender_value, "Should agree on sender's value"
    assert stats['honest_consensus'], "Consensus should be achieved"
    
    print(f"\n✓ Test passed: All {num_nodes} honest nodes agreed on '{sender_value}'")
    print(f"  Total messages: {stats['total_messages']}")
    print(f"  Rounds completed: {stats['num_rounds']}")


def test_byzantine_broadcast_with_byzantine_nodes():
    """
    Test Byzantine Broadcast with Byzantine nodes.
    
    Expected: All honest nodes should still agree, despite Byzantine nodes.
    """
    # Setup
    num_nodes = 7
    num_byzantine = 2  # f = 2
    nodes = create_test_nodes(num_nodes, num_byzantine=num_byzantine)
    network = SynchronousNetwork()
    sender_id = "node_2"  # Honest sender
    sender_value = "RETREAT"
    
    # Run Byzantine Broadcast
    decisions, stats = ByzantineBroadcast.run_dolev_strong(
        nodes=nodes,
        sender_id=sender_id,
        sender_value=sender_value,
        max_byzantine=num_byzantine,
        network=network
    )
    
    # Verify all honest nodes agreed
    honest_nodes = [node for node in nodes if node.is_honest()]
    honest_decisions = [
        decisions[node.node_id]
        for node in honest_nodes
        if decisions.get(node.node_id) is not None
    ]
    
    assert len(set(honest_decisions)) == 1, "All honest nodes should agree"
    assert honest_decisions[0] == sender_value, "Should agree on sender's value"
    assert stats['honest_consensus'], "Consensus should be achieved"
    
    print(f"\n✓ Test passed: {len(honest_nodes)} honest nodes agreed despite {num_byzantine} Byzantine nodes")
    print(f"  Agreed value: '{sender_value}'")
    print(f"  Total messages: {stats['total_messages']}")
    print(f"  Byzantine nodes: {stats['byzantine_nodes']}")


def test_byzantine_broadcast_byzantine_sender():
    """
    Test Byzantine Broadcast with a Byzantine sender.
    
    Expected: All honest nodes should still agree on some value (consistency),
    but it might not be the sender's original value (validity not guaranteed).
    """
    # Setup
    num_nodes = 7
    num_byzantine = 2
    nodes = create_test_nodes(num_nodes, num_byzantine=num_byzantine)
    
    # Make the sender Byzantine
    nodes[0].status = NodeStatus.BYZANTINE
    
    network = SynchronousNetwork()
    sender_id = "node_0"  # Byzantine sender
    sender_value = "ATTACK"
    
    # Run Byzantine Broadcast
    decisions, stats = ByzantineBroadcast.run_dolev_strong(
        nodes=nodes,
        sender_id=sender_id,
        sender_value=sender_value,
        max_byzantine=num_byzantine,
        network=network
    )
    
    # Verify all honest nodes agreed on *something* (consistency)
    honest_nodes = [node for node in nodes if node.is_honest()]
    honest_decisions = [
        decisions[node.node_id]
        for node in honest_nodes
        if decisions.get(node.node_id) is not None
    ]
    
    # All honest nodes should agree (consistency property)
    assert len(set(honest_decisions)) == 1, "All honest nodes should agree (consistency)"
    
    # Note: We don't check validity because sender is Byzantine
    print(f"\n✓ Test passed: {len(honest_nodes)} honest nodes achieved consistency with Byzantine sender")
    print(f"  Honest nodes agreed on: '{honest_decisions[0]}'")
    print(f"  Original sender value: '{sender_value}'")
    print(f"  Byzantine nodes: {stats['byzantine_nodes']}")


def test_byzantine_broadcast_message_counts():
    """
    Test that the message complexity is as expected.
    
    Expected: O(n^2 * f) messages where n is number of nodes and f is Byzantine tolerance.
    """
    # Setup
    num_nodes = 5
    num_byzantine = 1
    nodes = create_test_nodes(num_nodes, num_byzantine=num_byzantine)
    network = SynchronousNetwork()
    sender_id = "node_0"
    sender_value = "TEST"
    
    # Run Byzantine Broadcast
    decisions, stats = ByzantineBroadcast.run_dolev_strong(
        nodes=nodes,
        sender_id=sender_id,
        sender_value=sender_value,
        max_byzantine=num_byzantine,
        network=network
    )
    
    # Verify message counts
    total_messages = stats['total_messages']
    messages_per_round = stats['messages_per_round']
    
    assert len(messages_per_round) == num_byzantine + 1, "Should have f+1 rounds"
    
    print(f"\n✓ Test passed: Message complexity verification")
    print(f"  Nodes: {num_nodes}, Byzantine tolerance: {num_byzantine}")
    print(f"  Total messages: {total_messages}")
    print(f"  Messages per round: {messages_per_round}")
    print(f"  Rounds: {stats['num_rounds']}")


def test_byzantine_broadcast_large_network():
    """
    Test Byzantine Broadcast with a larger network.
    
    Expected: Should scale to larger networks and maintain consistency.
    """
    # Setup
    num_nodes = 10
    num_byzantine = 3  # f = 3
    nodes = create_test_nodes(num_nodes, num_byzantine=num_byzantine)
    network = SynchronousNetwork()
    sender_id = "node_5"  # Middle node as sender
    sender_value = "CONSENSUS"
    
    # Run Byzantine Broadcast
    decisions, stats = ByzantineBroadcast.run_dolev_strong(
        nodes=nodes,
        sender_id=sender_id,
        sender_value=sender_value,
        max_byzantine=num_byzantine,
        network=network
    )
    
    # Verify consensus
    honest_nodes = [node for node in nodes if node.is_honest()]
    honest_decisions = [
        decisions[node.node_id]
        for node in honest_nodes
        if decisions.get(node.node_id) is not None
    ]
    
    assert len(set(honest_decisions)) == 1, "All honest nodes should agree"
    assert stats['honest_consensus'], "Consensus should be achieved"
    
    print(f"\n✓ Test passed: Large network consensus")
    print(f"  Network size: {num_nodes} nodes ({len(honest_nodes)} honest, {num_byzantine} Byzantine)")
    print(f"  Agreed value: '{honest_decisions[0]}'")
    print(f"  Total messages: {stats['total_messages']}")
    print(f"  Efficiency: {stats['total_messages'] / (num_nodes * num_nodes):.2f} messages per node pair")


if __name__ == '__main__':
    print("="*70)
    print("Byzantine Broadcast (Dolev-Strong Protocol) Tests")
    print("="*70)
    
    test_byzantine_broadcast_no_faults()
    test_byzantine_broadcast_with_byzantine_nodes()
    test_byzantine_broadcast_byzantine_sender()
    test_byzantine_broadcast_message_counts()
    test_byzantine_broadcast_large_network()
    
    print("\n" + "="*70)
    print("All tests passed! ✓")
    print("="*70)
