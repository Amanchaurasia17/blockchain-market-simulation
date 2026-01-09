"""
Streamlet: A Simple Blockchain Protocol

Implements the Streamlet protocol as described in "Foundations of Distributed 
Consensus and Blockchains" by Elaine Shi.

Streamlet is a simple, elegant blockchain protocol that achieves:
- Consistency: Finalized blocks are never reversed
- Liveness: New blocks are continually added
- Partial Synchrony: Works after network stabilizes

Key concepts:
- Epochs: Time is divided into epochs, each with a designated leader
- Blocks: Contain transactions and link to previous blocks
- Notarization: Blocks are voted on by validators
- Finalization: Three consecutive notarized blocks finalize the chain
"""

from dataclasses import dataclass, field
from typing import Dict, List, Optional, Set
from datetime import datetime, timedelta
from decimal import Decimal
import hashlib
import json
import logging

from core.utils.time_utils import utc_now
from ..core.transaction import Transaction
from ..core.node import ConsensusNode


@dataclass
class Block:
    """
    Represents a block in the blockchain.
    
    Each block contains:
    - Transactions to be ordered
    - Hash of parent block
    - Metadata (epoch, proposer, etc.)
    """
    
    epoch: int
    transactions: List[Transaction]
    parent_hash: str
    proposer_id: str
    timestamp: datetime
    
    # Consensus metadata
    votes: Set[str] = field(default_factory=set)  # Node IDs that voted
    is_notarized: bool = False
    is_finalized: bool = False
    
    # Block hash (computed lazily)
    _hash: Optional[str] = field(default=None, init=False)
    
    def compute_hash(self) -> str:
        """
        Compute cryptographic hash of the block.
        
        Returns:
            SHA-256 hash of block contents
        """
        block_dict = {
            'epoch': self.epoch,
            'parent_hash': self.parent_hash,
            'proposer_id': self.proposer_id,
            'timestamp': self.timestamp.isoformat(),
            'transactions': [tx.hash for tx in self.transactions]
        }
        block_string = json.dumps(block_dict, sort_keys=True)
        return hashlib.sha256(block_string.encode()).hexdigest()
    
    @property
    def hash(self) -> str:
        """Get the block hash, computing if necessary."""
        if self._hash is None:
            self._hash = self.compute_hash()
        return self._hash
    
    def add_vote(self, voter_id: str) -> None:
        """
        Add a vote from a validator.
        
        Args:
            voter_id: ID of the voting node
        """
        self.votes.add(voter_id)
    
    def get_vote_count(self) -> int:
        """Get the number of votes this block has received."""
        return len(self.votes)
    
    def to_dict(self) -> Dict:
        """Convert block to dictionary format."""
        return {
            'hash': self.hash,
            'epoch': self.epoch,
            'parent_hash': self.parent_hash,
            'proposer_id': self.proposer_id,
            'timestamp': self.timestamp.isoformat(),
            'num_transactions': len(self.transactions),
            'transaction_hashes': [tx.hash for tx in self.transactions],
            'votes': list(self.votes),
            'is_notarized': self.is_notarized,
            'is_finalized': self.is_finalized
        }
    
    def __repr__(self) -> str:
        return f"Block(epoch={self.epoch}, hash={self.hash[:8]}..., txs={len(self.transactions)})"


@dataclass
class Epoch:
    """
    Represents an epoch in the Streamlet protocol.
    
    Each epoch has:
    - A designated leader who proposes a block
    - A time duration
    - Voting phase for notarization
    """
    
    number: int
    leader_id: str
    start_time: datetime
    duration: timedelta
    
    @property
    def end_time(self) -> datetime:
        """Get the end time of this epoch."""
        return self.start_time + self.duration
    
    def is_active(self, current_time: datetime) -> bool:
        """Check if this epoch is currently active."""
        return self.start_time <= current_time < self.end_time
    
    def is_complete(self, current_time: datetime) -> bool:
        """Check if this epoch has completed."""
        return current_time >= self.end_time


class Streamlet:
    """
    Streamlet Blockchain Protocol.
    
    Protocol Overview:
    1. Time is divided into epochs
    2. Each epoch has a designated leader (round-robin)
    3. Leader proposes a block extending the longest notarized chain
    4. Validators vote on the proposed block
    5. Block with 2n/3 votes becomes notarized
    6. Three consecutive notarized blocks finalize the chain
    
    The protocol tolerates f < n/3 Byzantine faults.
    """
    
    def __init__(self,
                 nodes: List[ConsensusNode],
                 epoch_duration: timedelta = timedelta(seconds=5),
                 network = None):
        """
        Initialize Streamlet protocol.
        
        Args:
            nodes: List of validator nodes
            epoch_duration: Duration of each epoch
            network: Network object for message passing
        """
        self.nodes = {node.node_id: node for node in nodes}
        self.epoch_duration = epoch_duration
        self.network = network
        
        # Blockchain state
        self.genesis_block = self._create_genesis_block()
        self.blocks: Dict[str, Block] = {self.genesis_block.hash: self.genesis_block}
        self.notarized_blocks: Set[str] = {self.genesis_block.hash}
        self.finalized_blocks: List[str] = [self.genesis_block.hash]
        
        # Current epoch
        self.current_epoch_num = 0
        self.start_time = utc_now()
        
        # Leader rotation (round-robin)
        self.validator_list = list(self.nodes.keys())
        
        # Longest notarized chain
        self.longest_notarized_chain: List[str] = [self.genesis_block.hash]
        
        # Statistics
        self.stats = {
            'total_blocks_proposed': 0,
            'total_blocks_notarized': 0,
            'total_blocks_finalized': 1,  # Genesis
            'total_transactions': 0,
            'epochs_completed': 0,
        }
        
        # Logger
        self.logger = logging.getLogger("Streamlet")
        self.logger.setLevel(logging.INFO)
        
        # Register message handlers for all nodes
        self._setup_message_handlers()
    
    def _create_genesis_block(self) -> Block:
        """Create the genesis block."""
        genesis = Block(
            epoch=0,
            transactions=[],
            parent_hash="0" * 64,  # No parent
            proposer_id="genesis",
            timestamp=utc_now()
        )
        genesis.is_notarized = True
        genesis.is_finalized = True
        return genesis
    
    def _setup_message_handlers(self) -> None:
        """Setup message handlers for all nodes."""
        for node in self.nodes.values():
            node.register_message_handler('block_proposal', self._handle_block_proposal)
            node.register_message_handler('vote', self._handle_vote)
    
    def get_leader(self, epoch: int) -> str:
        """
        Get the designated leader for an epoch.
        
        Uses round-robin leader rotation.
        
        Args:
            epoch: Epoch number
            
        Returns:
            ID of the leader node
        """
        return self.validator_list[epoch % len(self.validator_list)]
    
    def run(self, num_epochs: int, transaction_rate: int = 5) -> Dict:
        """
        Run the Streamlet protocol for a specified number of epochs.
        
        Args:
            num_epochs: Number of epochs to run
            transaction_rate: Average number of transactions per epoch
            
        Returns:
            Dictionary with execution results and statistics
        """
        self.logger.info(f"Starting Streamlet protocol for {num_epochs} epochs")
        self.logger.info(f"Validators: {len(self.nodes)}, Epoch duration: {self.epoch_duration}")
        
        for epoch_num in range(1, num_epochs + 1):
            self.current_epoch_num = epoch_num
            epoch = self._create_epoch(epoch_num)
            
            self.logger.info(f"\n{'='*60}")
            self.logger.info(f"Epoch {epoch_num} - Leader: {epoch.leader_id}")
            self.logger.info(f"{'='*60}")
            
            # Execute the epoch
            self._execute_epoch(epoch, transaction_rate)
            
            # Check for finalization
            self._check_finalization()
            
            self.stats['epochs_completed'] += 1
        
        # Collect final statistics
        results = self._get_results()
        
        self.logger.info(f"\n{'='*60}")
        self.logger.info("Streamlet Protocol Completed")
        self.logger.info(f"{'='*60}")
        self.logger.info(f"Total Blocks Proposed: {self.stats['total_blocks_proposed']}")
        self.logger.info(f"Total Blocks Notarized: {self.stats['total_blocks_notarized']}")
        self.logger.info(f"Total Blocks Finalized: {self.stats['total_blocks_finalized']}")
        self.logger.info(f"Total Transactions: {self.stats['total_transactions']}")
        self.logger.info(f"Longest Chain Length: {len(self.longest_notarized_chain)}")
        
        return results
    
    def _create_epoch(self, epoch_num: int) -> Epoch:
        """Create an epoch object."""
        leader_id = self.get_leader(epoch_num)
        start_time = self.start_time + (epoch_num - 1) * self.epoch_duration
        
        return Epoch(
            number=epoch_num,
            leader_id=leader_id,
            start_time=start_time,
            duration=self.epoch_duration
        )
    
    def _execute_epoch(self, epoch: Epoch, transaction_rate: int) -> None:
        """
        Execute a single epoch.
        
        Args:
            epoch: Epoch to execute
            transaction_rate: Number of transactions to generate
        """
        leader = self.nodes[epoch.leader_id]
        
        # Phase 1: Leader proposes block (if honest)
        if leader.is_honest():
            block = self._propose_block(epoch, transaction_rate)
            if block:
                self.logger.info(f"Leader {epoch.leader_id} proposed block {block.hash[:8]}...")
        else:
            self.logger.warning(f"Leader {epoch.leader_id} is Byzantine - might not propose or propose invalid block")
            # Byzantine leader might not propose, or propose invalid block
            import random
            if random.random() < 0.5:
                # Propose a valid block sometimes
                block = self._propose_block(epoch, transaction_rate)
            else:
                # Don't propose anything
                self.logger.warning(f"Byzantine leader {epoch.leader_id} did not propose a block")
                return
        
        # Phase 2: Validators vote on the proposed block
        self._voting_phase(block)
        
        # Phase 3: Check if block is notarized
        self._check_notarization(block)
    
    def _propose_block(self, epoch: Epoch, num_txs: int) -> Optional[Block]:
        """
        Leader proposes a new block.
        
        Args:
            epoch: Current epoch
            num_txs: Number of transactions to include
            
        Returns:
            Proposed block or None if unable to propose
        """
        leader = self.nodes[epoch.leader_id]
        
        # Get transactions from leader's tx pool
        transactions = leader.tx_pool.get_pending_transactions(limit=num_txs)
        
        # If no transactions, create some dummy ones for simulation
        if not transactions:
            from ..core.transaction import TransactionType
            from uuid import uuid4
            
            for i in range(num_txs):
                tx = Transaction(
                    id=uuid4(),
                    type=TransactionType.TRADE,
                    timestamp=utc_now(),
                    sender=leader.node_id,
                    data={'epoch': epoch.number, 'index': i}
                )
                tx.sign(leader.private_key)
                transactions.append(tx)
        
        # Create block extending longest notarized chain
        parent_hash = self.longest_notarized_chain[-1] if self.longest_notarized_chain else self.genesis_block.hash
        
        block = Block(
            epoch=epoch.number,
            transactions=transactions,
            parent_hash=parent_hash,
            proposer_id=epoch.leader_id,
            timestamp=utc_now()
        )
        
        # Add block to blockchain
        self.blocks[block.hash] = block
        self.stats['total_blocks_proposed'] += 1
        self.stats['total_transactions'] += len(transactions)
        
        # Broadcast block proposal
        self._broadcast_block(block)
        
        return block
    
    def _broadcast_block(self, block: Block) -> None:
        """
        Broadcast block proposal to all validators.
        
        Args:
            block: Block to broadcast
        """
        message = {
            'type': 'block_proposal',
            'block': block,
            'epoch': block.epoch,
            'sender': block.proposer_id
        }
        
        for node_id in self.nodes:
            if node_id != block.proposer_id:
                self.network.send_message(block.proposer_id, node_id, message)
    
    def _handle_block_proposal(self, message: Dict) -> None:
        """
        Handle a block proposal message.
        
        Args:
            message: Block proposal message
        """
        block: Block = message['block']
        # Block is already added to self.blocks by the proposer
        # Validators will vote on it in the voting phase
    
    def _voting_phase(self, block: Block) -> None:
        """
        Voting phase: Validators vote on the proposed block.
        
        Args:
            block: Block to vote on
        """
        self.logger.info(f"Voting phase for block {block.hash[:8]}...")
        
        votes = 0
        for node_id, node in self.nodes.items():
            if not node.is_honest():
                # Byzantine node might not vote or vote on invalid blocks
                import random
                if random.random() < 0.3:
                    continue
            
            # Vote if block extends longest notarized chain
            if self._should_vote_for_block(node_id, block):
                self._cast_vote(node_id, block)
                votes += 1
        
        self.logger.info(f"Block {block.hash[:8]}... received {votes} votes")
    
    def _should_vote_for_block(self, voter_id: str, block: Block) -> bool:
        """
        Determine if a validator should vote for a block.
        
        Voting rule: Vote if block extends the longest notarized chain.
        
        Args:
            voter_id: ID of the voting node
            block: Block to evaluate
            
        Returns:
            True if should vote, False otherwise
        """
        # Check if parent is notarized
        if block.parent_hash not in self.notarized_blocks:
            return False
        
        # Check if block extends longest notarized chain
        parent_block = self.blocks.get(block.parent_hash)
        if not parent_block:
            return False
        
        # Vote for blocks that extend the longest notarized chain
        return block.parent_hash in self.longest_notarized_chain
    
    def _cast_vote(self, voter_id: str, block: Block) -> None:
        """
        Cast a vote for a block.
        
        Args:
            voter_id: ID of the voting node
            block: Block to vote for
        """
        voter = self.nodes[voter_id]
        
        # Add vote to block
        block.add_vote(voter_id)
        
        # Broadcast vote
        vote_message = {
            'type': 'vote',
            'block_hash': block.hash,
            'voter': voter_id,
            'epoch': block.epoch
        }
        
        for node_id in self.nodes:
            if node_id != voter_id:
                self.network.send_message(voter_id, node_id, vote_message)
    
    def _handle_vote(self, message: Dict) -> None:
        """
        Handle a vote message.
        
        Args:
            message: Vote message
        """
        block_hash = message['block_hash']
        voter = message['voter']
        
        if block_hash in self.blocks:
            block = self.blocks[block_hash]
            block.add_vote(voter)
    
    def _check_notarization(self, block: Block) -> None:
        """
        Check if a block has been notarized.
        
        A block is notarized if it receives votes from >= 2n/3 validators.
        
        Args:
            block: Block to check
        """
        n = len(self.nodes)
        threshold = (2 * n) // 3
        
        if block.get_vote_count() >= threshold and not block.is_notarized:
            block.is_notarized = True
            self.notarized_blocks.add(block.hash)
            self.stats['total_blocks_notarized'] += 1
            
            self.logger.info(f"✓ Block {block.hash[:8]}... is NOTARIZED!")
            
            # Update longest notarized chain
            self._update_longest_chain(block)
    
    def _update_longest_chain(self, block: Block) -> None:
        """
        Update the longest notarized chain.
        
        Args:
            block: Newly notarized block
        """
        # Find chain from genesis to this block
        chain = []
        current = block
        
        while current.hash != self.genesis_block.hash:
            chain.append(current.hash)
            parent = self.blocks.get(current.parent_hash)
            if not parent or not parent.is_notarized:
                break
            current = parent
        
        chain.append(self.genesis_block.hash)
        chain.reverse()
        
        # Update if longer than current longest chain
        if len(chain) > len(self.longest_notarized_chain):
            self.longest_notarized_chain = chain
            self.logger.info(f"Longest notarized chain updated to length {len(chain)}")
    
    def _check_finalization(self) -> None:
        """
        Check for finalization rule: Three consecutive notarized blocks.
        
        Finalization rule: If there are three notarized blocks B1, B2, B3
        such that B2 extends B1 and B3 extends B2, then B1 is finalized.
        """
        if len(self.longest_notarized_chain) < 3:
            return
        
        # Check last three blocks in longest chain
        for i in range(len(self.longest_notarized_chain) - 2):
            b1_hash = self.longest_notarized_chain[i]
            b2_hash = self.longest_notarized_chain[i + 1]
            b3_hash = self.longest_notarized_chain[i + 2]
            
            b1 = self.blocks[b1_hash]
            b2 = self.blocks[b2_hash]
            b3 = self.blocks[b3_hash]
            
            # Check if all three are notarized and consecutive
            if (b1.is_notarized and b2.is_notarized and b3.is_notarized and
                b2.parent_hash == b1_hash and b3.parent_hash == b2_hash):
                
                # Finalize B1 if not already finalized
                if not b1.is_finalized and b1_hash not in self.finalized_blocks:
                    b1.is_finalized = True
                    self.finalized_blocks.append(b1_hash)
                    self.stats['total_blocks_finalized'] += 1
                    self.logger.info(f"✓✓✓ Block {b1_hash[:8]}... is FINALIZED!")
    
    def _get_results(self) -> Dict:
        """Get protocol execution results."""
        return {
            'protocol': 'Streamlet',
            'num_validators': len(self.nodes),
            'genesis_hash': self.genesis_block.hash,
            'longest_chain_length': len(self.longest_notarized_chain),
            'finalized_chain': self.finalized_blocks,
            'stats': self.stats,
            'blocks': {
                block_hash: block.to_dict()
                for block_hash, block in self.blocks.items()
            }
        }
    
    def get_finalized_transactions(self) -> List[Transaction]:
        """
        Get all transactions from finalized blocks.
        
        Returns:
            List of finalized transactions in order
        """
        finalized_txs = []
        
        for block_hash in self.finalized_blocks:
            if block_hash == self.genesis_block.hash:
                continue
            
            block = self.blocks[block_hash]
            finalized_txs.extend(block.transactions)
        
        return finalized_txs
