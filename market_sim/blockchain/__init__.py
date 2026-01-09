"""
Blockchain Integration Module

This module implements distributed consensus mechanisms for the trading simulation framework.
Based on concepts from "Foundations of Distributed Consensus and Blockchains" by Elaine Shi.

Key components:
- Byzantine Broadcast (Dolev-Strong Protocol)
- Streamlet blockchain consensus
- Ethereum integration for smart contracts
- Transaction verification and consensus

The blockchain layer ensures:
- Consistency: All honest nodes agree on the transaction order
- Liveness: New transactions are eventually added to the blockchain
- Byzantine Fault Tolerance: System operates correctly even with malicious nodes
"""

__version__ = "0.1.0"
__author__ = "Blockchain Integration Test"

from .consensus.byzantine_broadcast import ByzantineBroadcast, DolevStrongProtocol
from .consensus.streamlet import Streamlet, Block, Epoch
from .core.transaction import Transaction, TransactionPool
from .core.node import ConsensusNode, NodeRole

__all__ = [
    'ByzantineBroadcast',
    'DolevStrongProtocol',
    'Streamlet',
    'Block',
    'Epoch',
    'Transaction',
    'TransactionPool',
    'ConsensusNode',
    'NodeRole',
]
