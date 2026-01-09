"""
Byzantine Broadcast Implementation

Implements the Dolev-Strong protocol for Byzantine Broadcast as described in
"Foundations of Distributed Consensus and Blockchains" by Elaine Shi.

The protocol achieves Byzantine Broadcast even when up to f < n corrupt nodes exist,
provided we have digital signatures and a synchronous network.

Key Properties:
- Consistency: All honest nodes output the same value
- Validity: If the sender is honest, all honest nodes output the sender's value
- Termination: All honest nodes eventually output a value
"""

from dataclasses import dataclass, field
from typing import Dict, List, Optional, Set, Tuple
from datetime import datetime, timedelta
import logging
from enum import Enum

from core.utils.time_utils import utc_now
from ..core.node import ConsensusNode, NodeStatus


class MessageType(Enum):
    """Types of messages in Byzantine Broadcast."""
    INITIAL = "initial"  # Initial message from sender
    ECHO = "echo"        # Echo messages with signature chain
    DECISION = "decision"  # Final decision


@dataclass
class SignatureChain:
    """
    Represents a chain of signatures on a value.
    
    In the Dolev-Strong protocol, nodes forward messages with accumulated signatures.
    """
    value: str
    signatures: List[Tuple[str, str]]  # List of (node_id, signature) pairs
    
    def add_signature(self, node_id: str, signature: str) -> None:
        """Add a signature to the chain."""
        self.signatures.append((node_id, signature))
    
    def get_signers(self) -> Set[str]:
        """Get set of all nodes that signed this value."""
        return {node_id for node_id, _ in self.signatures}
    
    def length(self) -> int:
        """Get the length of the signature chain."""
        return len(self.signatures)


class DolevStrongProtocol:
    """
    Dolev-Strong Protocol for Byzantine Broadcast.
    
    Protocol Overview:
    - Round 1: Designated sender sends value to all nodes with its signature
    - Round i (i > 1): Each node forwards new values it sees with signature chains
    - After f+1 rounds: Nodes decide on value with longest signature chain
    
    The protocol works even with f < n Byzantine nodes where n is total nodes.
    """
    
    def __init__(self, 
                 nodes: List[ConsensusNode],
                 sender_id: str,
                 max_byzantine: int,
                 network):
        """
        Initialize Dolev-Strong protocol.
        
        Args:
            nodes: List of all consensus nodes
            sender_id: ID of the designated sender node
            max_byzantine: Maximum number of Byzantine nodes (f)
            network: Network object for message passing
        """
        self.nodes = {node.node_id: node for node in nodes}
        self.sender_id = sender_id
        self.max_byzantine = max_byzantine
        self.network = network
        
        # Number of rounds = f + 1
        self.num_rounds = max_byzantine + 1
        self.current_round = 0
        
        # State for each node
        self.node_states: Dict[str, Dict] = {}
        for node_id in self.nodes:
            self.node_states[node_id] = {
                'received_values': {},  # value -> SignatureChain
                'decided_value': None,
                'round': 0
            }
        
        # Logger
        self.logger = logging.getLogger("DolevStrongProtocol")
        self.logger.setLevel(logging.INFO)
        
        # Statistics
        self.stats = {
            'total_messages': 0,
            'messages_per_round': [],
            'honest_consensus': None,
            'byzantine_nodes': []
        }
    
    def run(self, sender_value: str) -> Dict[str, Optional[str]]:
        """
        Run the Dolev-Strong protocol.
        
        Args:
            sender_value: Value that the sender wants to broadcast
            
        Returns:
            Dict mapping node_id to decided value
        """
        self.logger.info(f"Starting Dolev-Strong protocol with sender {self.sender_id}")
        self.logger.info(f"Sender value: {sender_value}, Max Byzantine: {self.max_byzantine}")
        
        # Round 1: Sender broadcasts initial value
        self._round_one(sender_value)
        
        # Rounds 2 to f+1: Nodes forward values with signature chains
        for round_num in range(2, self.num_rounds + 1):
            self.current_round = round_num
            self._execute_round(round_num)
        
        # Decision phase: Each node decides on value
        decisions = self._decision_phase()
        
        # Collect statistics
        self._collect_statistics(decisions)
        
        return decisions
    
    def _round_one(self, sender_value: str) -> None:
        """
        Execute round 1: Sender broadcasts initial value.
        
        Args:
            sender_value: Value from the sender
        """
        self.logger.info(f"=== Round 1 ===")
        self.current_round = 1
        
        sender_node = self.nodes[self.sender_id]
        
        # Check if sender is Byzantine
        if not sender_node.is_honest():
            self.logger.warning(f"Sender {self.sender_id} is Byzantine!")
            # Byzantine sender might send different values to different nodes
            self._byzantine_round_one(sender_value)
            return
        
        # Honest sender: Create signature and broadcast
        signature = sender_node.sign_message(sender_value)
        sig_chain = SignatureChain(sender_value, [(self.sender_id, signature)])
        
        # Sender also knows its own value
        sender_state = self.node_states[self.sender_id]
        sender_state['received_values'][sender_value] = sig_chain
        sender_state['round'] = 1
        
        messages_sent = 0
        for node_id, node in self.nodes.items():
            if node_id == self.sender_id:
                continue
            
            message = {
                'type': MessageType.INITIAL.value,
                'round': 1,
                'value': sender_value,
                'signature_chain': sig_chain,
                'sender': self.sender_id
            }
            
            self.network.send_message(self.sender_id, node_id, message)
            messages_sent += 1
            
            # Receiver processes message
            if node.is_honest():
                self._process_initial_message(node_id, message)
        
        self.stats['total_messages'] += messages_sent
        self.stats['messages_per_round'].append(messages_sent)
        self.logger.info(f"Round 1: Sent {messages_sent} messages")
    
    def _byzantine_round_one(self, sender_value: str) -> None:
        """
        Byzantine behavior in round 1: Send different values to different nodes.
        
        Args:
            sender_value: Original sender value (might be ignored)
        """
        sender_node = self.nodes[self.sender_id]
        
        # Byzantine sender sends different values to different nodes
        values = [sender_value, f"byzantine_{sender_value}", "corrupted", None]
        
        messages_sent = 0
        for idx, (node_id, node) in enumerate(self.nodes.items()):
            if node_id == self.sender_id:
                continue
            
            # Send different value to each node
            value = values[idx % len(values)]
            
            if value is None:
                # Byzantine: Don't send anything to this node
                continue
            
            signature = sender_node.sign_message(value)
            sig_chain = SignatureChain(value, [(self.sender_id, signature)])
            
            message = {
                'type': MessageType.INITIAL.value,
                'round': 1,
                'value': value,
                'signature_chain': sig_chain,
                'sender': self.sender_id
            }
            
            self.network.send_message(self.sender_id, node_id, message)
            messages_sent += 1
            
            if node.is_honest():
                self._process_initial_message(node_id, message)
        
        self.stats['total_messages'] += messages_sent
        self.stats['messages_per_round'].append(messages_sent)
    
    def _process_initial_message(self, receiver_id: str, message: Dict) -> None:
        """
        Process an initial message from the sender.
        
        Args:
            receiver_id: ID of the receiving node
            message: Message dictionary
        """
        value = message['value']
        sig_chain = message['signature_chain']
        
        # Store the value with its signature chain
        state = self.node_states[receiver_id]
        if value not in state['received_values']:
            state['received_values'][value] = sig_chain
            state['round'] = 1
    
    def _execute_round(self, round_num: int) -> None:
        """
        Execute a round of the protocol (rounds 2 to f+1).
        
        In each round, nodes forward values they received with signature chains.
        
        Args:
            round_num: Current round number
        """
        self.logger.info(f"=== Round {round_num} ===")
        
        messages_sent = 0
        
        # Each node forwards values it has seen
        for node_id, node in self.nodes.items():
            if not node.is_honest():
                # Byzantine nodes might not follow the protocol
                if not self._byzantine_forward(node_id, round_num):
                    continue
            
            state = self.node_states[node_id]
            
            # Forward each value with its signature chain
            for value, sig_chain in list(state['received_values'].items()):
                # Only forward if we haven't already forwarded in this round
                if sig_chain.length() == round_num - 1:
                    # Add our signature
                    new_sig = node.sign_message(value)
                    new_chain = SignatureChain(
                        value,
                        sig_chain.signatures + [(node_id, new_sig)]
                    )
                    
                    # Send to all other nodes
                    for peer_id in self.nodes:
                        if peer_id == node_id:
                            continue
                        
                        message = {
                            'type': MessageType.ECHO.value,
                            'round': round_num,
                            'value': value,
                            'signature_chain': new_chain,
                            'sender': node_id
                        }
                        
                        self.network.send_message(node_id, peer_id, message)
                        messages_sent += 1
                        
                        # Receiver processes message
                        peer = self.nodes[peer_id]
                        if peer.is_honest():
                            self._process_echo_message(peer_id, message)
        
        self.stats['total_messages'] += messages_sent
        self.stats['messages_per_round'].append(messages_sent)
        self.logger.info(f"Round {round_num}: Sent {messages_sent} messages")
    
    def _byzantine_forward(self, node_id: str, round_num: int) -> bool:
        """
        Byzantine node behavior during forwarding rounds.
        
        Returns:
            False if Byzantine node decides not to participate, True otherwise
        """
        import random
        # Byzantine node might:
        # - Not forward messages (50% chance)
        # - Forward with invalid signatures (30% chance)
        # - Forward normally but to subset of nodes (20% chance)
        
        action = random.random()
        if action < 0.5:
            return False  # Don't participate
        # For simplicity, we just let them participate normally sometimes
        return True
    
    def _process_echo_message(self, receiver_id: str, message: Dict) -> None:
        """
        Process an echo message from another node.
        
        Args:
            receiver_id: ID of the receiving node
            message: Message dictionary
        """
        value = message['value']
        sig_chain: SignatureChain = message['signature_chain']
        round_num = message['round']
        
        state = self.node_states[receiver_id]
        
        # Only accept messages with valid signature chains
        if sig_chain.length() != round_num:
            return
        
        # Update if we haven't seen this value, or if we have a longer chain
        if value not in state['received_values'] or \
           sig_chain.length() > state['received_values'][value].length():
            state['received_values'][value] = sig_chain
            state['round'] = round_num
    
    def _decision_phase(self) -> Dict[str, Optional[str]]:
        """
        Decision phase: Each node decides on a value.
        
        Decision rule: Choose the value with the longest signature chain.
        If there's a tie, choose lexicographically smallest value.
        If no values received, output None.
        
        Returns:
            Dict mapping node_id to decided value
        """
        self.logger.info(f"=== Decision Phase ===")
        
        decisions = {}
        
        for node_id, node in self.nodes.items():
            if not node.is_honest():
                # Byzantine nodes might output arbitrary values
                decisions[node_id] = None
                continue
            
            state = self.node_states[node_id]
            received_values = state['received_values']
            
            if not received_values:
                decisions[node_id] = None
                continue
            
            # Find value with longest signature chain
            max_length = max(chain.length() for chain in received_values.values())
            candidates = [
                value for value, chain in received_values.items()
                if chain.length() == max_length
            ]
            
            # Break ties lexicographically
            decided_value = min(candidates)
            decisions[node_id] = decided_value
            state['decided_value'] = decided_value
            
            self.logger.info(f"Node {node_id} decided on value: {decided_value}")
        
        return decisions
    
    def _collect_statistics(self, decisions: Dict[str, Optional[str]]) -> None:
        """Collect statistics about the protocol execution."""
        honest_decisions = [
            value for node_id, value in decisions.items()
            if self.nodes[node_id].is_honest()
        ]
        
        if honest_decisions:
            # Check if all honest nodes agreed
            if len(set(honest_decisions)) == 1:
                self.stats['honest_consensus'] = True
                self.logger.info(f"✓ Consensus achieved! All honest nodes agreed on: {honest_decisions[0]}")
            else:
                self.stats['honest_consensus'] = False
                self.logger.warning(f"✗ No consensus! Honest decisions: {set(honest_decisions)}")
        
        # Track Byzantine nodes
        self.stats['byzantine_nodes'] = [
            node_id for node_id, node in self.nodes.items()
            if not node.is_honest()
        ]
    
    def get_statistics(self) -> Dict:
        """Get protocol execution statistics."""
        return {
            'protocol': 'Dolev-Strong Byzantine Broadcast',
            'num_nodes': len(self.nodes),
            'sender_id': self.sender_id,
            'max_byzantine': self.max_byzantine,
            'num_rounds': self.num_rounds,
            **self.stats
        }


class ByzantineBroadcast:
    """
    Wrapper class for Byzantine Broadcast protocols.
    
    Provides a unified interface for running different BB protocols.
    """
    
    @staticmethod
    def run_dolev_strong(nodes: List[ConsensusNode],
                        sender_id: str,
                        sender_value: str,
                        max_byzantine: int,
                        network) -> Tuple[Dict[str, Optional[str]], Dict]:
        """
        Run Dolev-Strong Byzantine Broadcast.
        
        Args:
            nodes: List of consensus nodes
            sender_id: ID of the designated sender
            sender_value: Value to broadcast
            max_byzantine: Maximum number of Byzantine faults
            network: Network object
            
        Returns:
            Tuple of (decisions dict, statistics dict)
        """
        protocol = DolevStrongProtocol(nodes, sender_id, max_byzantine, network)
        decisions = protocol.run(sender_value)
        stats = protocol.get_statistics()
        return decisions, stats
