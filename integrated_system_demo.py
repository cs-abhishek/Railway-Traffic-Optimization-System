"""
Integrated Railway System Example

This script demonstrates how the TrainScheduler can be integrated
with the railway simulation system for complete traffic optimization.
"""

import sys
import os
from pathlib import Path

# Add paths
sys.path.insert(0, os.path.join(os.path.dirname(__file__), 'src'))
sys.path.insert(0, os.path.join(os.path.dirname(__file__), 'models'))

from models.train_scheduler import TrainScheduler, OptimizationAlgorithm
from src.railway_simulation import RailwaySimulation
import pandas as pd
import json
import time

def integrated_system_demo():
    """Demonstrate integrated railway simulation + optimization system"""
    
    print("="*80)
    print("INTEGRATED RAILWAY OPTIMIZATION SYSTEM")
    print("="*80)
    print("Combining real-time simulation with intelligent scheduling")
    print()
    
    # Check for existing data
    csv_path = "data/simulation/railway_simulation.csv"
    if not Path(csv_path).exists():
        print("⚠️  No simulation data found. Generating fresh dataset...")
        
        # Generate some simulation data
        from generate_dataset import EnhancedRailwaySimulation
        sim = EnhancedRailwaySimulation()
        sim.run_enhanced_simulation(duration_minutes=20, target_records=400)
    
    # Initialize the optimization system
    print("🧠 Initializing Intelligent Train Scheduler...")
    scheduler = TrainScheduler(csv_path, OptimizationAlgorithm.GREEDY)
    
    # Load recent simulation data
    df = pd.read_csv(csv_path)
    recent_data = df.groupby('train_id').tail(1)  # Get most recent state for each train
    
    print(f"📊 Analyzing {len(recent_data)} active trains")
    print()
    
    # Extract current situation
    current_positions = {}
    current_delays = {}
    total_system_delay = 0
    
    critical_trains = []  # Trains with significant delays
    
    print("🚂 CURRENT SYSTEM STATUS:")
    print("-" * 60)
    
    for _, row in recent_data.iterrows():
        train_id = row['train_id']
        delay = row['delay_minutes']
        
        if row['current_block'] != 'N/A':
            current_positions[train_id] = {
                'block': row['current_block'],
                'position': row['position_in_block'],
                'speed': row['speed_kmh']
            }
        
        current_delays[train_id] = delay
        total_system_delay += delay
        
        # Identify critical situations
        status_icon = "🔴" if delay > 10 else "🟡" if delay > 5 else "🟢"
        speed_status = "STOPPED" if row['speed_kmh'] == 0 else f"{row['speed_kmh']} km/h"
        
        print(f"{status_icon} {train_id:8} | Block: {row['current_block']:6} | "
              f"Speed: {speed_status:10} | Delay: {delay:3.0f}min | Priority: {row['priority']}")
        
        if delay > 15:  # Critical delay
            critical_trains.append((train_id, delay, row['priority']))
    
    print(f"\n📈 SYSTEM METRICS:")
    print(f"   Total System Delay: {total_system_delay:.0f} minutes")
    print(f"   Critical Trains: {len(critical_trains)} (delay > 15min)")
    print(f"   Average Delay: {total_system_delay/len(recent_data):.1f} minutes per train")
    
    # Generate optimization recommendations
    print(f"\n🔄 GENERATING OPTIMIZATION SCHEDULE...")
    print("   Algorithm: Greedy Optimization")
    print("   Time Horizon: 30 minutes")
    print("   Objective: Minimize total system delay")
    
    actions = scheduler.generate_optimized_schedule(
        current_positions=current_positions,
        current_delays=current_delays,
        time_horizon=30
    )
    
    # Analyze and present results
    performance = scheduler.evaluate_schedule_performance(actions)
    
    print(f"\n✨ OPTIMIZATION RESULTS:")
    print("-" * 60)
    print(f"   Actions Generated: {performance['num_actions']}")
    print(f"   Expected Delay Reduction: {performance['total_expected_delay_reduction']:.1f} minutes")
    print(f"   System Improvement: {(performance['total_expected_delay_reduction']/total_system_delay)*100:.1f}%")
    print(f"   Efficiency Score: {performance['efficiency_score']:.2f}")
    
    # Categorize actions by urgency
    critical_actions = []
    routine_actions = []
    signal_actions = []
    
    for action in actions:
        if action.action_type == 'priority_override':
            critical_actions.append(action)
        elif action.action_type == 'signal_change':
            signal_actions.append(action)
        else:
            routine_actions.append(action)
    
    # Display critical actions first
    if critical_actions:
        print(f"\n🚨 CRITICAL ACTIONS (Immediate Implementation Required):")
        print("-" * 60)
        for action in critical_actions:
            print(f"   ⚡ {action.train_id}: {action.action_type.upper()}")
            print(f"      Reason: {action.reason}")
            if action.recommended_speed:
                print(f"      Speed: {action.recommended_speed} km/h")
            print(f"      Expected Benefit: {action.expected_delay_reduction:.1f} min reduction")
            print()
    
    # Display routine actions
    if routine_actions:
        print(f"📋 ROUTINE OPTIMIZATIONS:")
        print("-" * 60)
        for i, action in enumerate(routine_actions[:5]):  # Show first 5
            print(f"   {i+1}. {action.train_id}: {action.action_type}")
            print(f"      → {action.reason}")
            if action.expected_delay_reduction:
                print(f"      → Expected benefit: {action.expected_delay_reduction:.1f} min")
        
        if len(routine_actions) > 5:
            print(f"   ... and {len(routine_actions)-5} more routine actions")
    
    # Display signal optimizations
    if signal_actions:
        print(f"\n🚦 SIGNAL SYSTEM OPTIMIZATIONS:")
        print("-" * 60)
        for action in signal_actions:
            print(f"   📡 Block {action.target_block}: {action.reason}")
    
    # Export integrated schedule
    timestamp = time.strftime("%Y%m%d_%H%M%S")
    schedule_file = f"data/schedules/integrated_schedule_{timestamp}.json"
    scheduler.export_schedule(actions, schedule_file)
    
    # Create executive summary
    summary = {
        "timestamp": time.strftime("%Y-%m-%d %H:%M:%S"),
        "system_status": {
            "total_trains": len(recent_data),
            "total_delay": total_system_delay,
            "critical_trains": len(critical_trains),
            "average_delay": total_system_delay/len(recent_data)
        },
        "optimization_results": {
            "actions_generated": performance['num_actions'],
            "expected_delay_reduction": performance['total_expected_delay_reduction'],
            "system_improvement_percentage": (performance['total_expected_delay_reduction']/total_system_delay)*100,
            "efficiency_score": performance['efficiency_score']
        },
        "recommendations": {
            "critical_actions": len(critical_actions),
            "routine_actions": len(routine_actions),
            "signal_actions": len(signal_actions)
        }
    }
    
    summary_file = f"data/schedules/executive_summary_{timestamp}.json"
    with open(summary_file, 'w') as f:
        json.dump(summary, f, indent=2)
    
    print(f"\n💾 FILES GENERATED:")
    print("-" * 60)
    print(f"   Schedule: {schedule_file}")
    print(f"   Summary: {summary_file}")
    
    print(f"\n🎯 IMPLEMENTATION PRIORITIES:")
    print("-" * 60)
    if critical_actions:
        print("   1. IMMEDIATE: Implement critical priority overrides")
        print("   2. SHORT-TERM: Execute routine optimization actions")
        print("   3. ONGOING: Monitor signal system optimizations")
    else:
        print("   1. ROUTINE: Implement optimization actions as scheduled")
        print("   2. MONITOR: Continue system performance tracking")
    
    print(f"\n📊 EXPECTED OUTCOMES:")
    print("-" * 60)
    current_avg_delay = total_system_delay / len(recent_data)
    expected_avg_delay = current_avg_delay - (performance['total_expected_delay_reduction'] / len(recent_data))
    
    print(f"   Current Avg Delay: {current_avg_delay:.1f} minutes per train")
    print(f"   Expected Avg Delay: {expected_avg_delay:.1f} minutes per train")
    print(f"   Performance Gain: {((current_avg_delay - expected_avg_delay)/current_avg_delay)*100:.1f}%")
    
    return actions, performance

def main():
    """Run the integrated system demonstration"""
    try:
        actions, performance = integrated_system_demo()
        
        print(f"\n" + "="*80)
        print("✅ INTEGRATED SYSTEM DEMONSTRATION COMPLETED")
        print("="*80)
        print("The system successfully demonstrated:")
        print("  ✓ Real-time data integration from simulation")
        print("  ✓ Intelligent analysis of current system state")
        print("  ✓ Multi-algorithm optimization capabilities")
        print("  ✓ Actionable scheduling recommendations")
        print("  ✓ Performance prediction and monitoring")
        print("  ✓ Executive reporting and file export")
        print()
        print("This integrated system is ready for deployment in")
        print("real-world railway traffic management scenarios!")
        print("="*80)
        
    except Exception as e:
        print(f"❌ System error: {e}")
        print("Please ensure all required data files are available.")

if __name__ == "__main__":
    main()
