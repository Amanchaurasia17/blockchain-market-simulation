# Blockchain Integration for Market Simulation

This module implements distributed consensus mechanisms for the trading simulation framework, based on concepts from **"Foundations of Distributed Consensus and Blockchains"** by Elaine Shi.

## Overview

The blockchain integration layer ensures that all trading operations are ordered consistently across distributed nodes, even in the presence of Byzantine (malicious) faults. This is critical for:

- **Consistency**: All honest nodes agree on the order of trades
- **Liveness**: New trades are eventually added to the blockchain
- **Byzantine Fault Tolerance**: System operates correctly even with malicious nodes

## Architecture

```
blockchain/
├── core/                     # Core blockchain components
│   ├── transaction.py       # Transaction management and pooling
│   └── node.py              # Consensus node implementation
│
├── consensus/               # Consensus protocols
│   ├── byzantine_broadcast.py  # Dolev-Strong Protocol
│   └── streamlet.py          # Streamlet blockchain protocol
│
├── network/                 # Network simulation
│   └── network_sim.py       # Synchronous/Asynchronous network
│
└── visualization/           # Visualization tools
    └── visualize.py         # Blockchain visualization
```

## Implemented Protocols

### 1. Byzantine Broadcast (Dolev-Strong Protocol)

**Reference**: Chapter 3 of "Foundations of Distributed Consensus and Blockchains"

The Dolev-Strong protocol achieves Byzantine Broadcast even when up to f < n corrupt nodes exist.

**Key Properties**:
- **Consistency**: All honest nodes output the same value
- **Validity**: If the sender is honest, all honest nodes output the sender's value  
- **Termination**: All honest nodes eventually output a value

**Implementation**: [byzantine_broadcast.py](blockchain/consensus/byzantine_broadcast.py)

**Example Usage**:
```python
from blockchain.core.node import ConsensusNode, NodeRole
from blockchain.consensus.byzantine_broadcast import ByzantineBroadcast
from blockchain.network.network_sim import SynchronousNetwork

# Create nodes
nodes = [ConsensusNode(node_id=f"node_{i}", role=NodeRole.VALIDATOR) for i in range(5)]

# Connect as peers
for node in nodes:
    for other in nodes:
        if node.node_id != other.node_id:
            node.add_peer(other.node_id)

# Run Byzantine Broadcast
network = SynchronousNetwork()
decisions, stats = ByzantineBroadcast.run_dolev_strong(
    nodes=nodes,
    sender_id="node_0",
    sender_value="ATTACK",
    max_byzantine=1,
    network=network
)

print(f"Consensus achieved: {stats['honest_consensus']}")
print(f"Total messages: {stats['total_messages']}")
```

### 2. Streamlet Blockchain Protocol

**Reference**: Chapter 7 of "Foundations of Distributed Consensus and Blockchains"

Streamlet is a simple, elegant blockchain protocol that achieves consensus with:
- **Epochs**: Time is divided into epochs with designated leaders
- **Notarization**: Blocks are voted on by validators (need 2n/3 votes)
- **Finalization**: Three consecutive notarized blocks finalize the chain

**Implementation**: [streamlet.py](blockchain/consensus/streamlet.py)

**Example Usage**:
```python
from blockchain.core.node import ConsensusNode, NodeRole
from blockchain.consensus.streamlet import Streamlet
from blockchain.network.network_sim import SynchronousNetwork

# Create validators
validators = [
    ConsensusNode(node_id=f"validator_{i}", role=NodeRole.VALIDATOR)
    for i in range(5)
]

# Connect peers
for validator in validators:
    for other in validators:
        if validator.node_id != other.node_id:
            validator.add_peer(other.node_id)

# Create and run Streamlet
network = SynchronousNetwork()
streamlet = Streamlet(nodes=validators, network=network)

# Run for 10 epochs with 5 transactions per epoch
results = streamlet.run(num_epochs=10, transaction_rate=5)

print(f"Blocks finalized: {results['stats']['total_blocks_finalized']}")
print(f"Longest chain: {results['longest_chain_length']}")
```

## Transaction Management

Transactions represent atomic operations in the trading system that need to be ordered through consensus.

**Transaction Types**:
- `TRADE`: Execution of a trade
- `ORDER_PLACEMENT`: Placement of a new order
- `ORDER_CANCELLATION`: Cancellation of an existing order
- `SETTLEMENT`: Settlement operation
- `ACCOUNT_UPDATE`: Account balance update

**Example**:
```python
from blockchain.core.transaction import Transaction, TransactionType, TransactionPool
from uuid import uuid4
from core.utils.time_utils import utc_now

# Create a transaction
tx = Transaction(
    id=uuid4(),
    type=TransactionType.TRADE,
    timestamp=utc_now(),
    sender="agent_001",
    data={
        'symbol': 'AAPL',
        'price': '150.50',
        'quantity': '100',
        'buyer_id': 'buyer_1',
        'seller_id': 'seller_1'
    }
)

# Sign the transaction
tx.sign(private_key="my_private_key")

# Add to transaction pool
tx_pool = TransactionPool(max_size=10000)
tx_pool.add_transaction(tx)

# Get pending transactions
pending = tx_pool.get_pending_transactions(limit=10)
```

## Integration with Market Simulation

The blockchain layer can be integrated with the existing market simulation to ensure consistent ordering of trades across distributed nodes.

**Example Integration**:
```python
from blockchain.core.node import ConsensusNode, NodeRole
from blockchain.core.transaction import Transaction, TransactionType
from blockchain.consensus.streamlet import Streamlet
from blockchain.network.network_sim import SynchronousNetwork

# Create validators for the trading network
validators = [
    ConsensusNode(node_id=f"validator_{i}", role=NodeRole.VALIDATOR)
    for i in range(5)
]

# Setup blockchain
network = SynchronousNetwork()
streamlet = Streamlet(nodes=validators, network=network)

# When a trade occurs in the market simulation:
def on_trade_executed(trade):
    # Create transaction from trade
    tx = Transaction.from_trade(trade, sender="market_engine")
    
    # Add to validator's transaction pool
    validators[0].tx_pool.add_transaction(tx)

# Run consensus to order transactions
results = streamlet.run(num_epochs=10)

# Get finalized trades in consensus order
finalized_txs = streamlet.get_finalized_transactions()
```

## Testing

Comprehensive tests are provided to verify the correctness of the consensus protocols.

### Running Tests

```bash
# Run all blockchain tests
pytest tests/blockchain/ -v

# Run specific tests
pytest tests/blockchain/test_byzantine_broadcast.py -v
pytest tests/blockchain/test_streamlet.py -v

# Run integration tests
pytest tests/integration/test_blockchain_integration.py -v
```

### Test Coverage

- **Byzantine Broadcast Tests**: 
  - No Byzantine nodes
  - With Byzantine nodes (f < n)
  - Byzantine sender
  - Message complexity
  - Large networks

- **Streamlet Tests**:
  - Basic consensus
  - Byzantine validators (f < n/3)
  - Finalization rule (3 consecutive blocks)
  - Leader rotation
  - Transaction ordering
  - Voting thresholds

- **Integration Tests**:
  - Blockchain + market simulation
  - Consensus properties (consistency, liveness, safety)

## Visualization

Visualization tools are provided to help understand blockchain consensus execution.

```python
from blockchain.visualization import BlockchainVisualizer, create_consensus_report

# After running Streamlet
results = streamlet.run(num_epochs=15, transaction_rate=4)

# Visualize blockchain structure
visualizer = BlockchainVisualizer()
visualizer.visualize_blockchain(results, output_file="blockchain.png")

# Create text report
create_consensus_report(results, output_file="consensus_report.txt")
```

**Visualizations Include**:
- Block chain structure with notarization/finalization status
- Consensus statistics over epochs
- Node decisions in Byzantine Broadcast
- Message complexity analysis

## Byzantine Fault Tolerance

The implemented protocols tolerate Byzantine faults up to:

- **Byzantine Broadcast (Dolev-Strong)**: f < n (with digital signatures)
- **Streamlet**: f < n/3 

**Byzantine Behavior Simulated**:
- Not sending messages
- Sending different messages to different nodes
- Voting on invalid blocks
- Proposing malicious blocks

## Network Models

Two network models are supported:

### 1. Synchronous Network
- Messages delivered within bounded time (one round)
- All nodes proceed in lockstep rounds
- Used for Byzantine Broadcast and Streamlet

### 2. Asynchronous Network
- Unbounded message delays
- Messages eventually delivered
- No timing assumptions
- (Available for future protocols)

## Performance Characteristics

### Byzantine Broadcast (Dolev-Strong)
- **Rounds**: f + 1 (where f is Byzantine tolerance)
- **Message Complexity**: O(n² × f)
- **Tolerated Faults**: f < n

### Streamlet
- **Block Proposal**: One per epoch (by designated leader)
- **Voting**: Validators vote on proposed blocks
- **Finalization**: After 3 consecutive notarized blocks
- **Tolerated Faults**: f < n/3

## Theoretical Foundation

This implementation is based on the textbook:

**"Foundations of Distributed Consensus and Blockchains"**  
by Elaine Shi  
https://www.distributedconsensus.net/

**Key Chapters Implemented**:
- Chapter 2: Preliminaries (cryptographic primitives)
- Chapter 3: Byzantine Broadcast and Dolev-Strong Protocol  
- Chapter 6: Blockchain and State Machine Replication
- Chapter 7: A Simple Blockchain Protocol (Streamlet)

## Future Extensions

Possible extensions to this implementation:

1. **Additional Consensus Protocols**:
   - PBFT (Practical Byzantine Fault Tolerance)
   - HotStuff
   - Nakamoto Consensus (Proof-of-Work)

2. **Smart Contracts**:
   - Integration with Ethereum
   - Custom contract execution

3. **Advanced Features**:
   - Adaptive corruption (dynamic Byzantine nodes)
   - Partial synchrony model
   - Randomized consensus protocols

4. **Performance Optimization**:
   - Batching transactions
   - Parallel block validation
   - Efficient signature aggregation

## License

This implementation is provided under the MIT License as part of the investment simulation framework.

## References

1. Elaine Shi, "Foundations of Distributed Consensus and Blockchains", 2020
2. D. Dolev and H. R. Strong, "Authenticated Algorithms for Byzantine Agreement", SIAM Journal on Computing, 1983
3. B. Chan and E. Shi, "Streamlet: Textbook Streamlined Blockchains", 2020

## Contact

For questions or contributions related to the blockchain implementation, please refer to the main project README.
