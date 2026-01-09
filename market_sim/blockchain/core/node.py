"""
Consensus Node Implementation

Represents a node in the distributed consensus network.
Each node can participate in Byzantine Broadcast and blockchain consensus protocols.
"""

from dataclasses import dataclass, field
from typing import Dict, List, Optional, Set, Callable
from datetime import datetime
from enum import Enum
from decimal import Decimal
import hashlib
import logging

from core.utils.time_utils import utc_now
from .transaction import Transaction, TransactionPool


class NodeRole(Enum):
    """Role of a node in the consensus protocol."""
    VALIDATOR = "validator"  # Can propose and vote on blocks
    OBSERVER = "observer"    # Can observe but not participate in consensus
    LEADER = "leader"        # Current leader (for leader-based protocols)


class NodeStatus(Enum):
    """Status of a node."""
    ACTIVE = "active"
    INACTIVE = "inactive"
    BYZANTINE = "byzantine"  # Malicious/faulty node


@dataclass
class ConsensusNode:
    """
    Represents a node in the consensus network.
    
    Each node maintains its view of the blockchain, participates in consensus,
    and can be either honest (following the protocol) or Byzantine (malicious).
    """
    
    node_id: str
    role: NodeRole
    status: NodeStatus = NodeStatus.ACTIVE
    
    # Cryptographic keys (simplified for simulation)
    public_key: str = field(default_factory=lambda: hashlib.sha256(str(utc_now()).encode()).hexdigest())
    private_key: str = field(default_factory=lambda: hashlib.sha256(str(utc_now()).encode()).hexdigest())
    
    # Network
    peers: Set[str] = field(default_factory=set)  # Set of peer node IDs
    
    # Transaction management
    tx_pool: TransactionPool = field(default_factory=TransactionPool)
    
    # Consensus state
    current_round: int = 0
    current_epoch: int = 0
    
    # Message handlers
    message_handlers: Dict[str, Callable] = field(default_factory=dict)
    
    # Logging
    logger: logging.Logger = field(init=False)
    
    def __post_init__(self):
        """Initialize logger after dataclass initialization."""
        self.logger = logging.getLogger(f"ConsensusNode.{self.node_id}")
        self.logger.setLevel(logging.INFO)
        
        # Initialize message inbox
        self.inbox: List[Dict] = []
        
        # Statistics
        self.stats = {
            'messages_sent': 0,
            'messages_received': 0,
            'transactions_created': 0,
            'blocks_proposed': 0,
            'blocks_voted': 0,
        }
    
    def add_peer(self, peer_id: str) -> None:
        """Add a peer node to the network."""
        if peer_id != self.node_id:
            self.peers.add(peer_id)
            self.logger.debug(f"Added peer {peer_id}")
    
    def remove_peer(self, peer_id: str) -> None:
        """Remove a peer node from the network."""
        self.peers.discard(peer_id)
        self.logger.debug(f"Removed peer {peer_id}")
    
    def is_honest(self) -> bool:
        """Check if node is honest (not Byzantine)."""
        return self.status != NodeStatus.BYZANTINE
    
    def is_validator(self) -> bool:
        """Check if node can participate in consensus."""
        return self.role in {NodeRole.VALIDATOR, NodeRole.LEADER}
    
    def create_transaction(self, tx_type, data: Dict) -> Transaction:
        """
        Create a new transaction.
        
        Args:
            tx_type: Type of transaction
            data: Transaction data
            
        Returns:
            Newly created transaction
        """
        from uuid import uuid4
        
        tx = Transaction(
            id=uuid4(),
            type=tx_type,
            timestamp=utc_now(),
            sender=self.node_id,
            data=data
        )
        
        # Sign the transaction
        tx.sign(self.private_key)
        
        # Add to local transaction pool
        self.tx_pool.add_transaction(tx)
        
        self.stats['transactions_created'] += 1
        self.logger.info(f"Created transaction {tx.id}")
        
        return tx
    
    def broadcast_transaction(self, tx: Transaction, network) -> None:
        """
        Broadcast a transaction to all peers.
        
        Args:
            tx: Transaction to broadcast
            network: Network object to use for broadcasting
        """
        message = {
            'type': 'transaction',
            'sender': self.node_id,
            'transaction': tx.to_dict(),
            'timestamp': utc_now()
        }
        
        for peer_id in self.peers:
            network.send_message(self.node_id, peer_id, message)
        
        self.stats['messages_sent'] += len(self.peers)
    
    def receive_message(self, message: Dict) -> None:
        """
        Receive a message from the network.
        
        Args:
            message: Message dictionary
        """
        self.inbox.append(message)
        self.stats['messages_received'] += 1
        
        # If node is Byzantine, it might drop or modify messages
        if not self.is_honest():
            # Byzantine behavior: might drop messages randomly
            import random
            if random.random() < 0.3:  # 30% chance to drop
                self.logger.warning(f"Byzantine node {self.node_id} dropped message")
                return
        
        # Process message based on type
        msg_type = message.get('type')
        if msg_type in self.message_handlers:
            self.message_handlers[msg_type](message)
    
    def register_message_handler(self, msg_type: str, handler: Callable) -> None:
        """
        Register a handler for a specific message type.
        
        Args:
            msg_type: Type of message
            handler: Callable to handle the message
        """
        self.message_handlers[msg_type] = handler
    
    def process_inbox(self) -> None:
        """Process all messages in the inbox."""
        while self.inbox:
            message = self.inbox.pop(0)
            msg_type = message.get('type')
            
            if msg_type in self.message_handlers:
                try:
                    self.message_handlers[msg_type](message)
                except Exception as e:
                    self.logger.error(f"Error processing message: {e}")
    
    def sign_message(self, message: str) -> str:
        """
        Sign a message with the node's private key.
        
        Args:
            message: Message to sign
            
        Returns:
            Signature string
        """
        return hashlib.sha256(
            f"{message}:{self.private_key}".encode()
        ).hexdigest()
    
    def verify_signature(self, message: str, signature: str, public_key: str) -> bool:
        """
        Verify a message signature.
        
        Args:
            message: Original message
            signature: Signature to verify
            public_key: Public key of the signer
            
        Returns:
            True if signature is valid
        """
        expected_sig = hashlib.sha256(
            f"{message}:{public_key}".encode()
        ).hexdigest()
        return signature == expected_sig
    
    def get_statistics(self) -> Dict:
        """Get node statistics."""
        return {
            'node_id': self.node_id,
            'role': self.role.value,
            'status': self.status.value,
            'is_honest': self.is_honest(),
            'num_peers': len(self.peers),
            'tx_pool_size': self.tx_pool.size(),
            'current_round': self.current_round,
            'current_epoch': self.current_epoch,
            **self.stats
        }
    
    def __repr__(self) -> str:
        return f"ConsensusNode(id={self.node_id}, role={self.role.value}, status={self.status.value})"
