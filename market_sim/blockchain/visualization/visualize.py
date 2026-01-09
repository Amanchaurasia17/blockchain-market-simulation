"""
Blockchain Visualization Tools

Provides visualization capabilities for blockchain consensus protocols including:
- Block chain structure
- Consensus progress
- Network topology
- Transaction flow
"""

from typing import Dict, List, Optional
import matplotlib.pyplot as plt
import matplotlib.patches as mpatches
from datetime import datetime
import json


class BlockchainVisualizer:
    """
    Visualizer for blockchain structures and consensus progress.
    """
    
    def __init__(self, figsize=(14, 8)):
        """
        Initialize visualizer.
        
        Args:
            figsize: Figure size for plots
        """
        self.figsize = figsize
    
    def visualize_blockchain(self, streamlet_results: Dict, output_file: Optional[str] = None):
        """
        Visualize the blockchain structure with blocks, notarization, and finalization.
        
        Args:
            streamlet_results: Results dictionary from Streamlet.run()
            output_file: Optional file path to save the figure
        """
        blocks = streamlet_results['blocks']
        finalized_chain = streamlet_results['finalized_chain']
        
        fig, axes = plt.subplots(2, 1, figsize=self.figsize)
        
        # Plot 1: Blockchain structure
        ax1 = axes[0]
        self._plot_blockchain_structure(ax1, blocks, finalized_chain)
        
        # Plot 2: Statistics over epochs
        ax2 = axes[1]
        self._plot_consensus_stats(ax2, streamlet_results)
        
        plt.tight_layout()
        
        if output_file:
            plt.savefig(output_file, dpi=300, bbox_inches='tight')
            print(f"Saved visualization to {output_file}")
        
        plt.show()
        return fig
    
    def _plot_blockchain_structure(self, ax, blocks: Dict, finalized_chain: List[str]):
        """Plot the blockchain structure showing blocks and their relationships."""
        # Extract block information
        block_info = []
        for block_hash, block_data in blocks.items():
            if block_data['proposer_id'] == 'genesis':
                continue
            
            block_info.append({
                'epoch': block_data['epoch'],
                'hash': block_hash,
                'notarized': block_data['is_notarized'],
                'finalized': block_data['is_finalized'],
                'num_txs': block_data['num_transactions'],
                'votes': len(block_data['votes'])
            })
        
        # Sort by epoch
        block_info.sort(key=lambda x: x['epoch'])
        
        if not block_info:
            ax.text(0.5, 0.5, 'No blocks to visualize', ha='center', va='center')
            ax.set_title('Blockchain Structure')
            return
        
        # Plot blocks
        epochs = [b['epoch'] for b in block_info]
        colors = []
        for b in block_info:
            if b['finalized']:
                colors.append('green')
            elif b['notarized']:
                colors.append('blue')
            else:
                colors.append('gray')
        
        bars = ax.bar(epochs, [1] * len(epochs), color=colors, alpha=0.7, edgecolor='black')
        
        # Add transaction counts as labels
        for i, b in enumerate(block_info):
            ax.text(b['epoch'], 0.5, f"{b['num_txs']} txs\n{b['votes']} votes",
                   ha='center', va='center', fontsize=8)
        
        # Legend
        finalized_patch = mpatches.Patch(color='green', label='Finalized')
        notarized_patch = mpatches.Patch(color='blue', label='Notarized')
        proposed_patch = mpatches.Patch(color='gray', label='Proposed')
        ax.legend(handles=[finalized_patch, notarized_patch, proposed_patch], loc='upper left')
        
        ax.set_xlabel('Epoch')
        ax.set_ylabel('Block')
        ax.set_title('Blockchain Structure')
        ax.set_ylim(0, 1.2)
        ax.set_yticks([])
    
    def _plot_consensus_stats(self, ax, results: Dict):
        """Plot consensus statistics over time."""
        stats = results['stats']
        
        # Create bar chart of statistics
        categories = ['Proposed', 'Notarized', 'Finalized', 'Transactions']
        values = [
            stats['total_blocks_proposed'],
            stats['total_blocks_notarized'],
            stats['total_blocks_finalized'] - 1,  # Exclude genesis
            stats['total_transactions']
        ]
        
        bars = ax.bar(categories, values, color=['gray', 'blue', 'green', 'orange'], alpha=0.7)
        
        # Add value labels on bars
        for bar in bars:
            height = bar.get_height()
            ax.text(bar.get_x() + bar.get_width()/2., height,
                   f'{int(height)}',
                   ha='center', va='bottom', fontsize=10, fontweight='bold')
        
        ax.set_ylabel('Count')
        ax.set_title('Consensus Statistics')
        ax.grid(axis='y', alpha=0.3)
    
    def visualize_byzantine_broadcast(self, decisions: Dict, stats: Dict, 
                                     output_file: Optional[str] = None):
        """
        Visualize Byzantine Broadcast results.
        
        Args:
            decisions: Dict of node_id -> decided value
            stats: Statistics dictionary
            output_file: Optional file path to save figure
        """
        fig, axes = plt.subplots(1, 2, figsize=self.figsize)
        
        # Plot 1: Node decisions
        ax1 = axes[0]
        self._plot_node_decisions(ax1, decisions, stats)
        
        # Plot 2: Message complexity
        ax2 = axes[1]
        self._plot_message_stats(ax2, stats)
        
        plt.tight_layout()
        
        if output_file:
            plt.savefig(output_file, dpi=300, bbox_inches='tight')
            print(f"Saved visualization to {output_file}")
        
        plt.show()
        return fig
    
    def _plot_node_decisions(self, ax, decisions: Dict, stats: Dict):
        """Plot node decisions in Byzantine Broadcast."""
        byzantine_nodes = set(stats.get('byzantine_nodes', []))
        
        honest_nodes = []
        honest_decisions = []
        byzantine_node_list = []
        byzantine_decisions = []
        
        for node_id, decision in decisions.items():
            if node_id in byzantine_nodes:
                byzantine_node_list.append(node_id)
                byzantine_decisions.append(decision if decision else "None")
            else:
                honest_nodes.append(node_id)
                honest_decisions.append(decision if decision else "None")
        
        # Plot decisions
        all_nodes = honest_nodes + byzantine_node_list
        all_decisions = honest_decisions + byzantine_decisions
        colors = ['green'] * len(honest_nodes) + ['red'] * len(byzantine_node_list)
        
        y_pos = range(len(all_nodes))
        
        # Create horizontal bar chart
        bars = ax.barh(y_pos, [1] * len(all_nodes), color=colors, alpha=0.7)
        
        # Add decision labels
        for i, (node, decision) in enumerate(zip(all_nodes, all_decisions)):
            ax.text(0.5, i, f"{decision}", ha='center', va='center', fontsize=9)
        
        ax.set_yticks(y_pos)
        ax.set_yticklabels(all_nodes, fontsize=8)
        ax.set_xlabel('Decision')
        ax.set_title('Node Decisions in Byzantine Broadcast')
        ax.set_xlim(0, 1)
        ax.set_xticks([])
        
        # Legend
        honest_patch = mpatches.Patch(color='green', label='Honest')
        byzantine_patch = mpatches.Patch(color='red', label='Byzantine')
        ax.legend(handles=[honest_patch, byzantine_patch], loc='lower right')
    
    def _plot_message_stats(self, ax, stats: Dict):
        """Plot message statistics for Byzantine Broadcast."""
        messages_per_round = stats.get('messages_per_round', [])
        
        if not messages_per_round:
            ax.text(0.5, 0.5, 'No message data', ha='center', va='center')
            return
        
        rounds = list(range(1, len(messages_per_round) + 1))
        bars = ax.bar(rounds, messages_per_round, color='steelblue', alpha=0.7)
        
        # Add value labels
        for bar in bars:
            height = bar.get_height()
            ax.text(bar.get_x() + bar.get_width()/2., height,
                   f'{int(height)}',
                   ha='center', va='bottom', fontsize=9)
        
        ax.set_xlabel('Round')
        ax.set_ylabel('Number of Messages')
        ax.set_title(f'Message Complexity per Round\n(Total: {stats["total_messages"]} messages)')
        ax.grid(axis='y', alpha=0.3)


def create_consensus_report(streamlet_results: Dict, output_file: str = "consensus_report.txt"):
    """
    Create a text report of consensus results.
    
    Args:
        streamlet_results: Results from Streamlet.run()
        output_file: Output file path
    """
    with open(output_file, 'w') as f:
        f.write("="*70 + "\n")
        f.write("BLOCKCHAIN CONSENSUS REPORT\n")
        f.write("="*70 + "\n\n")
        
        f.write(f"Protocol: {streamlet_results['protocol']}\n")
        f.write(f"Validators: {streamlet_results['num_validators']}\n")
        f.write(f"Genesis Hash: {streamlet_results['genesis_hash'][:16]}...\n\n")
        
        stats = streamlet_results['stats']
        f.write("STATISTICS\n")
        f.write("-"*70 + "\n")
        f.write(f"Epochs Completed: {stats['epochs_completed']}\n")
        f.write(f"Blocks Proposed: {stats['total_blocks_proposed']}\n")
        f.write(f"Blocks Notarized: {stats['total_blocks_notarized']}\n")
        f.write(f"Blocks Finalized: {stats['total_blocks_finalized']}\n")
        f.write(f"Total Transactions: {stats['total_transactions']}\n")
        f.write(f"Longest Chain Length: {streamlet_results['longest_chain_length']}\n\n")
        
        f.write("FINALIZED CHAIN\n")
        f.write("-"*70 + "\n")
        for i, block_hash in enumerate(streamlet_results['finalized_chain']):
            block = streamlet_results['blocks'][block_hash]
            f.write(f"{i}. Epoch {block['epoch']}: {block_hash[:16]}... ")
            f.write(f"({block['num_transactions']} txs)\n")
        
        f.write("\n" + "="*70 + "\n")
    
    print(f"Report saved to {output_file}")


# Example usage functions
def demo_streamlet_visualization():
    """Demo function showing how to use the visualizer."""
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
    
    # Run Streamlet
    network = SynchronousNetwork()
    streamlet = Streamlet(nodes=validators, network=network)
    results = streamlet.run(num_epochs=15, transaction_rate=4)
    
    # Visualize
    visualizer = BlockchainVisualizer()
    visualizer.visualize_blockchain(results, "blockchain_structure.png")
    create_consensus_report(results, "consensus_report.txt")
    
    print("\nVisualization complete!")
    return results


if __name__ == '__main__':
    demo_streamlet_visualization()
