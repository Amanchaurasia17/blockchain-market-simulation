# Investment

Code related to the investment section of the website.

See [market_sim](market_sim/README.md) for more details on the market simulation framework.

## Project Overview

This repository contains:
- **Market Simulation Framework**: Comprehensive trading simulation engine
- **Blockchain Consensus Implementation**: Byzantine Broadcast and Streamlet protocols
- **Database Operations**: Stock data management and analysis
- **Trading Strategies**: Traditional and ML-based trading strategies

## Quick Start

### Database Operations
```bash
python3 test_db_operations.py
```

### Blockchain Consensus Demo
```bash
cd market_sim
python demo_consensus.py
```

### Run Tests
```bash
cd market_sim
pytest tests/blockchain/ -v
pytest tests/integration/ -v
```

## Market Dynamics and Trading Simulation

Implements a framework for simulating, analyzing, and learning about financial markets, trading strategies, and blockchain integration.

Currently v0.

## Recent Updates (January 2026)

### ✨ New: Blockchain Consensus Module

Implemented distributed consensus mechanisms based on "Foundations of Distributed Consensus and Blockchains" by Elaine Shi:

- **Byzantine Broadcast (Dolev-Strong Protocol)**: Achieves consensus with f < n Byzantine faults
- **Streamlet Blockchain Protocol**: Leader-based consensus with finalization guarantees
- **Transaction Management**: Cryptographic signing and validation
- **Network Simulation**: Synchronous and asynchronous network models
- **Comprehensive Testing**: 15+ test cases validating consensus properties

See [market_sim/blockchain/README.md](market_sim/blockchain/README.md) for detailed documentation.

## License

This project is licensed under the MIT License - see the [LICENSE](LICENSE) file for details.

The MIT License was chosen to:
- Encourage wide adoption and collaboration
- Allow commercial and academic use
- Keep compliance simple
- Protect contributors from liability
- Maintain compatibility with most open-source projects

## Notes

Project log reinitialized on 2025-01-19.
