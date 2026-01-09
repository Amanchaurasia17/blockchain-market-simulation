"""
Network Simulator

Simulates a synchronous network for consensus protocols.
Handles message passing between nodes with configurable delays and failures.
"""

from dataclasses import dataclass, field
from typing import Dict, List, Optional, Callable
from datetime import datetime, timedelta
from collections import defaultdict
import logging
import random

from core.utils.time_utils import utc_now


@dataclass
class NetworkMessage:
    """Represents a message in transit."""
    sender: str
    receiver: str
    message: Dict
    send_time: datetime
    deliver_time: datetime


class SynchronousNetwork:
    """
    Simulates a synchronous network for distributed consensus.
    
    In a synchronous network:
    - Messages are delivered within a bounded time (one round)
    - All nodes proceed in lockstep rounds
    - Network delays are predictable
    """
    
    def __init__(self, 
                 message_delay: timedelta = timedelta(milliseconds=100),
                 drop_rate: float = 0.0):
        """
        Initialize synchronous network.
        
        Args:
            message_delay: Time delay for message delivery
            drop_rate: Probability of dropping a message (for testing)
        """
        self.message_delay = message_delay
        self.drop_rate = drop_rate
        
        # Message queues
        self.in_transit: List[NetworkMessage] = []
        self.delivered: List[NetworkMessage] = []
        
        # Statistics
        self.stats = {
            'total_sent': 0,
            'total_delivered': 0,
            'total_dropped': 0,
            'messages_by_type': defaultdict(int),
        }
        
        # Logger
        self.logger = logging.getLogger("SynchronousNetwork")
        self.logger.setLevel(logging.INFO)
    
    def send_message(self, sender: str, receiver: str, message: Dict) -> bool:
        """
        Send a message from sender to receiver.
        
        Args:
            sender: ID of sending node
            receiver: ID of receiving node
            message: Message dictionary
            
        Returns:
            True if message was sent, False if dropped
        """
        # Simulate message drop
        if random.random() < self.drop_rate:
            self.stats['total_dropped'] += 1
            return False
        
        send_time = utc_now()
        deliver_time = send_time + self.message_delay
        
        net_message = NetworkMessage(
            sender=sender,
            receiver=receiver,
            message=message,
            send_time=send_time,
            deliver_time=deliver_time
        )
        
        self.in_transit.append(net_message)
        self.stats['total_sent'] += 1
        
        # Track message types
        msg_type = message.get('type', 'unknown')
        self.stats['messages_by_type'][msg_type] += 1
        
        return True
    
    def deliver_messages(self, current_time: datetime, nodes: Dict) -> int:
        """
        Deliver all messages that are ready.
        
        Args:
            current_time: Current simulation time
            nodes: Dictionary of node_id -> node
            
        Returns:
            Number of messages delivered
        """
        delivered_count = 0
        remaining_messages = []
        
        for net_msg in self.in_transit:
            if net_msg.deliver_time <= current_time:
                # Message is ready to deliver
                receiver = nodes.get(net_msg.receiver)
                if receiver:
                    receiver.receive_message(net_msg.message)
                    self.delivered.append(net_msg)
                    delivered_count += 1
                    self.stats['total_delivered'] += 1
            else:
                # Message still in transit
                remaining_messages.append(net_msg)
        
        self.in_transit = remaining_messages
        return delivered_count
    
    def get_statistics(self) -> Dict:
        """Get network statistics."""
        return {
            'total_sent': self.stats['total_sent'],
            'total_delivered': self.stats['total_delivered'],
            'total_dropped': self.stats['total_dropped'],
            'in_transit': len(self.in_transit),
            'messages_by_type': dict(self.stats['messages_by_type']),
            'delivery_rate': (
                self.stats['total_delivered'] / self.stats['total_sent']
                if self.stats['total_sent'] > 0 else 0
            )
        }
    
    def clear(self) -> None:
        """Clear all messages and reset statistics."""
        self.in_transit.clear()
        self.delivered.clear()
        self.stats = {
            'total_sent': 0,
            'total_delivered': 0,
            'total_dropped': 0,
            'messages_by_type': defaultdict(int),
        }


class AsynchronousNetwork:
    """
    Simulates an asynchronous network for distributed consensus.
    
    In an asynchronous network:
    - Message delays are unbounded
    - Messages can be arbitrarily delayed but eventually delivered
    - No timing assumptions
    """
    
    def __init__(self, 
                 min_delay: timedelta = timedelta(milliseconds=10),
                 max_delay: timedelta = timedelta(milliseconds=1000),
                 drop_rate: float = 0.0):
        """
        Initialize asynchronous network.
        
        Args:
            min_delay: Minimum message delay
            max_delay: Maximum message delay
            drop_rate: Probability of dropping a message
        """
        self.min_delay = min_delay
        self.max_delay = max_delay
        self.drop_rate = drop_rate
        
        # Message queues
        self.in_transit: List[NetworkMessage] = []
        self.delivered: List[NetworkMessage] = []
        
        # Statistics
        self.stats = {
            'total_sent': 0,
            'total_delivered': 0,
            'total_dropped': 0,
            'min_delay_ms': float('inf'),
            'max_delay_ms': 0,
            'avg_delay_ms': 0,
        }
        
        # Logger
        self.logger = logging.getLogger("AsynchronousNetwork")
        self.logger.setLevel(logging.INFO)
    
    def send_message(self, sender: str, receiver: str, message: Dict) -> bool:
        """
        Send a message with random delay.
        
        Args:
            sender: ID of sending node
            receiver: ID of receiving node
            message: Message dictionary
            
        Returns:
            True if message was sent, False if dropped
        """
        # Simulate message drop
        if random.random() < self.drop_rate:
            self.stats['total_dropped'] += 1
            return False
        
        # Random delay between min and max
        delay_ms = random.uniform(
            self.min_delay.total_seconds() * 1000,
            self.max_delay.total_seconds() * 1000
        )
        delay = timedelta(milliseconds=delay_ms)
        
        send_time = utc_now()
        deliver_time = send_time + delay
        
        net_message = NetworkMessage(
            sender=sender,
            receiver=receiver,
            message=message,
            send_time=send_time,
            deliver_time=deliver_time
        )
        
        self.in_transit.append(net_message)
        self.stats['total_sent'] += 1
        
        return True
    
    def deliver_messages(self, current_time: datetime, nodes: Dict) -> int:
        """
        Deliver all messages that are ready.
        
        Args:
            current_time: Current simulation time
            nodes: Dictionary of node_id -> node
            
        Returns:
            Number of messages delivered
        """
        delivered_count = 0
        remaining_messages = []
        
        for net_msg in self.in_transit:
            if net_msg.deliver_time <= current_time:
                # Message is ready to deliver
                receiver = nodes.get(net_msg.receiver)
                if receiver:
                    receiver.receive_message(net_msg.message)
                    self.delivered.append(net_msg)
                    delivered_count += 1
                    self.stats['total_delivered'] += 1
                    
                    # Track delay statistics
                    delay_ms = (net_msg.deliver_time - net_msg.send_time).total_seconds() * 1000
                    self.stats['min_delay_ms'] = min(self.stats['min_delay_ms'], delay_ms)
                    self.stats['max_delay_ms'] = max(self.stats['max_delay_ms'], delay_ms)
            else:
                # Message still in transit
                remaining_messages.append(net_msg)
        
        self.in_transit = remaining_messages
        
        # Update average delay
        if self.stats['total_delivered'] > 0:
            total_delay = sum(
                (msg.deliver_time - msg.send_time).total_seconds() * 1000
                for msg in self.delivered
            )
            self.stats['avg_delay_ms'] = total_delay / self.stats['total_delivered']
        
        return delivered_count
    
    def get_statistics(self) -> Dict:
        """Get network statistics."""
        return {
            **self.stats,
            'in_transit': len(self.in_transit),
        }
    
    def clear(self) -> None:
        """Clear all messages and reset statistics."""
        self.in_transit.clear()
        self.delivered.clear()
        self.stats = {
            'total_sent': 0,
            'total_delivered': 0,
            'total_dropped': 0,
            'min_delay_ms': float('inf'),
            'max_delay_ms': 0,
            'avg_delay_ms': 0,
        }
