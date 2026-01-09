"""
Transaction Management

Implements transaction structure, validation, and pooling for the blockchain consensus system.
"""

from dataclasses import dataclass, field
from decimal import Decimal
from datetime import datetime
from typing import Optional, List, Dict, Set
from uuid import UUID, uuid4
from enum import Enum
import hashlib
import json

from core.utils.time_utils import utc_now


class TransactionType(Enum):
    """Types of transactions in the trading system."""
    TRADE = "trade"
    ORDER_PLACEMENT = "order_placement"
    ORDER_CANCELLATION = "order_cancellation"
    SETTLEMENT = "settlement"
    ACCOUNT_UPDATE = "account_update"


class TransactionStatus(Enum):
    """Transaction status in the consensus pipeline."""
    PENDING = "pending"
    VALIDATED = "validated"
    COMMITTED = "committed"
    REJECTED = "rejected"


@dataclass
class Transaction:
    """
    Represents a transaction in the blockchain system.
    
    Each transaction represents an atomic operation in the trading system
    that needs to be ordered and agreed upon by the consensus protocol.
    """
    id: UUID
    type: TransactionType
    timestamp: datetime
    sender: str  # Agent ID or system identifier
    data: Dict  # Transaction-specific data
    signature: Optional[str] = None
    status: TransactionStatus = TransactionStatus.PENDING
    block_number: Optional[int] = None
    block_hash: Optional[str] = None
    
    def __post_init__(self):
        """Compute transaction hash after initialization."""
        if not hasattr(self, '_hash'):
            self._hash = self.compute_hash()
    
    def compute_hash(self) -> str:
        """
        Compute cryptographic hash of the transaction.
        
        Uses SHA-256 to create a unique identifier for the transaction
        based on its contents (excluding signature and status).
        """
        tx_dict = {
            'id': str(self.id),
            'type': self.type.value,
            'timestamp': self.timestamp.isoformat(),
            'sender': self.sender,
            'data': json.dumps(self.data, sort_keys=True, default=str)
        }
        tx_string = json.dumps(tx_dict, sort_keys=True)
        return hashlib.sha256(tx_string.encode()).hexdigest()
    
    @property
    def hash(self) -> str:
        """Get the transaction hash."""
        return self._hash
    
    def sign(self, private_key: str) -> None:
        """
        Sign the transaction with a private key.
        
        In a real implementation, this would use actual cryptographic signing.
        For simulation purposes, we create a simple signature based on the hash.
        """
        self.signature = hashlib.sha256(
            f"{self._hash}:{private_key}".encode()
        ).hexdigest()
    
    def verify_signature(self, public_key: str) -> bool:
        """
        Verify transaction signature.
        
        Args:
            public_key: Public key of the sender
            
        Returns:
            True if signature is valid, False otherwise
        """
        if self.signature is None:
            return False
        
        # Simple verification for simulation
        # Real implementation would use actual cryptographic verification
        expected_sig = hashlib.sha256(
            f"{self._hash}:{public_key}".encode()
        ).hexdigest()
        return self.signature == expected_sig
    
    def to_dict(self) -> Dict:
        """Convert transaction to dictionary format."""
        return {
            'id': str(self.id),
            'type': self.type.value,
            'timestamp': self.timestamp.isoformat(),
            'sender': self.sender,
            'data': self.data,
            'signature': self.signature,
            'status': self.status.value,
            'block_number': self.block_number,
            'block_hash': self.block_hash,
            'hash': self._hash
        }
    
    @classmethod
    def from_trade(cls, trade, sender: str) -> 'Transaction':
        """
        Create a transaction from a trade execution.
        
        Args:
            trade: Trade object from the matching engine
            sender: ID of the agent initiating the transaction
            
        Returns:
            New Transaction instance
        """
        return cls(
            id=uuid4(),
            type=TransactionType.TRADE,
            timestamp=utc_now(),
            sender=sender,
            data={
                'trade_id': str(trade.id),
                'symbol': trade.symbol,
                'price': str(trade.price),
                'quantity': str(trade.quantity),
                'buyer_id': trade.buyer_id,
                'seller_id': trade.seller_id,
                'timestamp': trade.timestamp.isoformat()
            }
        )
    
    @classmethod
    def from_order(cls, order, sender: str) -> 'Transaction':
        """
        Create a transaction from an order placement.
        
        Args:
            order: Order object
            sender: ID of the agent placing the order
            
        Returns:
            New Transaction instance
        """
        return cls(
            id=uuid4(),
            type=TransactionType.ORDER_PLACEMENT,
            timestamp=utc_now(),
            sender=sender,
            data={
                'order_id': str(order.id),
                'symbol': order.symbol,
                'side': order.side.value,
                'type': order.type.value,
                'quantity': str(order.quantity),
                'price': str(order.price) if order.price else None,
                'agent_id': order.agent_id
            }
        )


class TransactionPool:
    """
    Transaction pool (mempool) for managing pending transactions.
    
    The pool holds transactions that are waiting to be included in a block
    and agreed upon by the consensus protocol.
    """
    
    def __init__(self, max_size: int = 10000):
        """
        Initialize transaction pool.
        
        Args:
            max_size: Maximum number of transactions in the pool
        """
        self.max_size = max_size
        self.transactions: Dict[str, Transaction] = {}  # hash -> transaction
        self.pending_tx_ids: Set[str] = set()
        self.validated_tx_ids: Set[str] = set()
        
    def add_transaction(self, tx: Transaction) -> bool:
        """
        Add a new transaction to the pool.
        
        Args:
            tx: Transaction to add
            
        Returns:
            True if added successfully, False otherwise
        """
        if len(self.transactions) >= self.max_size:
            return False
        
        tx_hash = tx.hash
        if tx_hash in self.transactions:
            return False  # Already exists
        
        self.transactions[tx_hash] = tx
        self.pending_tx_ids.add(tx_hash)
        return True
    
    def remove_transaction(self, tx_hash: str) -> Optional[Transaction]:
        """
        Remove a transaction from the pool.
        
        Args:
            tx_hash: Hash of the transaction to remove
            
        Returns:
            Removed transaction or None if not found
        """
        tx = self.transactions.pop(tx_hash, None)
        if tx:
            self.pending_tx_ids.discard(tx_hash)
            self.validated_tx_ids.discard(tx_hash)
        return tx
    
    def get_transaction(self, tx_hash: str) -> Optional[Transaction]:
        """Get a transaction by its hash."""
        return self.transactions.get(tx_hash)
    
    def get_pending_transactions(self, limit: Optional[int] = None) -> List[Transaction]:
        """
        Get pending transactions from the pool.
        
        Args:
            limit: Maximum number of transactions to return
            
        Returns:
            List of pending transactions
        """
        pending_txs = [
            self.transactions[tx_hash]
            for tx_hash in self.pending_tx_ids
            if tx_hash in self.transactions
        ]
        
        # Sort by timestamp
        pending_txs.sort(key=lambda tx: tx.timestamp)
        
        if limit:
            return pending_txs[:limit]
        return pending_txs
    
    def mark_validated(self, tx_hash: str) -> bool:
        """
        Mark a transaction as validated.
        
        Args:
            tx_hash: Hash of the transaction
            
        Returns:
            True if marked successfully, False if not found
        """
        if tx_hash not in self.transactions:
            return False
        
        self.pending_tx_ids.discard(tx_hash)
        self.validated_tx_ids.add(tx_hash)
        self.transactions[tx_hash].status = TransactionStatus.VALIDATED
        return True
    
    def clear_committed(self, tx_hashes: List[str]) -> None:
        """
        Remove committed transactions from the pool.
        
        Args:
            tx_hashes: List of transaction hashes to remove
        """
        for tx_hash in tx_hashes:
            self.remove_transaction(tx_hash)
    
    def size(self) -> int:
        """Get current size of the transaction pool."""
        return len(self.transactions)
    
    def get_statistics(self) -> Dict:
        """Get statistics about the transaction pool."""
        return {
            'total_transactions': len(self.transactions),
            'pending': len(self.pending_tx_ids),
            'validated': len(self.validated_tx_ids),
            'max_size': self.max_size,
            'utilization': len(self.transactions) / self.max_size
        }
