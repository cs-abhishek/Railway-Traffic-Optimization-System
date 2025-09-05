"""
Railway Simulation Demo

This script demonstrates how to use the railway simulation system
with different scenarios and configurations.
"""

import sys
import os
from pathlib import Path

# Add src directory to path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), 'src'))

from src.railway_simulation import RailwaySimulation, Train, TrainPriority

def demo_basic_simulation():
    """Demonstrate basic simulation functionality"""
    print("="*60)
    print("RAILWAY SIMULATION DEMO")
    print("="*60)
    
    # Create simulation instance
    simulation = RailwaySimulation()
    simulation.time_acceleration = 5  # Speed up for demo
    
    print(f"Network initialized with {len(simulation.track_blocks)} track blocks")
    print(f"Simulation initialized with {len(simulation.trains)} trains")
    
    # Show initial train positions
    print("\nInitial train positions:")
    for train_id, train in simulation.trains.items():
        print(f"  {train_id}: {train.current_block} ({train.priority.value} priority)")
    
    print("\nRunning 30-minute simulation...")
    
    try:
        # Run short simulation
        simulation.run_simulation(duration_minutes=30)
        
        # Show results
        summary = simulation.get_simulation_summary()
        print(f"\nSimulation completed!")
        print(f"Total delays: {summary['total_delays_minutes']} minutes")
        print(f"Average delay per train: {summary['average_delay_per_train']:.2f} minutes")
        print(f"Results saved to: {summary['output_file']}")
        
    except Exception as e:
        print(f"Demo simulation failed: {str(e)}")

def demo_custom_scenario():
    """Demonstrate custom simulation scenario"""
    print("\n" + "="*60)
    print("CUSTOM SCENARIO DEMO")
    print("="*60)
    
    # Create simulation with custom settings
    simulation = RailwaySimulation()
    simulation.time_acceleration = 10
    simulation.delay_probability = 0.1  # Higher delay probability
    
    # Modify some train priorities for testing
    if "PASS101" in simulation.trains:
        simulation.trains["PASS101"].priority = TrainPriority.HIGH
        print("Upgraded PASS101 to high priority")
    
    print("Running high-delay scenario (20 minutes)...")
    
    try:
        simulation.run_simulation(duration_minutes=20)
        
        # Show delay analysis
        total_delays = sum(train.total_delay for train in simulation.trains.values())
        print(f"\nHigh-delay scenario results:")
        print(f"Total system delays: {total_delays} minutes")
        
        # Show individual train delays
        print("\nIndividual train delays:")
        for train_id, train in simulation.trains.items():
            if train.total_delay > 0:
                print(f"  {train_id}: {train.total_delay} min ({train.last_delay_reason})")
        
    except Exception as e:
        print(f"Custom scenario failed: {str(e)}")

def show_network_status(simulation):
    """Display current network status"""
    print("\nCurrent Network Status:")
    print("-" * 40)
    
    for block_id, block in simulation.track_blocks.items():
        status = "OCCUPIED" if block.is_occupied else "FREE"
        occupant = f"by {block.occupying_train}" if block.occupying_train else ""
        signal = block.signal_state.value.upper()
        
        print(f"{block_id:8} | {status:8} {occupant:12} | Signal: {signal}")

def main():
    """Main demo function"""
    print("Railway Traffic Optimization System - Simulation Demo")
    print("This demo shows the basic functionality of the railway simulation.")
    
    try:
        # Run basic demo
        demo_basic_simulation()
        
        # Run custom scenario demo
        demo_custom_scenario()
        
        print("\n" + "="*60)
        print("DEMO COMPLETED")
        print("="*60)
        print("Check the following files for detailed results:")
        print("  - data/simulation/railway_simulation.csv (simulation data)")
        print("  - logs/ (application logs)")
        print("\nTo run full analysis:")
        print("  python run_simulation.py --analyze")
        
    except KeyboardInterrupt:
        print("\nDemo interrupted by user")
    except Exception as e:
        print(f"\nDemo failed with error: {str(e)}")

if __name__ == "__main__":
    main()
