"""
Simple test runner for blockchain tests.
Adds the market_sim directory to sys.path to enable imports.
"""
import sys
from pathlib import Path

# Add market_sim directory to path
market_sim_dir = Path(__file__).parent
sys.path.insert(0, str(market_sim_dir))

# Now run pytest
import pytest

if __name__ == "__main__":
    # Run tests
    exit_code = pytest.main([
        "tests/blockchain/",
        "-v",
        "--tb=short"
    ])
    sys.exit(exit_code)
