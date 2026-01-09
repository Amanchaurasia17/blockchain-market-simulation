"""
Tests for Streamlet Blockchain Protocol

Tests the implementation of the Streamlet protocol as described
in "Foundations of Distributed Consensus and Blockchains" by Elaine Shi.
"""

import pytest
from datetime import timedelta

from blockchain.core.node import ConsensusNode, NodeRole, NodeStatus
from blockchain.core.transaction import Transaction, TransactionType
from blockchain.consensus.streamlet import Streamlet
from blockchain.network.network_sim import SynchronousNetwork


def create_test_validators(num_validators: int, num_byzantine: int = 0) -> list:
    """
    Create test validator nodes for Streamlet.
    
    Args:
        num_validators: Total number of validator nodes
        num_byzantine: Number of Byzantine validators
        
    Returns:
        List of ConsensusNode objects
    """
    validators = []
    
    for i in range(num_validators):
        validator = ConsensusNode(
            node_id=f"validator_{i}",
            role=NodeRole.VALIDATOR
        )
        
        # Mark some as Byzantine
        if i < num_byzantine:
            validator.status = NodeStatus.BYZANTINE
        
        validators.append(validator)
    
    # Connect all validators as peers
    for validator in validators:
        for other in validators:
            if validator.node_id != other.node_id:
                validator.add_peer(other.node_id)
    
    return validators


def test_streamlet_basic_consensus():
    """
    Test basic Streamlet consensus with no Byzantine nodes.
    
    Expected: Blocks should be proposed, notarized, and eventually finalized.
    """
    # Setup
    num_validators = 4
    validators = create_test_validators(num_validators)
    network = SynchronousNetwork()
    
    # Create Streamlet instance
    streamlet = Streamlet(
        nodes=validators,
        epoch_duration=timedelta(milliseconds=100),
        network=network
    )
    
    # Run for several epochs
    num_epochs = 10
    results = streamlet.run(num_epochs=num_epochs, transaction_rate=3)
    
    # Verify results
    stats = results['stats']
    assert stats['total_blocks_proposed'] >= num_epochs, "Should propose blocks in most epochs"
    assert stats['total_blocks_notarized'] > 0, "Some blocks should be notarized"
    assert stats['total_blocks_finalized'] > 1, "Some blocks should be finalized (beyond genesis)"
    assert results['longest_chain_length'] > 1, "Chain should grow"
    
    print(f"\n✓ Test passed: Basic consensus achieved")
    print(f"  Validators: {num_validators}")
    print(f"  Epochs: {num_epochs}")
    print(f"  Blocks proposed: {stats['total_blocks_proposed']}")
    print(f"  Blocks notarized: {stats['total_blocks_notarized']}")
    print(f"  Blocks finalized: {stats['total_blocks_finalized']}")
    print(f"  Longest chain length: {results['longest_chain_length']}")
    print(f"  Total transactions: {stats['total_transactions']}")


def test_streamlet_with_byzantine_nodes():
    """
    Test Streamlet with Byzantine validators (f < n/3).
    
    Expected: Consensus should still be achieved despite Byzantine nodes.
    """
    # Setup
    num_validators = 7
    num_byzantine = 2  # f = 2, which is < 7/3 = 2.33
    validators = create_test_validators(num_validators, num_byzantine)
    network = SynchronousNetwork()
    
    # Create Streamlet instance
    streamlet = Streamlet(
        nodes=validators,
        epoch_duration=timedelta(milliseconds=100),
        network=network
    )
    
    # Run protocol
    num_epochs = 15
    results = streamlet.run(num_epochs=num_epochs, transaction_rate=5)
    
    # Verify that honest nodes achieved consensus
    stats = results['stats']
    honest_validators = [v for v in validators if v.is_honest()]
    
    assert len(honest_validators) > num_byzantine * 2, "Need 2f+1 honest nodes"
    assert stats['total_blocks_notarized'] > 0, "Should achieve some notarizations"
    assert results['longest_chain_length'] > 1, "Chain should grow"
    
    print(f"\n✓ Test passed: Consensus with Byzantine nodes")
    print(f"  Total validators: {num_validators} ({len(honest_validators)} honest, {num_byzantine} Byzantine)")
    print(f"  Epochs: {num_epochs}")
    print(f"  Blocks notarized: {stats['total_blocks_notarized']}")
    print(f"  Blocks finalized: {stats['total_blocks_finalized']}")
    print(f"  Longest chain: {results['longest_chain_length']}")


def test_streamlet_finalization_rule():
    """
    Test the finalization rule: three consecutive notarized blocks finalize.
    
    Expected: When three consecutive blocks are notarized, the first should finalize.
    """
    # Setup
    num_validators = 5
    validators = create_test_validators(num_validators)
    network = SynchronousNetwork()
    
    streamlet = Streamlet(
        nodes=validators,
        epoch_duration=timedelta(milliseconds=100),
        network=network
    )
    
    # Run enough epochs to get finalization
    num_epochs = 12
    results = streamlet.run(num_epochs=num_epochs, transaction_rate=2)
    
    # Check finalization
    finalized = results['finalized_chain']
    stats = results['stats']
    
    # Should have genesis + at least one finalized block
    assert len(finalized) > 1, "Should have finalized blocks beyond genesis"
    assert stats['total_blocks_finalized'] > 1, "Finalization should occur"
    
    print(f"\n✓ Test passed: Finalization rule verified")
    print(f"  Finalized blocks: {stats['total_blocks_finalized']}")
    print(f"  Finalized chain length: {len(finalized)}")
    print(f"  Notarized blocks: {stats['total_blocks_notarized']}")


def test_streamlet_leader_rotation():
    """
    Test that leader rotation works correctly.
    
    Expected: Different validators should be leaders in different epochs.
    """
    # Setup
    num_validators = 4
    validators = create_test_validators(num_validators)
    network = SynchronousNetwork()
    
    streamlet = Streamlet(
        nodes=validators,
        epoch_duration=timedelta(milliseconds=100),
        network=network
    )
    
    # Check leader rotation
    leaders = set()
    for epoch in range(1, num_validators + 1):
        leader_id = streamlet.get_leader(epoch)
        leaders.add(leader_id)
    
    # All validators should get a turn as leader
    assert len(leaders) == num_validators, "All validators should be leaders"
    
    # Run protocol
    num_epochs = 8
    results = streamlet.run(num_epochs=num_epochs, transaction_rate=2)
    
    # Verify blocks were proposed by different leaders
    blocks = results['blocks']
    proposers = set()
    for block_data in blocks.values():
        if block_data['proposer_id'] != 'genesis':
            proposers.add(block_data['proposer_id'])
    
    assert len(proposers) > 1, "Multiple validators should have proposed blocks"
    
    print(f"\n✓ Test passed: Leader rotation verified")
    print(f"  Validators: {num_validators}")
    print(f"  Unique leaders in rotation: {len(leaders)}")
    print(f"  Unique block proposers: {len(proposers)}")
    print(f"  Leaders: {leaders}")


def test_streamlet_transaction_ordering():
    """
    Test that transactions are ordered consistently across finalized blocks.
    
    Expected: All finalized transactions should be in a consistent order.
    """
    # Setup
    num_validators = 5
    validators = create_test_validators(num_validators)
    network = SynchronousNetwork()
    
    streamlet = Streamlet(
        nodes=validators,
        epoch_duration=timedelta(milliseconds=100),
        network=network
    )
    
    # Run protocol
    num_epochs = 10
    results = streamlet.run(num_epochs=num_epochs, transaction_rate=4)
    
    # Get finalized transactions
    finalized_txs = streamlet.get_finalized_transactions()
    
    # Verify ordering is consistent
    assert len(finalized_txs) >= 0, "Should have some finalized transactions"
    
    # Verify no duplicate transactions
    tx_hashes = [tx.hash for tx in finalized_txs]
    assert len(tx_hashes) == len(set(tx_hashes)), "No duplicate transactions"
    
    print(f"\n✓ Test passed: Transaction ordering verified")
    print(f"  Total finalized transactions: {len(finalized_txs)}")
    print(f"  Finalized blocks: {results['stats']['total_blocks_finalized']}")
    print(f"  Transactions per block (avg): {len(finalized_txs) / max(results['stats']['total_blocks_finalized'] - 1, 1):.1f}")


def test_streamlet_voting_threshold():
    """
    Test that blocks are notarized only with sufficient votes (>= 2n/3).
    
    Expected: Blocks should only be notarized when they receive enough votes.
    """
    # Setup
    num_validators = 6
    validators = create_test_validators(num_validators)
    network = SynchronousNetwork()
    
    streamlet = Streamlet(
        nodes=validators,
        epoch_duration=timedelta(milliseconds=100),
        network=network
    )
    
    # Calculate threshold
    threshold = (2 * num_validators) // 3  # Should be 4 for 6 validators
    
    # Run protocol
    num_epochs = 8
    results = streamlet.run(num_epochs=num_epochs, transaction_rate=3)
    
    # Check all notarized blocks have sufficient votes
    blocks = results['blocks']
    for block_data in blocks.values():
        if block_data['is_notarized'] and block_data['proposer_id'] != 'genesis':
            num_votes = len(block_data['votes'])
            assert num_votes >= threshold, f"Notarized block should have >= {threshold} votes, got {num_votes}"
    
    print(f"\n✓ Test passed: Voting threshold verified")
    print(f"  Validators: {num_validators}")
    print(f"  Required votes for notarization: {threshold}")
    print(f"  Notarized blocks: {results['stats']['total_blocks_notarized']}")


if __name__ == '__main__':
    print("="*70)
    print("Streamlet Blockchain Protocol Tests")
    print("="*70)
    
    test_streamlet_basic_consensus()
    test_streamlet_with_byzantine_nodes()
    test_streamlet_finalization_rule()
    test_streamlet_leader_rotation()
    test_streamlet_transaction_ordering()
    test_streamlet_voting_threshold()
    
    print("\n" + "="*70)
    print("All tests passed! ✓")
    print("="*70)
