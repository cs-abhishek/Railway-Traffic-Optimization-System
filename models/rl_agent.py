"""
Reinforcement Learning Agent for Railway Traffic Optimization

This module implements a reinforcement learning environment and agent for training
intelligent railway traffic control systems. The environment simulates railway
operations with multiple trains, signals, and track blocks, while the agent
learns to make optimal real-time control decisions.

The setup is designed to work with modern RL algorithms like Soft Actor-Critic (SAC),
which is particularly well-suited for continuous control problems with high-dimensional
state and action spaces.

Author: Railway Optimization Team
Date: September 2025
"""

import numpy as np
import pandas as pd
import gymnasium as gym
from gymnasium import spaces
import logging
from typing import Dict, List, Tuple, Optional, Any
from dataclasses import dataclass
from enum import Enum
import random
import math

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class TrainAction(Enum):
    """Enumeration of possible actions for trains"""
    PROCEED = 0          # Continue at current/planned speed
    HALT = 1             # Stop the train immediately
    INCREASE_SPEED = 2   # Increase speed by 10 km/h
    DECREASE_SPEED = 3   # Decrease speed by 10 km/h
    PRIORITY_OVERRIDE = 4 # Override normal priority rules
    YIELD_RIGHT_OF_WAY = 5 # Yield to higher priority trains


class SignalState(Enum):
    """Signal states in the railway system"""
    RED = 0      # Stop
    YELLOW = 1   # Caution/Prepare to stop
    GREEN = 2    # Proceed


@dataclass
class TrainState:
    """Represents the current state of a train"""
    train_id: str
    current_block: str
    position_in_block: float  # 0.0 to 1.0
    speed_kmh: float
    target_speed: float
    priority: int  # 1=low, 2=medium, 3=high
    delay_minutes: float
    destination: str
    next_blocks: List[str]  # Planned route


@dataclass
class BlockState:
    """Represents the current state of a track block"""
    block_id: str
    is_occupied: bool
    occupying_train: Optional[str]
    signal_state: SignalState
    capacity: int
    length_km: float


class RailwayRLEnvironment(gym.Env):
    """
    OpenAI Gym environment for railway traffic control using reinforcement learning.
    
    This environment simulates a railway network where an RL agent learns to control
    train movements, signal states, and scheduling decisions to minimize delays and
    prevent conflicts.
    
    State Space (Continuous, Box):
    - Train positions (normalized 0-1 for each train in each block)
    - Train speeds (normalized 0-1 based on max speed)
    - Train delays (normalized based on maximum acceptable delay)
    - Signal states (one-hot encoded)
    - Block occupancy (binary for each block)
    - Priority levels (normalized 0-1)
    - Distance to destination (normalized)
    
    Action Space (Discrete/Multi-Discrete):
    - For each active train: [PROCEED, HALT, INCREASE_SPEED, DECREASE_SPEED, 
      PRIORITY_OVERRIDE, YIELD_RIGHT_OF_WAY]
    
    Reward Function:
    - Positive rewards for reducing delays and maintaining schedule
    - Negative rewards for conflicts, collisions, and increased delays
    - Bonus rewards for efficient resource utilization
    """
    
    def __init__(self, 
                 max_trains: int = 20,
                 max_blocks: int = 15,
                 max_speed: float = 120.0,
                 max_delay: float = 60.0,
                 simulation_step_minutes: float = 0.5):
        """
        Initialize the railway RL environment.
        
        Args:
            max_trains: Maximum number of trains in the system
            max_blocks: Maximum number of track blocks
            max_speed: Maximum train speed in km/h
            max_delay: Maximum acceptable delay in minutes
            simulation_step_minutes: Time step for each action in minutes
        """
        super().__init__()
        
        self.max_trains = max_trains
        self.max_blocks = max_blocks
        self.max_speed = max_speed
        self.max_delay = max_delay
        self.simulation_step = simulation_step_minutes
        
        # Define track network topology
        self.blocks = [
            'A1', 'A2', 'B1', 'B2', 'C1', 'C2', 'D_E', 'E_F', 'F_G', 
            'J1_B', 'J1_C', 'J2_D', 'YARD', 'PLATFORM_1', 'PLATFORM_2'
        ][:self.max_blocks]  # Ensure we don't exceed max_blocks
        
        # Initialize state and action spaces
        self._setup_spaces()
        
        # Environment state
        self.trains: Dict[str, TrainState] = {}
        self.blocks_state: Dict[str, BlockState] = {}
        self.current_time = 0.0  # Simulation time in minutes
        self.total_delay = 0.0
        self.collision_count = 0
        self.completed_trips = 0
        
        # Performance metrics for reward calculation
        self.previous_total_delay = 0.0
        self.efficiency_history = []
        
        logger.info(f"Railway RL Environment initialized with {max_trains} trains, {max_blocks} blocks")
    
    def _setup_spaces(self):
        """Setup observation and action spaces for the RL environment"""
        
        # OBSERVATION SPACE
        # State vector includes:
        # - Train positions: max_trains * max_blocks (one-hot style, but continuous for position)
        # - Train speeds: max_trains
        # - Train delays: max_trains  
        # - Train priorities: max_trains
        # - Signal states: max_blocks * 3 (one-hot for RED/YELLOW/GREEN)
        # - Block occupancy: max_blocks
        # - Distance to destination: max_trains
        
        obs_size = (
            self.max_trains * self.max_blocks +  # Position matrix
            self.max_trains * 4 +                # Speed, delay, priority, distance_to_dest
            self.max_blocks * 4                  # Signal states + occupancy
        )
        
        self.observation_space = spaces.Box(
            low=0.0, 
            high=1.0, 
            shape=(obs_size,), 
            dtype=np.float32
        )
        
        # ACTION SPACE
        # Multi-discrete action space: one action per active train
        # Each train can take one of 6 actions
        self.action_space = spaces.MultiDiscrete([len(TrainAction)] * self.max_trains)
        
        logger.info(f"Observation space: {self.observation_space.shape}")
        logger.info(f"Action space: {self.action_space}")
    
    def reset(self) -> np.ndarray:
        """
        Reset the environment to initial state and return observation.
        
        Returns:
            Initial observation as numpy array
        """
        # Reset environment state
        self.current_time = 0.0
        self.total_delay = 0.0
        self.collision_count = 0
        self.completed_trips = 0
        self.previous_total_delay = 0.0
        
        # Initialize track blocks
        self.blocks_state = {}
        for block_id in self.blocks:
            self.blocks_state[block_id] = BlockState(
                block_id=block_id,
                is_occupied=False,
                occupying_train=None,
                signal_state=SignalState.GREEN,
                capacity=1,
                length_km=random.uniform(0.5, 2.0)
            )
        
        # Initialize trains with random starting conditions
        self.trains = {}
        train_names = ['EXP001', 'EXP002', 'EXP003', 'PASS101', 'PASS102', 'PASS103', 
                      'FRT501', 'FRT502', 'LOCAL01', 'LOCAL02']
        
        num_active_trains = min(random.randint(5, 10), self.max_trains)
        
        for i in range(num_active_trains):
            train_id = train_names[i % len(train_names)] + f"_{i}" if i >= len(train_names) else train_names[i]
            
            # Random starting block (ensure no conflicts)
            available_blocks = [b for b in self.blocks if not self.blocks_state[b].is_occupied]
            if available_blocks:
                start_block = random.choice(available_blocks)
                self.blocks_state[start_block].is_occupied = True
                self.blocks_state[start_block].occupying_train = train_id
            else:
                start_block = self.blocks[0]  # Fallback
            
            self.trains[train_id] = TrainState(
                train_id=train_id,
                current_block=start_block,
                position_in_block=random.uniform(0.1, 0.9),
                speed_kmh=random.uniform(30, 80),
                target_speed=random.uniform(60, 100),
                priority=random.randint(1, 3),
                delay_minutes=0.0,
                destination=random.choice(['PLATFORM_1', 'PLATFORM_2', 'YARD']),
                next_blocks=self._generate_route(start_block)
            )
        
        logger.info(f"Environment reset with {len(self.trains)} trains")
        return self._get_observation()
    
    def _generate_route(self, start_block: str) -> List[str]:
        """Generate a realistic route from start block to destination"""
        # Simplified route generation - in practice, this would use
        # actual railway network topology and pathfinding algorithms
        route_options = [
            ['A1', 'A2', 'PLATFORM_1'],
            ['B1', 'J1_B', 'J1_C', 'PLATFORM_2'], 
            ['D_E', 'E_F', 'F_G', 'YARD'],
            ['J2_D', 'E_F', 'PLATFORM_1']
        ]
        return random.choice(route_options)
    
    def step(self, actions: np.ndarray) -> Tuple[np.ndarray, float, bool, Dict]:
        """
        Execute one environment step with given actions.
        
        Args:
            actions: Array of actions for each train (size = max_trains)
            
        Returns:
            Tuple of (observation, reward, done, info)
        """
        # Convert numpy array to action list
        action_list = actions.tolist() if isinstance(actions, np.ndarray) else actions
        
        # Store previous state for reward calculation
        prev_delay = self.total_delay
        prev_collisions = self.collision_count
        
        # Execute actions for each active train
        active_trains = list(self.trains.keys())[:len(action_list)]
        
        for i, train_id in enumerate(active_trains):
            if i < len(action_list):
                self._execute_train_action(train_id, TrainAction(action_list[i]))
        
        # Update environment state
        self._update_environment()
        
        # Calculate reward
        reward = self._calculate_reward(prev_delay, prev_collisions)
        
        # Check if episode is done
        done = self._is_episode_done()
        
        # Prepare info dictionary
        info = {
            'total_delay': self.total_delay,
            'collision_count': self.collision_count,
            'completed_trips': self.completed_trips,
            'active_trains': len(self.trains),
            'average_delay': self.total_delay / max(len(self.trains), 1),
            'simulation_time': self.current_time
        }
        
        return self._get_observation(), reward, done, info
    
    def _execute_train_action(self, train_id: str, action: TrainAction):
        """
        Execute a specific action for a train.
        
        Args:
            train_id: ID of the train
            action: Action to execute
        """
        if train_id not in self.trains:
            return
        
        train = self.trains[train_id]
        
        if action == TrainAction.PROCEED:
            # Continue at target speed
            train.speed_kmh = min(train.target_speed, self.max_speed)
            
        elif action == TrainAction.HALT:
            # Stop the train
            train.speed_kmh = 0.0
            
        elif action == TrainAction.INCREASE_SPEED:
            # Increase speed by 10 km/h (up to max)
            train.speed_kmh = min(train.speed_kmh + 10, self.max_speed)
            train.target_speed = train.speed_kmh
            
        elif action == TrainAction.DECREASE_SPEED:
            # Decrease speed by 10 km/h (minimum 0)
            train.speed_kmh = max(train.speed_kmh - 10, 0)
            train.target_speed = train.speed_kmh
            
        elif action == TrainAction.PRIORITY_OVERRIDE:
            # Temporarily increase priority (simulated by slight speed boost)
            if train.priority < 3:
                train.speed_kmh = min(train.speed_kmh * 1.1, self.max_speed)
                
        elif action == TrainAction.YIELD_RIGHT_OF_WAY:
            # Reduce speed to yield to other trains
            train.speed_kmh = max(train.speed_kmh * 0.7, 10)
    
    def _update_environment(self):
        """Update the environment state after actions are executed"""
        self.current_time += self.simulation_step
        
        # Update train positions and check for conflicts
        trains_to_update = list(self.trains.items())  # Create a snapshot to avoid iteration issues
        
        for train_id, train in trains_to_update:
            if train_id not in self.trains:  # Skip if train was removed during iteration
                continue
                
            # Update position based on speed
            if train.speed_kmh > 0:
                # Convert speed to position change (simplified physics)
                if train.current_block in self.blocks_state:
                    block_length = self.blocks_state[train.current_block].length_km
                    distance_per_step = (train.speed_kmh / 60) * self.simulation_step  # km per step
                    position_change = distance_per_step / block_length
                    
                    train.position_in_block += position_change
                    
                    # Check if train needs to move to next block
                    if train.position_in_block >= 1.0:
                        self._move_train_to_next_block(train_id)
            
            # Update delay based on schedule deviation (simplified)
            if train_id in self.trains:  # Check if train still exists
                expected_progress = 0.8  # Expected progress rate
                actual_progress = train.speed_kmh / self.max_speed
                if actual_progress < expected_progress:
                    delay_increase = (expected_progress - actual_progress) * self.simulation_step
                    train.delay_minutes += delay_increase
        
        # Update total system delay
        self.total_delay = sum(train.delay_minutes for train in self.trains.values())
        
        # Update signal states based on block occupancy and conflicts
        self._update_signals()
        
        # Check for collisions or conflicts
        self._check_conflicts()
    
    def _move_train_to_next_block(self, train_id: str):
        """Move train to the next block in its route"""
        train = self.trains[train_id]
        current_block = train.current_block
        
        # Find next block in route
        if train.next_blocks and len(train.next_blocks) > 1:
            try:
                current_idx = train.next_blocks.index(current_block)
                if current_idx < len(train.next_blocks) - 1:
                    next_block = train.next_blocks[current_idx + 1]
                else:
                    # Reached destination
                    self._complete_trip(train_id)
                    return
            except ValueError:
                # Current block not in route, use first available
                next_block = train.next_blocks[0] if train.next_blocks else None
        else:
            # No route defined, stay in current block
            train.position_in_block = min(train.position_in_block, 1.0)
            return
        
        if next_block and next_block in self.blocks_state:
            next_block_state = self.blocks_state[next_block]
            
            # Check if next block is available
            if not next_block_state.is_occupied:
                # Move train to next block
                self.blocks_state[current_block].is_occupied = False
                self.blocks_state[current_block].occupying_train = None
                
                next_block_state.is_occupied = True
                next_block_state.occupying_train = train_id
                
                train.current_block = next_block
                train.position_in_block = 0.1  # Start of new block
            else:
                # Block occupied, stop at end of current block
                train.position_in_block = 1.0
                train.speed_kmh = 0.0
                train.delay_minutes += self.simulation_step  # Add delay for waiting
    
    def _complete_trip(self, train_id: str):
        """Handle trip completion for a train"""
        if train_id in self.trains:
            train = self.trains[train_id]
            
            # Free up the block
            if train.current_block in self.blocks_state:
                self.blocks_state[train.current_block].is_occupied = False
                self.blocks_state[train.current_block].occupying_train = None
            
            # Remove train from active trains
            del self.trains[train_id]
            self.completed_trips += 1
            
            logger.info(f"Train {train_id} completed trip with {train.delay_minutes:.1f}min delay")
    
    def _update_signals(self):
        """Update signal states based on current system state"""
        for block_id, block_state in self.blocks_state.items():
            if block_state.is_occupied:
                # Set signal to RED if block is occupied
                block_state.signal_state = SignalState.RED
            else:
                # Check if there are approaching trains
                approaching_trains = self._count_approaching_trains(block_id)
                if approaching_trains > 0:
                    block_state.signal_state = SignalState.YELLOW
                else:
                    block_state.signal_state = SignalState.GREEN
    
    def _count_approaching_trains(self, block_id: str) -> int:
        """Count trains approaching a given block"""
        approaching = 0
        for train in self.trains.values():
            if block_id in train.next_blocks:
                try:
                    current_idx = train.next_blocks.index(train.current_block)
                    target_idx = train.next_blocks.index(block_id)
                    if target_idx > current_idx and target_idx - current_idx <= 2:
                        approaching += 1
                except ValueError:
                    continue
        return approaching
    
    def _check_conflicts(self):
        """Check for conflicts and potential collisions"""
        # Check for multiple trains in same block (collision)
        occupied_blocks = {}
        for train_id, train in self.trains.items():
            block = train.current_block
            if block in occupied_blocks:
                # Collision detected!
                self.collision_count += 1
                logger.warning(f"Collision detected in block {block} between {train_id} and {occupied_blocks[block]}")
            else:
                occupied_blocks[block] = train_id
        
        # Check for trains too close to each other in adjacent blocks
        for train_id, train in self.trains.items():
            if train.position_in_block > 0.8:  # Near end of block
                # Check next block for conflicts
                next_blocks = train.next_blocks
                if next_blocks and len(next_blocks) > 1:
                    try:
                        current_idx = next_blocks.index(train.current_block)
                        if current_idx < len(next_blocks) - 1:
                            next_block = next_blocks[current_idx + 1]
                            if (next_block in self.blocks_state and 
                                self.blocks_state[next_block].is_occupied):
                                # Reduce speed to avoid rear-end collision
                                train.speed_kmh = max(train.speed_kmh * 0.5, 0)
                    except ValueError:
                        continue
    
    def _calculate_reward(self, prev_delay: float, prev_collisions: int) -> float:
        """
        Calculate reward for the current step.
        
        The reward function encourages:
        1. Minimizing total system delay
        2. Preventing collisions and conflicts
        3. Maintaining efficient train flow
        4. Completing trips successfully
        
        Args:
            prev_delay: Previous total delay
            prev_collisions: Previous collision count
            
        Returns:
            Calculated reward value
        """
        reward = 0.0
        
        # DELAY REDUCTION REWARD
        # Positive reward for reducing delays, negative for increasing delays
        delay_change = self.total_delay - prev_delay
        if delay_change < 0:
            # Delay reduced - positive reward
            reward += abs(delay_change) * 2.0
        else:
            # Delay increased - negative reward
            reward -= delay_change * 1.5
        
        # COLLISION PENALTY
        # Heavy penalty for any collisions
        collision_change = self.collision_count - prev_collisions
        if collision_change > 0:
            reward -= collision_change * 100.0  # Severe penalty
        
        # EFFICIENCY REWARD
        # Reward for maintaining good average speeds
        if self.trains:
            avg_speed = sum(train.speed_kmh for train in self.trains.values()) / len(self.trains)
            efficiency = avg_speed / self.max_speed
            reward += efficiency * 5.0
        
        # TRIP COMPLETION BONUS
        # Bonus for completed trips
        reward += self.completed_trips * 10.0
        
        # TRAFFIC FLOW REWARD
        # Bonus for keeping traffic moving (trains not stopped)
        moving_trains = sum(1 for train in self.trains.values() if train.speed_kmh > 5)
        if self.trains:
            flow_ratio = moving_trains / len(self.trains)
            reward += flow_ratio * 3.0
        
        # SIGNAL EFFICIENCY REWARD
        # Small bonus for efficient signal management
        green_signals = sum(1 for block in self.blocks_state.values() 
                           if block.signal_state == SignalState.GREEN)
        signal_efficiency = green_signals / len(self.blocks_state)
        reward += signal_efficiency * 2.0
        
        # TIME PENALTY (to encourage episode completion)
        # Small penalty to prevent infinite episodes
        reward -= 0.1
        
        return reward
    
    def _is_episode_done(self) -> bool:
        """
        Check if the episode should end.
        
        Returns:
            True if episode is complete
        """
        # Episode ends if:
        # 1. All trains completed their trips
        # 2. Too many collisions occurred
        # 3. Maximum time limit reached
        # 4. System becomes completely deadlocked
        
        if len(self.trains) == 0:
            return True  # All trains completed
            
        if self.collision_count >= 3:
            return True  # Too many collisions
            
        if self.current_time >= 120:  # 2 hours simulation time
            return True  # Time limit
            
        # Check for deadlock (all trains stopped for extended period)
        stopped_trains = sum(1 for train in self.trains.values() if train.speed_kmh == 0)
        if stopped_trains == len(self.trains) and self.current_time > 20:
            return True  # Potential deadlock
            
        return False
    
    def _get_observation(self) -> np.ndarray:
        """
        Generate observation vector for the current state.
        
        Returns:
            Flattened observation array
        """
        obs_components = []
        
        # TRAIN POSITION MATRIX (max_trains x max_blocks)
        position_matrix = np.zeros((self.max_trains, self.max_blocks))
        train_list = list(self.trains.keys())
        
        for i in range(self.max_trains):
            if i < len(train_list):
                train = self.trains[train_list[i]]
                try:
                    block_idx = self.blocks.index(train.current_block)
                    position_matrix[i, block_idx] = train.position_in_block
                except ValueError:
                    pass  # Block not found
        
        obs_components.append(position_matrix.flatten())
        
        # TRAIN PROPERTIES (speed, delay, priority, distance_to_dest)
        train_properties = np.zeros((self.max_trains, 4))
        
        for i in range(self.max_trains):
            if i < len(train_list):
                train = self.trains[train_list[i]]
                train_properties[i, 0] = train.speed_kmh / self.max_speed  # Normalized speed
                train_properties[i, 1] = min(train.delay_minutes / self.max_delay, 1.0)  # Normalized delay
                train_properties[i, 2] = train.priority / 3.0  # Normalized priority
                train_properties[i, 3] = self._calculate_distance_to_destination(train)  # Normalized distance
        
        obs_components.append(train_properties.flatten())
        
        # BLOCK STATES (signal + occupancy)
        block_states = np.zeros((self.max_blocks, 4))
        
        for i, block_id in enumerate(self.blocks[:self.max_blocks]):
            if block_id in self.blocks_state:
                block = self.blocks_state[block_id]
                
                # Signal state (one-hot)
                block_states[i, int(block.signal_state.value)] = 1.0
                
                # Occupancy
                block_states[i, 3] = 1.0 if block.is_occupied else 0.0
        
        obs_components.append(block_states.flatten())
        
        # Concatenate all components
        observation = np.concatenate(obs_components, dtype=np.float32)
        
        # Ensure observation size matches defined space
        expected_size = self.observation_space.shape[0]
        if len(observation) != expected_size:
            # Pad or truncate to match expected size
            if len(observation) < expected_size:
                observation = np.pad(observation, (0, expected_size - len(observation)))
            else:
                observation = observation[:expected_size]
        
        return observation
    
    def _calculate_distance_to_destination(self, train: TrainState) -> float:
        """Calculate normalized distance to destination for a train"""
        try:
            current_idx = train.next_blocks.index(train.current_block)
            remaining_blocks = len(train.next_blocks) - current_idx - 1
            total_route = len(train.next_blocks)
            
            if total_route > 0:
                progress = (total_route - remaining_blocks) / total_route
                return 1.0 - progress  # Distance decreases as progress increases
            else:
                return 0.0  # At destination
        except (ValueError, ZeroDivisionError):
            return 1.0  # Maximum distance if route unclear
    
    def render(self, mode='human'):
        """
        Render the environment state.
        
        Args:
            mode: Rendering mode
        """
        if mode == 'human':
            print(f"\n=== Railway System State (Time: {self.current_time:.1f} min) ===")
            print(f"Active Trains: {len(self.trains)}")
            print(f"Total Delay: {self.total_delay:.1f} minutes")
            print(f"Collisions: {self.collision_count}")
            print(f"Completed Trips: {self.completed_trips}")
            
            print("\nTrain Status:")
            for train_id, train in self.trains.items():
                status = "MOVING" if train.speed_kmh > 0 else "STOPPED"
                print(f"  {train_id}: Block {train.current_block} | "
                      f"Speed: {train.speed_kmh:.0f} km/h | "
                      f"Delay: {train.delay_minutes:.1f}min | "
                      f"Status: {status}")
            
            print("\nBlock Status:")
            for block_id, block in self.blocks_state.items():
                signal_color = block.signal_state.name
                occupancy = f"({block.occupying_train})" if block.is_occupied else "(FREE)"
                print(f"  {block_id}: {signal_color} {occupancy}")


class SACTrainingConfig:
    """
    Configuration class for Soft Actor-Critic (SAC) training.
    
    This configuration provides recommended hyperparameters for training
    a SAC agent on the railway environment.
    """
    
    def __init__(self):
        # SAC Algorithm Parameters
        self.learning_rate = 3e-4
        self.buffer_size = 1000000
        self.batch_size = 256
        self.gamma = 0.99  # Discount factor
        self.tau = 0.005   # Soft update coefficient
        self.alpha = 0.2   # Temperature parameter for entropy regularization
        
        # Training Parameters
        self.max_episodes = 2000
        self.max_steps_per_episode = 500
        self.warmup_steps = 1000
        self.update_frequency = 1
        self.evaluation_frequency = 100
        
        # Network Architecture
        self.hidden_sizes = [256, 256]
        self.activation = 'relu'
        
        # Environment Parameters
        self.env_params = {
            'max_trains': 15,
            'max_blocks': 15,
            'max_speed': 120.0,
            'max_delay': 60.0,
            'simulation_step_minutes': 0.5
        }


def create_sac_training_setup():
    """
    Create and return a complete setup for SAC training.
    
    This function demonstrates how to set up the environment and configuration
    for training a Soft Actor-Critic agent on the railway optimization problem.
    
    Usage Example:
    --------------
    env, config = create_sac_training_setup()
    
    # Initialize SAC agent (using stable-baselines3 or similar)
    from stable_baselines3 import SAC
    
    model = SAC(
        "MlpPolicy",
        env,
        learning_rate=config.learning_rate,
        buffer_size=config.buffer_size,
        batch_size=config.batch_size,
        gamma=config.gamma,
        tau=config.tau,
        ent_coef=config.alpha,
        verbose=1
    )
    
    # Train the agent
    model.learn(total_timesteps=config.max_episodes * config.max_steps_per_episode)
    
    # Save the trained model
    model.save("railway_sac_agent")
    
    Returns:
        Tuple of (environment, config)
    """
    config = SACTrainingConfig()
    env = RailwayRLEnvironment(**config.env_params)
    
    return env, config


def evaluate_trained_agent(agent_path: str, num_episodes: int = 10):
    """
    Evaluate a trained RL agent on the railway environment.
    
    Args:
        agent_path: Path to the saved agent model
        num_episodes: Number of evaluation episodes
        
    Returns:
        Dictionary of evaluation metrics
    """
    try:
        # This would load a trained SAC model
        # from stable_baselines3 import SAC
        # model = SAC.load(agent_path)
        
        config = SACTrainingConfig()
        env = RailwayRLEnvironment(**config.env_params)
        
        total_rewards = []
        total_delays = []
        collision_counts = []
        
        for episode in range(num_episodes):
            obs = env.reset()
            episode_reward = 0
            done = False
            
            while not done:
                # For demonstration, use random actions
                # In practice, use: action, _ = model.predict(obs)
                action = env.action_space.sample()
                obs, reward, done, info = env.step(action)
                episode_reward += reward
            
            total_rewards.append(episode_reward)
            total_delays.append(info['total_delay'])
            collision_counts.append(info['collision_count'])
            
            print(f"Episode {episode + 1}: "
                  f"Reward: {episode_reward:.2f}, "
                  f"Delay: {info['total_delay']:.1f}min, "
                  f"Collisions: {info['collision_count']}")
        
        return {
            'mean_reward': np.mean(total_rewards),
            'std_reward': np.std(total_rewards),
            'mean_delay': np.mean(total_delays),
            'mean_collisions': np.mean(collision_counts),
            'success_rate': sum(1 for c in collision_counts if c == 0) / len(collision_counts)
        }
        
    except Exception as e:
        logger.error(f"Error evaluating agent: {e}")
        return None


def main():
    """
    Main function demonstrating the RL environment usage.
    """
    print("Railway Traffic Optimization - Reinforcement Learning Environment")
    print("=" * 70)
    
    # Create environment
    env = RailwayRLEnvironment(max_trains=10, max_blocks=12)
    
    # Run a sample episode with random actions
    obs = env.reset()
    total_reward = 0
    steps = 0
    
    print(f"Initial observation shape: {obs.shape}")
    print(f"Action space: {env.action_space}")
    
    while steps < 50:  # Run for 50 steps
        # Take random action (in practice, use trained agent)
        action = env.action_space.sample()
        obs, reward, done, info = env.step(action)
        
        total_reward += reward
        steps += 1
        
        if steps % 10 == 0:
            env.render()
            print(f"Step {steps}: Reward: {reward:.2f}, Total: {total_reward:.2f}")
        
        if done:
            break
    
    print(f"\nEpisode completed after {steps} steps")
    print(f"Final total reward: {total_reward:.2f}")
    print(f"Final system state: {info}")
    
    # Demonstrate training setup
    print("\n" + "=" * 70)
    print("SAC Training Setup Example:")
    env, config = create_sac_training_setup()
    print(f"Environment configured with {config.env_params}")
    print(f"Recommended SAC parameters: lr={config.learning_rate}, batch_size={config.batch_size}")


if __name__ == "__main__":
    main()
