"""
RL Agent Integration Example

This script demonstrates how the RL agent can be integrated with the existing
railway traffic optimization system to provide intelligent real-time control.
"""

import sys
import os
import numpy as np
from pathlib import Path

# Add paths for imports
sys.path.insert(0, os.path.join(os.path.dirname(__file__), 'models'))
sys.path.insert(0, os.path.join(os.path.dirname(__file__), 'src'))

from models.rl_agent import RailwayRLEnvironment, SACTrainingConfig, TrainAction
from models.train_scheduler import TrainScheduler, OptimizationAlgorithm
import pandas as pd

def compare_rl_vs_traditional():
    """
    Compare RL agent performance vs traditional optimization approaches.
    """
    print("="*80)
    print("REINFORCEMENT LEARNING vs TRADITIONAL OPTIMIZATION COMPARISON")
    print("="*80)
    
    # Check if we have existing simulation data
    csv_path = "data/simulation/railway_simulation.csv"
    if not Path(csv_path).exists():
        print("⚠️  No simulation data found. Please run generate_dataset.py first.")
        return
    
    print("🧠 Initializing RL Environment...")
    rl_env = RailwayRLEnvironment(max_trains=10, max_blocks=12)
    
    print("📊 Initializing Traditional Scheduler...")
    traditional_scheduler = TrainScheduler(csv_path, OptimizationAlgorithm.GREEDY)
    
    # Run RL environment test
    print("\n" + "="*50)
    print("REINFORCEMENT LEARNING APPROACH")
    print("="*50)
    
    obs = rl_env.reset()
    total_rl_reward = 0
    rl_steps = 0
    
    print(f"Initial state: {rl_env.trains.__len__()} trains active")
    
    # Run for 30 steps with random actions (simulating trained agent)
    while rl_steps < 30 and not rl_env._is_episode_done():
        # In practice, this would be: action = trained_agent.predict(obs)
        action = rl_env.action_space.sample()
        
        obs, reward, done, info = rl_env.step(action)
        total_rl_reward += reward
        rl_steps += 1
        
        if rl_steps % 10 == 0:
            print(f"Step {rl_steps}: "
                  f"Delay: {info['total_delay']:.1f}min | "
                  f"Reward: {reward:.2f} | "
                  f"Active trains: {info['active_trains']}")
    
    rl_final_delay = info['total_delay']
    rl_collisions = info['collision_count']
    
    print(f"\nRL RESULTS:")
    print(f"  Final Total Delay: {rl_final_delay:.1f} minutes")
    print(f"  Collisions: {rl_collisions}")
    print(f"  Total Reward: {total_rl_reward:.2f}")
    print(f"  Average Delay per Train: {rl_final_delay/max(info['active_trains'], 1):.1f}min")
    
    # Traditional optimization approach
    print("\n" + "="*50)
    print("TRADITIONAL OPTIMIZATION APPROACH")
    print("="*50)
    
    # Load existing data to simulate current state
    df = pd.read_csv(csv_path)
    recent_data = df.groupby('train_id').tail(1)
    
    current_delays = {row['train_id']: row['delay_minutes'] 
                     for _, row in recent_data.iterrows()}
    
    current_positions = {}
    for _, row in recent_data.iterrows():
        if row['current_block'] != 'N/A':
            current_positions[row['train_id']] = {
                'block': row['current_block'],
                'position': row['position_in_block'],
                'speed': row['speed_kmh']
            }
    
    traditional_total_delay = sum(current_delays.values())
    
    print(f"Current system state: {len(current_delays)} trains")
    print(f"Total delay before optimization: {traditional_total_delay:.1f} minutes")
    
    # Generate optimized schedule
    actions = traditional_scheduler.generate_optimized_schedule(
        current_positions=current_positions,
        current_delays=current_delays,
        time_horizon=30
    )
    
    performance = traditional_scheduler.evaluate_schedule_performance(actions)
    expected_delay_after = traditional_total_delay - performance['total_expected_delay_reduction']
    
    print(f"\nTRADITIONAL OPTIMIZATION RESULTS:")
    print(f"  Actions Generated: {performance['num_actions']}")
    print(f"  Expected Delay Reduction: {performance['total_expected_delay_reduction']:.1f} minutes")
    print(f"  Expected Final Delay: {expected_delay_after:.1f} minutes")
    print(f"  Efficiency Score: {performance['efficiency_score']:.2f}")
    
    # Comparison
    print("\n" + "="*80)
    print("PERFORMANCE COMPARISON")
    print("="*80)
    
    print(f"📊 DELAY PERFORMANCE:")
    print(f"   RL Agent Final Delay:        {rl_final_delay:.1f} minutes")
    print(f"   Traditional Expected Delay:  {expected_delay_after:.1f} minutes")
    
    if rl_final_delay < expected_delay_after:
        improvement = ((expected_delay_after - rl_final_delay) / expected_delay_after) * 100
        print(f"   🎯 RL Agent performs {improvement:.1f}% BETTER")
    else:
        worse = ((rl_final_delay - expected_delay_after) / expected_delay_after) * 100
        print(f"   📉 RL Agent performs {worse:.1f}% worse")
    
    print(f"\n🚨 SAFETY PERFORMANCE:")
    print(f"   RL Agent Collisions:     {rl_collisions}")
    print(f"   Traditional Collisions:  0 (prevented by design)")
    
    print(f"\n⚡ RESPONSIVENESS:")
    print(f"   RL Agent: Real-time continuous control")
    print(f"   Traditional: Batch optimization every planning cycle")
    
    print(f"\n🧠 LEARNING CAPABILITY:")
    print(f"   RL Agent: Adapts and improves with experience")
    print(f"   Traditional: Fixed algorithmic approach")
    
    print("\n" + "="*80)
    print("HYBRID APPROACH RECOMMENDATION")
    print("="*80)
    print("🔄 For optimal performance, consider a hybrid approach:")
    print("   1. Use traditional optimization for strategic planning")
    print("   2. Use RL agent for real-time tactical decisions")
    print("   3. Implement safety constraints from traditional methods")
    print("   4. Allow RL agent to learn from traditional optimizer actions")


def demonstrate_rl_training_workflow():
    """
    Demonstrate the complete workflow for training an RL agent.
    """
    print("="*80)
    print("RL AGENT TRAINING WORKFLOW DEMONSTRATION")
    print("="*80)
    
    # Step 1: Environment Setup
    print("🔧 STEP 1: Environment Configuration")
    config = SACTrainingConfig()
    env = RailwayRLEnvironment(**config.env_params)
    
    print(f"   ✅ Environment created with {config.env_params['max_trains']} trains")
    print(f"   ✅ Observation space: {env.observation_space.shape}")
    print(f"   ✅ Action space: {env.action_space}")
    
    # Step 2: Training Configuration
    print(f"\n🎯 STEP 2: Training Configuration")
    print(f"   Learning Rate: {config.learning_rate}")
    print(f"   Buffer Size: {config.buffer_size:,}")
    print(f"   Batch Size: {config.batch_size}")
    print(f"   Max Episodes: {config.max_episodes:,}")
    
    # Step 3: Sample Training Loop (simplified)
    print(f"\n🏋️ STEP 3: Training Simulation (Sample)")
    
    episode_rewards = []
    episode_delays = []
    
    for episode in range(5):  # Just 5 episodes for demo
        obs = env.reset()
        total_reward = 0
        steps = 0
        done = False
        
        while not done and steps < 20:  # Short episodes for demo
            # Random action (in practice, use SAC agent)
            action = env.action_space.sample()
            obs, reward, done, info = env.step(action)
            total_reward += reward
            steps += 1
        
        episode_rewards.append(total_reward)
        episode_delays.append(info['total_delay'])
        
        print(f"   Episode {episode + 1}: "
              f"Reward: {total_reward:.2f} | "
              f"Delay: {info['total_delay']:.1f}min | "
              f"Steps: {steps}")
    
    # Step 4: Performance Analysis
    print(f"\n📈 STEP 4: Performance Analysis")
    avg_reward = np.mean(episode_rewards)
    avg_delay = np.mean(episode_delays)
    
    print(f"   Average Reward: {avg_reward:.2f}")
    print(f"   Average Final Delay: {avg_delay:.1f} minutes")
    print(f"   Reward Trend: {episode_rewards}")
    
    # Step 5: Action Space Analysis
    print(f"\n🎮 STEP 5: Action Space Analysis")
    print(f"   Available Actions per Train:")
    for i, action in enumerate(TrainAction):
        print(f"     {i}: {action.name} - {action.value}")
    
    print(f"\n🧠 STEP 6: State Space Components")
    print(f"   Train Positions: Continuous values 0-1 for each block")
    print(f"   Train Speeds: Normalized 0-1 based on max speed")
    print(f"   Train Delays: Normalized 0-1 based on acceptable delay")
    print(f"   Signal States: One-hot encoded (RED/YELLOW/GREEN)")
    print(f"   Block Occupancy: Binary values for each block")
    
    # Step 6: Reward Function Components
    print(f"\n🏆 STEP 7: Reward Function Design")
    print(f"   ✅ Delay Reduction: +2.0 per minute saved")
    print(f"   ❌ Delay Increase: -1.5 per minute added")
    print(f"   🚨 Collision Penalty: -100.0 per collision")
    print(f"   ⚡ Efficiency Bonus: +5.0 × (avg_speed/max_speed)")
    print(f"   🎯 Trip Completion: +10.0 per completed trip")
    print(f"   🚄 Traffic Flow: +3.0 × (moving_trains/total_trains)")
    print(f"   🚦 Signal Efficiency: +2.0 × (green_signals/total_signals)")
    
    print(f"\n" + "="*80)
    print("READY FOR PRODUCTION TRAINING")
    print("="*80)
    print("🎓 To train with Stable-Baselines3 SAC:")
    print("   1. pip install stable-baselines3[extra]")
    print("   2. from stable_baselines3 import SAC")
    print("   3. model = SAC('MlpPolicy', env, **config_params)")
    print("   4. model.learn(total_timesteps=1_000_000)")
    print("   5. model.save('railway_sac_agent')")


def main():
    """Main demonstration function"""
    print("🚄 RAILWAY REINFORCEMENT LEARNING INTEGRATION")
    print("="*80)
    
    try:
        # Run comparison
        compare_rl_vs_traditional()
        
        print("\n\n")
        
        # Demonstrate training workflow
        demonstrate_rl_training_workflow()
        
    except Exception as e:
        print(f"❌ Error during demonstration: {e}")
        print("Make sure all required data files exist and dependencies are installed.")


if __name__ == "__main__":
    main()
