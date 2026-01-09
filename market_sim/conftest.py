import sys
import os

# Add market_sim directory to path for blockchain module
sys.path.insert(0, os.path.abspath(os.path.dirname(__file__)))
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), 'core')))
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), 'simulation')))