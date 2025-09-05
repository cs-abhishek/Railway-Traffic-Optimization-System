"""
TrainScheduler Real-Time Integration Example

This script demonstrates how to use the TrainScheduler class with real-time
train positions and delays to generate optimized scheduling decisions.
"""

import sys
import os
from pathlib import Path

# Add src and models directories to path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), 'src'))
sys.path.insert(0, os.path.join(os.path.dirname(__file__), 'models'))

from models.train_scheduler import TrainScheduler, OptimizationAlgorithm
import pandas as pd
import json

def simulate_real_time_scenario():
    """Simulate a real-time scheduling scenario"""
    
    print("="*80)
    print("REAL-TIME TRAIN SCHEDULING SCENARIO")
    print("="*80)
    
    # Check if simulation data exists
    csv_path = "data/simulation/railway_simulation.csv"
    if not Path(csv_path).exists():
        print(f"❌ Railway simulation data not found: {csv_path}")
        print("Please run 'python generate_dataset.py' first to create simulation data.")
        return
    
    # Initialize scheduler
    print("🚂 Initializing TrainScheduler with Greedy Algorithm...")
    scheduler = TrainScheduler(csv_path, OptimizationAlgorithm.GREEDY)
    
    # Simulate real-time train positions and delays
    print("\n📍 Current Real-Time Situation:")
    print("-" * 50)
    
    # Mock real-time data (in practice, this would come from sensors/GPS)
    current_positions = {
        'EXP001': {'block': 'A1', 'position': 0.8, 'speed': 0},      # Stopped at station
        'EXP002': {'block': 'J1_B', 'position': 0.2, 'speed': 40},   # Approaching junction slowly
        'PASS101': {'block': 'B2', 'position': 0.6, 'speed': 80},    # Normal operation
        'PASS102': {'block': 'J2_D', 'position': 0.1, 'speed': 0},   # Stopped at major junction
        'FRT501': {'block': 'YARD', 'position': 0.9, 'speed': 20},   # Leaving yard slowly
        'FRT502': {'block': 'E_F', 'position': 0.4, 'speed': 60},    # Normal freight operation
    }
    
    current_delays = {
        'EXP001': 15,   # 15 minutes late - high priority
        'EXP002': 8,    # 8 minutes late
        'PASS101': 2,   # Minor delay
        'PASS102': 25,  # Major delay at junction
        'FRT501': 0,    # On time
        'FRT502': 12,   # Moderate delay
    }
    
    # Display current situation
    for train_id, position in current_positions.items():
        delay = current_delays.get(train_id, 0)
        status = "🔴 DELAYED" if delay > 5 else "🟢 ON TIME"
        print(f"  {train_id}: Block {position['block']}, Speed {position['speed']} km/h, "
              f"Delay {delay}min {status}")
    
    total_system_delay = sum(current_delays.values())
    print(f"\n📊 Total System Delay: {total_system_delay} minutes")
    
    # Generate optimized schedule
    print("\n🔄 Generating Optimized Schedule...")
    actions = scheduler.generate_optimized_schedule(
        current_positions=current_positions,
        current_delays=current_delays,
        time_horizon=20  # 20-minute planning horizon
    )
    
    # Display recommended actions
    print(f"\n📋 Generated {len(actions)} Optimization Actions:")
    print("-" * 80)
    
    priority_actions = []
    regular_actions = []
    signal_actions = []
    
    for action in actions:
        if action.action_type == 'priority_override':
            priority_actions.append(action)
        elif action.action_type == 'signal_change':
            signal_actions.append(action)
        else:
            regular_actions.append(action)
    
    # Show priority actions first
    if priority_actions:
        print("🚨 HIGH PRIORITY ACTIONS:")
        for action in priority_actions:
            print(f"  ⭐ {action.train_id}: {action.action_type.upper()}")
            print(f"     Speed: {action.recommended_speed} km/h")
            print(f"     Reason: {action.reason}")
            print(f"     Expected delay reduction: {action.expected_delay_reduction:.1f} min")
            print()
    
    # Show regular train actions
    if regular_actions:
        print("🚂 TRAIN MOVEMENT ACTIONS:")
        for action in regular_actions:
            print(f"  🔄 {action.train_id}: {action.action_type.upper()}")
            if action.recommended_speed:
                print(f"     Recommended speed: {action.recommended_speed} km/h")
            if action.hold_duration:
                print(f"     Hold duration: {action.hold_duration} minutes")
            if action.target_block:
                print(f"     Target block: {action.target_block}")
            print(f"     Reason: {action.reason}")
            if action.expected_delay_reduction:
                print(f"     Expected delay reduction: {action.expected_delay_reduction:.1f} min")
            print()
    
    # Show signal actions
    if signal_actions:
        print("🚦 SIGNAL SYSTEM ACTIONS:")
        for action in signal_actions:
            print(f"  📡 Block {action.target_block}: {action.action_type}")
            print(f"     Reason: {action.reason}")
            if action.expected_delay_reduction:
                print(f"     Expected delay reduction: {action.expected_delay_reduction:.1f} min")
            print()
    
    # Evaluate schedule performance
    performance = scheduler.evaluate_schedule_performance(actions)
    
    print("📈 SCHEDULE PERFORMANCE ANALYSIS:")
    print("-" * 50)
    print(f"  Total expected delay reduction: {performance['total_expected_delay_reduction']:.1f} minutes")
    print(f"  Number of actions: {performance['num_actions']}")
    print(f"  Efficiency score: {performance['efficiency_score']:.2f}")
    print(f"  Action breakdown:")
    print(f"    - Proceed actions: {performance['proceed_actions']}")
    print(f"    - Hold actions: {performance['hold_actions']}")
    print(f"    - Priority overrides: {performance['priority_overrides']}")
    print(f"    - Signal changes: {performance['signal_changes']}")
    
    # Calculate potential improvement
    potential_improvement = (performance['total_expected_delay_reduction'] / total_system_delay) * 100
    print(f"\n💡 Potential system improvement: {potential_improvement:.1f}%")
    
    # Export the schedule
    scheduler.export_schedule(actions, "data/schedules/realtime_schedule.json")
    print(f"\n💾 Schedule exported to: data/schedules/realtime_schedule.json")
    
    return actions, performance

def compare_optimization_algorithms():
    """Compare different optimization algorithms"""
    
    print("\n" + "="*80)
    print("ALGORITHM COMPARISON")
    print("="*80)
    
    csv_path = "data/simulation/railway_simulation.csv"
    
    # Mock scenario data
    positions = {
        'EXP001': {'block': 'A1', 'position': 0.5, 'speed': 0},
        'EXP002': {'block': 'J2_D', 'position': 0.3, 'speed': 20},
        'PASS101': {'block': 'B2', 'position': 0.7, 'speed': 60},
        'FRT501': {'block': 'YARD', 'position': 0.1, 'speed': 30},
    }
    
    delays = {
        'EXP001': 20,   # Significant delay
        'EXP002': 15,   # Moderate delay  
        'PASS101': 5,   # Minor delay
        'FRT501': 0,    # On time
    }
    
    algorithms = [
        (OptimizationAlgorithm.GREEDY, "Greedy Algorithm"),
        (OptimizationAlgorithm.PARTICLE_SWARM, "Particle Swarm Optimization")
    ]
    
    results = {}
    
    for algorithm, name in algorithms:
        print(f"\n🔄 Testing {name}...")
        
        scheduler = TrainScheduler(csv_path, algorithm)
        actions = scheduler.generate_optimized_schedule(
            current_positions=positions,
            current_delays=delays,
            time_horizon=15
        )
        
        performance = scheduler.evaluate_schedule_performance(actions)
        results[name] = performance
        
        print(f"  Actions generated: {performance['num_actions']}")
        print(f"  Expected delay reduction: {performance['total_expected_delay_reduction']:.1f} min")
        print(f"  Efficiency score: {performance['efficiency_score']:.2f}")
    
    # Compare results
    print(f"\n📊 ALGORITHM COMPARISON RESULTS:")
    print("-" * 50)
    
    best_algorithm = max(results.keys(), 
                        key=lambda x: results[x]['total_expected_delay_reduction'])
    
    for name, perf in results.items():
        status = " ⭐ BEST" if name == best_algorithm else ""
        print(f"  {name}:{status}")
        print(f"    Delay reduction: {perf['total_expected_delay_reduction']:.1f} min")
        print(f"    Actions: {perf['num_actions']}")
        print(f"    Efficiency: {perf['efficiency_score']:.2f}")
        print()

def main():
    """Main demonstration function"""
    try:
        # Run real-time scenario
        actions, performance = simulate_real_time_scenario()
        
        # Compare algorithms
        compare_optimization_algorithms()
        
        print("\n" + "="*80)
        print("✅ TRAIN SCHEDULER DEMONSTRATION COMPLETED")
        print("="*80)
        print("Key Features Demonstrated:")
        print("  ✓ Real-time position and delay integration")
        print("  ✓ Multiple optimization algorithms (Greedy & PSO)")
        print("  ✓ Priority-based decision making")
        print("  ✓ Junction conflict resolution")
        print("  ✓ Signal system optimization")
        print("  ✓ Performance evaluation and comparison")
        print("  ✓ Schedule export functionality")
        print("\nGenerated files:")
        print("  - data/schedules/realtime_schedule.json")
        print("  - Additional algorithm-specific schedules")
        print("="*80)
        
    except Exception as e:
        print(f"❌ Error during demonstration: {e}")
        print("Please ensure the railway simulation data exists.")
        print("Run 'python generate_dataset.py' to create the required data.")

if __name__ == "__main__":
    main()
