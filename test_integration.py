#!/usr/bin/env python3
"""
Railway Traffic Integration Test

Comprehensive test script to verify integration between:
- Streamlit Dashboard (app.py)
- Railway Simulation (railway_simulation.py) 
- TrainScheduler (train_scheduler.py)
- RL Agent (rl_agent.py)

Author: Railway Optimization Team
Date: September 2025
"""

import sys
import os
import pandas as pd
from pathlib import Path
from datetime import datetime
import logging

# Setup logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

def test_imports():
    """Test all required imports for integration"""
    print("\n" + "="*60)
    print("🧪 TESTING IMPORTS")
    print("="*60)
    
    import_tests = [
        ("Streamlit", "import streamlit as st"),
        ("Pandas", "import pandas as pd"),
        ("NumPy", "import numpy as np"),
        ("Plotly", "import plotly.graph_objects as go"),
        ("Railway Simulation", "from src.railway_simulation import RailwaySimulation"),
        ("Train Scheduler", "from models.train_scheduler import TrainScheduler, OptimizationAlgorithm"),
        ("RL Agent", "from models.rl_agent import RailwayRLEnvironment"),
    ]
    
    for name, import_stmt in import_tests:
        try:
            exec(import_stmt)
            print(f"✅ {name}: OK")
        except ImportError as e:
            print(f"❌ {name}: FAILED - {e}")
            return False
    
    return True

def test_data_availability():
    """Test data files and CSV structure"""
    print("\n" + "="*60)
    print("📊 TESTING DATA AVAILABILITY")
    print("="*60)
    
    csv_path = Path("data/simulation/railway_simulation.csv")
    
    if csv_path.exists():
        try:
            df = pd.read_csv(csv_path)
            print(f"✅ CSV file found: {len(df)} records")
            
            # Check required columns
            required_cols = ['train_id', 'current_block', 'speed_kmh', 'delay_minutes', 'priority', 'signal_state']
            missing_cols = [col for col in required_cols if col not in df.columns]
            
            if missing_cols:
                print(f"⚠️  Missing columns: {missing_cols}")
            else:
                print("✅ All required columns present")
                
            # Sample data statistics
            print(f"📈 Data Summary:")
            print(f"   - Unique trains: {df['train_id'].nunique()}")
            print(f"   - Unique blocks: {df['current_block'].nunique()}")
            print(f"   - Avg delay: {df['delay_minutes'].mean():.1f} minutes")
            print(f"   - Max speed: {df['speed_kmh'].max():.0f} km/h")
            
            return True
            
        except Exception as e:
            print(f"❌ Error reading CSV: {e}")
            return False
    else:
        print(f"⚠️  CSV file not found at: {csv_path}")
        print("   This is expected if simulation hasn't run yet.")
        return True  # Not critical for integration test

def test_railway_simulation():
    """Test railway simulation initialization and methods"""
    print("\n" + "="*60)
    print("🚂 TESTING RAILWAY SIMULATION")
    print("="*60)
    
    try:
        from src.railway_simulation import RailwaySimulation, SignalState, TrainPriority
        
        # Test initialization
        sim = RailwaySimulation()
        print("✅ RailwaySimulation initialized")
        
        # Test basic properties
        print(f"   - Track blocks: {len(sim.track_blocks)}")
        print(f"   - Trains: {len(sim.trains)}")
        
        # Test state extraction methods (if available)
        trains_info = {}
        for train_id, train in sim.trains.items():
            trains_info[train_id] = {
                'current_block': train.current_block,
                'speed': train.current_speed,
                'priority': train.priority.value,
                'status': train.status
            }
        
        print(f"✅ Train state extraction: {len(trains_info)} trains")
        
        # Test block information
        blocks_info = {}
        for block_id, block in sim.track_blocks.items():
            blocks_info[block_id] = {
                'occupied': block.is_occupied,
                'signal': block.signal_state.value,
                'max_speed': block.max_speed
            }
        
        print(f"✅ Block state extraction: {len(blocks_info)} blocks")
        
        return True
        
    except Exception as e:
        print(f"❌ Railway Simulation test failed: {e}")
        return False

def test_train_scheduler():
    """Test TrainScheduler integration"""
    print("\n" + "="*60)
    print("🤖 TESTING TRAIN SCHEDULER")
    print("="*60)
    
    try:
        from models.train_scheduler import TrainScheduler, OptimizationAlgorithm
        
        # Create sample CSV for testing
        sample_data = pd.DataFrame({
            'train_id': ['EXP001', 'PASS101', 'FRT501'],
            'current_block': ['A1', 'B2', 'C1'],
            'position_in_block': [0.5, 0.3, 0.7],
            'speed_kmh': [80, 60, 40],
            'delay_minutes': [5, 12, 2],
            'priority': ['high', 'medium', 'low'],
            'signal_state': ['green', 'yellow', 'green'],
            'status': ['active', 'active', 'active'],
            'timestamp': [datetime.now().isoformat()] * 3
        })
        
        temp_csv = "data/temp/test_scheduler.csv"
        os.makedirs(os.path.dirname(temp_csv), exist_ok=True)
        sample_data.to_csv(temp_csv, index=False)
        
        # Initialize scheduler
        scheduler = TrainScheduler(temp_csv, OptimizationAlgorithm.GREEDY)
        print("✅ TrainScheduler initialized")
        
        # Test optimization
        current_positions = {
            'EXP001': {'block': 'A1', 'position': 0.5, 'speed': 80, 'priority': 'high'},
            'PASS101': {'block': 'B2', 'position': 0.3, 'speed': 60, 'priority': 'medium'},
            'FRT501': {'block': 'C1', 'position': 0.7, 'speed': 40, 'priority': 'low'}
        }
        
        current_delays = {'EXP001': 5, 'PASS101': 12, 'FRT501': 2}
        
        actions = scheduler.generate_optimized_schedule(
            current_positions=current_positions,
            current_delays=current_delays,
            time_horizon=30
        )
        
        print(f"✅ Optimization generated: {len(actions)} actions")
        
        # Test performance evaluation
        performance = scheduler.evaluate_schedule_performance(actions)
        print(f"✅ Performance evaluation: {len(performance)} metrics")
        
        # Cleanup
        os.remove(temp_csv)
        
        return True
        
    except Exception as e:
        print(f"❌ Train Scheduler test failed: {e}")
        return False

def test_rl_agent():
    """Test RL Agent integration"""
    print("\n" + "="*60)
    print("🧠 TESTING RL AGENT")
    print("="*60)
    
    try:
        from models.rl_agent import RailwayRLEnvironment
        
        # Test environment creation
        env = RailwayRLEnvironment()
        print("✅ RailwayRLEnvironment initialized")
        
        # Test basic environment properties
        print(f"   - Observation space: {env.observation_space.shape}")
        print(f"   - Action space: {env.action_space}")
        
        # Test reset
        obs = env.reset()
        print(f"✅ Environment reset: observation shape {obs.shape if hasattr(obs, 'shape') else len(obs)}")
        
        # Test step
        action = env.action_space.sample()
        obs, reward, done, info = env.step(action)
        print(f"✅ Environment step: reward={reward:.2f}, done={done}")
        
        return True
        
    except Exception as e:
        print(f"❌ RL Agent test failed: {e}")
        return False

def test_dashboard_integration():
    """Test dashboard component integration"""
    print("\n" + "="*60)
    print("📊 TESTING DASHBOARD INTEGRATION")
    print("="*60)
    
    try:
        # Test key dashboard functions can be imported
        sys.path.append('.')
        
        # This would require running the actual app.py functions, which is complex
        # For now, just verify the app.py file has the expected structure
        
        with open('app.py', 'r', encoding='utf-8', errors='ignore') as f:
            app_content = f.read()
            
        required_functions = [
            'RailwayDashboard',
            'what_if_simulation',
            'run_what_if_scenario',
            'build_network_state_from_data',
            'update_visualization_with_optimization'
        ]
        
        for func_name in required_functions:
            if func_name in app_content:
                print(f"✅ Found function/class: {func_name}")
            else:
                print(f"❌ Missing function/class: {func_name}")
                return False
        
        # Check for proper imports in app.py
        required_imports = [
            'from models.train_scheduler import TrainScheduler',
            'from src.railway_simulation import RailwaySimulation',
            'from models.rl_agent import RailwayRLEnvironment'
        ]
        
        for import_stmt in required_imports:
            if import_stmt in app_content:
                print(f"✅ Found import: {import_stmt.split(' import ')[1]}")
            else:
                print(f"⚠️  Missing import: {import_stmt}")
        
        return True
        
    except Exception as e:
        print(f"❌ Dashboard integration test failed: {e}")
        return False

def test_end_to_end_workflow():
    """Test complete workflow from simulation to optimization"""
    print("\n" + "="*60)
    print("🔄 TESTING END-TO-END WORKFLOW")
    print("="*60)
    
    try:
        # Step 1: Create simulation data
        from src.railway_simulation import RailwaySimulation
        sim = RailwaySimulation()
        print("✅ Step 1: Simulation initialized")
        
        # Step 2: Extract current state
        current_state = {}
        for train_id, train in sim.trains.items():
            current_state[train_id] = {
                'train_id': train_id,
                'current_block': train.current_block,
                'speed_kmh': train.current_speed,
                'delay_minutes': train.total_delay,
                'priority': train.priority.value,
                'status': train.status
            }
        
        print(f"✅ Step 2: Extracted state for {len(current_state)} trains")
        
        # Step 3: Convert to DataFrame (dashboard format)
        df = pd.DataFrame(list(current_state.values()))
        if df.empty:
            # Add sample data if no active trains
            df = pd.DataFrame([{
                'train_id': 'TEST001',
                'current_block': 'A1',
                'speed_kmh': 60,
                'delay_minutes': 8,
                'priority': 'high',
                'status': 'active'
            }])
        
        # Add missing columns
        df['position_in_block'] = 0.5
        df['signal_state'] = 'green'
        df['timestamp'] = datetime.now().isoformat()
        
        print("✅ Step 3: Data converted to dashboard format")
        
        # Step 4: Initialize scheduler with data
        temp_csv = "data/temp/integration_test.csv"
        os.makedirs(os.path.dirname(temp_csv), exist_ok=True)
        df.to_csv(temp_csv, index=False)
        
        from models.train_scheduler import TrainScheduler, OptimizationAlgorithm
        scheduler = TrainScheduler(temp_csv, OptimizationAlgorithm.GREEDY)
        print("✅ Step 4: Scheduler initialized with simulation data")
        
        # Step 5: Create disruption scenario
        disruption = {
            'type': 'Random Delay',
            'severity': 'Moderate',
            'affected_train': df.iloc[0]['train_id'],
            'affected_block': df.iloc[0]['current_block'],
            'delay_minutes': 15
        }
        print("✅ Step 5: Disruption scenario created")
        
        # Step 6: Run optimization
        network_state = {
            'current_positions': {
                row['train_id']: {
                    'block': row['current_block'],
                    'position': row['position_in_block'],
                    'speed': row['speed_kmh'],
                    'priority': row['priority']
                } for _, row in df.iterrows() if row['current_block'] != 'N/A'
            },
            'current_delays': {row['train_id']: row['delay_minutes'] for _, row in df.iterrows()}
        }
        
        actions = scheduler.generate_optimized_schedule(
            current_positions=network_state['current_positions'],
            current_delays=network_state['current_delays'],
            time_horizon=30
        )
        
        performance = scheduler.evaluate_schedule_performance(actions)
        print(f"✅ Step 6: Optimization complete - {len(actions)} actions, performance evaluated")
        
        # Cleanup
        os.remove(temp_csv)
        
        print("\n🎉 END-TO-END WORKFLOW SUCCESSFUL!")
        print(f"   Final result: {len(actions)} optimization actions generated")
        return True
        
    except Exception as e:
        print(f"❌ End-to-end workflow failed: {e}")
        import traceback
        traceback.print_exc()
        return False

def main():
    """Run all integration tests"""
    print("\n" + "="*80)
    print("🚄 RAILWAY TRAFFIC OPTIMIZATION - INTEGRATION TEST")
    print("="*80)
    print(f"Test started at: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    
    tests = [
        ("Import Tests", test_imports),
        ("Data Availability", test_data_availability),
        ("Railway Simulation", test_railway_simulation),
        ("Train Scheduler", test_train_scheduler),
        ("RL Agent", test_rl_agent),
        ("Dashboard Integration", test_dashboard_integration),
        ("End-to-End Workflow", test_end_to_end_workflow)
    ]
    
    results = []
    
    for test_name, test_func in tests:
        try:
            success = test_func()
            results.append((test_name, success))
        except Exception as e:
            print(f"❌ {test_name} crashed: {e}")
            results.append((test_name, False))
    
    # Summary
    print("\n" + "="*80)
    print("📊 TEST RESULTS SUMMARY")
    print("="*80)
    
    passed = sum(1 for _, success in results if success)
    total = len(results)
    
    for test_name, success in results:
        status = "✅ PASS" if success else "❌ FAIL"
        print(f"{status:<10} {test_name}")
    
    print(f"\nOverall: {passed}/{total} tests passed ({passed/total*100:.1f}%)")
    
    if passed == total:
        print("\n🎉 ALL INTEGRATION TESTS SUCCESSFUL!")
        print("✅ Railway Traffic Optimization system is ready for deployment")
    else:
        print("\n⚠️ SOME TESTS FAILED")
        print("❌ Please address the failing components before deployment")
    
    print("="*80)

if __name__ == "__main__":
    main()
