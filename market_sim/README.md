# Market Dynamics and Trading Simulation Framework

Implements a framework for simulating, analyzing, and learning about financial markets, trading strategies, and blockchain integration.

Currently v0.

## Project Structure

```
market_sim/
├── core/                      # Core functionality and base classes
│   ├── data/                 # Data management and storage
│   ├── models/              # Core market models and entities
│   └── utils/               # Utility functions and helpers
│
├── market/                   # Market simulation components
│   ├── exchange/            # Exchange mechanisms and matching engines
│   ├── agents/              # Trading agents and strategies
│   ├── mechanisms/          # Trading mechanisms (options, warrants, etc.)
│   └── dynamics/            # Market dynamics and price formation
│
├── strategies/               # Trading strategies implementation
│   ├── traditional/         # Classical trading strategies
│   ├── hft/                 # High-frequency trading strategies
│   └── ml/                  # Machine learning based strategies
│
├── simulation/              # Simulation framework
│   ├── engine/             # Simulation engine and time management
│   ├── scenarios/          # Pre-defined simulation scenarios
│   └── results/            # Results analysis and visualization
│
├── blockchain/              # Blockchain integration
│   ├── ethereum/           # Ethereum specific implementations
│   ├── consensus/          # Consensus mechanisms
│   └── contracts/          # Smart contracts
│
├── analysis/                # Analysis tools and utilities
│   ├── metrics/            # Performance and risk metrics
│   ├── visualization/      # Data visualization tools
│   └── reports/            # Report generation
│
├── api/                     # API interfaces
│   ├── rest/               # REST API
│   └── websocket/          # WebSocket API
│
├── ui/                      # User interfaces
│   ├── web/                # Web interface
│   ├── cli/                # Command-line interface
│   └── desktop/            # Desktop application
│
└── tests/                   # Test suite
    ├── unit/               # Unit tests
    ├── integration/        # Integration tests
    └── performance/        # Performance tests
```

## Features

### Market Simulation
- Real-time market simulation with configurable parameters
- Multiple asset types and trading mechanisms
- Price formation and order book management
- Trading agent framework with customizable strategies

### Trading Mechanisms
- Stock trading with various order types
- Options and warrants simulation
- Short selling and margin trading
- Custom mechanism creation framework

### High-Frequency Trading
- Ultra-low latency framework
- Order execution optimization
- Market making strategies
- Statistical arbitrage

### Blockchain Integration
- **Byzantine Broadcast Protocol**: Dolev-Strong implementation for Byzantine fault tolerance
- **Streamlet Blockchain**: Leader-based consensus with epoch rotation and finalization
- **Transaction Management**: Cryptographic signing, validation, and pooling
- **Consensus Nodes**: Validator and observer roles with Byzantine behavior simulation
- **Network Simulation**: Synchronous/asynchronous message delivery models
- **Visualization Tools**: Blockchain structure and consensus statistics visualization

**See [blockchain/README.md](blockchain/README.md) for detailed documentation and examples.**

### Learning Environment
- Interactive tutorials and scenarios
- Strategy backtesting framework
- Performance analytics
- Risk management tools

## Getting Started

### Installation

1. Install dependencies:
```bash
pip install -r requirements.txt
```

2. For blockchain consensus testing:
```bash
pip install pytest
```

### Running the Project

#### Blockchain Consensus Demo
```bash
# Run comprehensive consensus demonstration
python demo_consensus.py

# Run simple Byzantine Broadcast test
python simple_test.py
```

#### Test Suite
```bash
# Run all tests
pytest

# Run blockchain consensus tests
pytest tests/blockchain/ -v

# Run integration tests
pytest tests/integration/ -v

# Run with coverage
pytest --cov=market_sim

# Run specific test file
pytest tests/blockchain/test_byzantine_broadcast.py -v
pytest tests/blockchain/test_streamlet.py -v
```

## License

This project is licensed under the MIT License - see the LICENSE file for details.