"""
Train Scheduler with Optimization Algorithms

This module implements a TrainScheduler class that uses optimization algorithms
to determine optimal train movements and signal changes to minimize delays.
"""

import pandas as pd
import numpy as np
from typing import List, Dict, Tuple, Any, Optional
from dataclasses import dataclass
from enum import Enum
import random
import logging
from pathlib import Path
import json

class ScheduleAction(Enum):
    """Types of scheduling actions"""
    PROCEED = "proceed"
    HOLD = "hold"
    SLOW = "slow"
    REROUTE = "reroute"
    PRIORITY_OVERRIDE = "priority_override"
    SIGNAL_CHANGE = "signal_change"

class OptimizationAlgorithm(Enum):
    """Available optimization algorithms"""
    GREEDY = "greedy"
    PARTICLE_SWARM = "particle_swarm"
    GENETIC = "genetic"

@dataclass
class TrainState:
    """Current state of a train"""
    train_id: str
    current_block: str
    position_in_block: float
    speed: float
    delay: int
    priority: str
    destination_blocks: List[str]
    route_index: int
    status: str

@dataclass
class ScheduleAction:
    """Recommended action for a train"""
    train_id: str
    action_type: str
    target_block: Optional[str] = None
    recommended_speed: Optional[float] = None
    hold_duration: Optional[int] = None
    priority_adjustment: Optional[str] = None
    reason: Optional[str] = None
    expected_delay_reduction: Optional[float] = None

@dataclass
class NetworkState:
    """Current state of the railway network"""
    block_occupancy: Dict[str, str]  # block_id -> train_id
    signal_states: Dict[str, str]    # block_id -> signal_state
    train_states: Dict[str, TrainState]
    timestamp: str
    total_system_delay: float

class TrainScheduler:
    """
    Advanced train scheduler with multiple optimization algorithms
    for minimizing railway system delays.
    """
    
    def __init__(self, railway_data_path: str, algorithm: OptimizationAlgorithm = OptimizationAlgorithm.GREEDY):
        """
        Initialize the TrainScheduler with railway simulation data.
        
        Args:
            railway_data_path: Path to the railway simulation CSV file
            algorithm: Optimization algorithm to use
        """
        self.logger = self._setup_logger()
        self.algorithm = algorithm
        self.railway_data = self._load_railway_data(railway_data_path)
        
        # Network topology (simplified)
        self.network_topology = self._build_network_topology()
        self.junction_blocks = ["J1_B", "J1_C", "J2_D", "B2", "C2"]
        self.station_blocks = ["A1", "YARD"]
        
        # Optimization parameters
        self.optimization_params = {
            'greedy': {
                'priority_weight': 2.0,
                'delay_weight': 1.5,
                'distance_weight': 1.0,
                'junction_penalty': 3.0
            },
            'particle_swarm': {
                'num_particles': 20,
                'max_iterations': 50,
                'inertia_weight': 0.7,
                'cognitive_param': 1.4,
                'social_param': 1.4
            }
        }
        
        self.logger.info(f"TrainScheduler initialized with {algorithm.value} algorithm")
        self.logger.info(f"Loaded {len(self.railway_data)} records from railway data")
    
    def _setup_logger(self) -> logging.Logger:
        """Setup logger for the scheduler"""
        logger = logging.getLogger('TrainScheduler')
        logger.setLevel(logging.INFO)
        
        if not logger.handlers:
            handler = logging.StreamHandler()
            formatter = logging.Formatter('%(asctime)s - %(name)s - %(levelname)s - %(message)s')
            handler.setFormatter(formatter)
            logger.addHandler(handler)
        
        return logger
    
    def _load_railway_data(self, data_path: str) -> pd.DataFrame:
        """Load and preprocess railway simulation data"""
        try:
            data = pd.read_csv(data_path)
            data['timestamp'] = pd.to_datetime(data['timestamp'])
            
            # Fill NaN values appropriately
            data['current_block'] = data['current_block'].fillna('N/A')
            
            # Handle optional columns gracefully
            if 'delay_reason' in data.columns:
                data['delay_reason'] = data['delay_reason'].fillna('none')
            else:
                data['delay_reason'] = 'none'  # Add default column
                
            # Ensure required columns exist with defaults
            required_columns = {
                'train_id': 'UNKNOWN',
                'current_block': 'N/A',
                'speed_kmh': 0,
                'delay_minutes': 0,
                'priority': 'medium',
                'signal_state': 'green',
                'status': 'active'
            }
            
            for col, default_value in required_columns.items():
                if col not in data.columns:
                    data[col] = default_value
                    self.logger.warning(f"Added missing column '{col}' with default value")
                else:
                    data[col] = data[col].fillna(default_value)
            
            self.logger.info(f"Loaded {len(data)} records from railway data")
            return data
            
        except Exception as e:
            self.logger.error(f"Error loading railway data: {e}")
            raise
    
    def _build_network_topology(self) -> Dict[str, List[str]]:
        """Build network topology from data"""
        # Simplified network topology based on common railway patterns
        topology = {
            "A1": ["J1_B", "J1_C"],
            "J1_B": ["A1", "B2"],
            "J1_C": ["A1", "C2"],
            "B2": ["J1_B", "J2_D"],
            "C2": ["J1_C", "J2_D"],
            "J2_D": ["B2", "C2", "D_E"],
            "D_E": ["J2_D", "E_F"],
            "E_F": ["D_E", "F_G"],
            "F_G": ["E_F"],
            "YARD": ["A1"]
        }
        return topology
    
    def _extract_current_network_state(self, timestamp: str = None) -> NetworkState:
        """Extract current network state from the most recent data"""
        if timestamp:
            recent_data = self.railway_data[self.railway_data['timestamp'] == timestamp]
        else:
            # Get the most recent timestamp
            latest_time = self.railway_data['timestamp'].max()
            recent_data = self.railway_data[self.railway_data['timestamp'] == latest_time]
        
        if recent_data.empty:
            raise ValueError("No data found for the specified timestamp")
        
        # Build current state
        block_occupancy = {}
        signal_states = {}
        train_states = {}
        total_delay = 0
        
        for _, row in recent_data.iterrows():
            train_id = row['train_id']
            
            # Build train state
            train_state = TrainState(
                train_id=train_id,
                current_block=row['current_block'],
                position_in_block=row['position_in_block'],
                speed=row['speed_kmh'],
                delay=row['delay_minutes'],
                priority=row['priority'],
                destination_blocks=self._get_train_route(train_id),
                route_index=0,  # Simplified
                status=row['status']
            )
            train_states[train_id] = train_state
            
            # Update occupancy and signals
            if row['current_block'] != 'N/A':
                block_occupancy[row['current_block']] = train_id
                signal_states[row['current_block']] = row['signal_state']
            
            total_delay += row['delay_minutes']
        
        return NetworkState(
            block_occupancy=block_occupancy,
            signal_states=signal_states,
            train_states=train_states,
            timestamp=str(recent_data.iloc[0]['timestamp']),
            total_system_delay=total_delay
        )
    
    def _get_train_route(self, train_id: str) -> List[str]:
        """Get the typical route for a train based on historical data"""
        train_data = self.railway_data[self.railway_data['train_id'] == train_id]
        route = train_data[train_data['current_block'] != 'N/A']['current_block'].unique().tolist()
        return route if route else ['A1', 'J1_B', 'B2']  # Default route
    
    def generate_optimized_schedule(self, 
                                  current_positions: Dict[str, Dict] = None,
                                  current_delays: Dict[str, int] = None,
                                  time_horizon: int = 30) -> List[ScheduleAction]:
        """
        Generate optimized schedule using the selected algorithm.
        
        Args:
            current_positions: Dictionary of current train positions
            current_delays: Dictionary of current train delays
            time_horizon: Planning horizon in minutes
            
        Returns:
            List of recommended scheduling actions
        """
        self.logger.info(f"Generating optimized schedule using {self.algorithm.value} algorithm")
        
        try:
            # Extract current network state
            network_state = self._extract_current_network_state()
            
            # Override with provided current positions and delays if given
            if current_positions:
                self._update_network_state(network_state, current_positions, current_delays)
            
            # Apply the selected optimization algorithm
            if self.algorithm == OptimizationAlgorithm.GREEDY:
                actions = self._greedy_optimization(network_state, time_horizon)
            elif self.algorithm == OptimizationAlgorithm.PARTICLE_SWARM:
                actions = self._particle_swarm_optimization(network_state, time_horizon)
            else:
                actions = self._greedy_optimization(network_state, time_horizon)  # Fallback
            
            self.logger.info(f"Generated {len(actions)} optimization actions")
            return actions
            
        except Exception as e:
            self.logger.error(f"Error generating optimized schedule: {e}")
            return []
    
    def _update_network_state(self, network_state: NetworkState, 
                            positions: Dict[str, Dict], 
                            delays: Dict[str, int] = None):
        """Update network state with real-time data"""
        for train_id, pos_data in positions.items():
            if train_id in network_state.train_states:
                train_state = network_state.train_states[train_id]
                train_state.current_block = pos_data.get('block', train_state.current_block)
                train_state.position_in_block = pos_data.get('position', train_state.position_in_block)
                train_state.speed = pos_data.get('speed', train_state.speed)
                
                if delays and train_id in delays:
                    train_state.delay = delays[train_id]
    
    def _greedy_optimization(self, network_state: NetworkState, time_horizon: int) -> List[ScheduleAction]:
        """
        Greedy optimization algorithm focusing on immediate delay reduction.
        """
        actions = []
        params = self.optimization_params['greedy']
        
        # Sort trains by priority and delay (higher priority and delay first)
        trains_by_priority = sorted(
            network_state.train_states.values(),
            key=lambda t: (
                self._get_priority_value(t.priority),
                t.delay,
                -t.speed if t.speed > 0 else 0
            ),
            reverse=True
        )
        
        processed_blocks = set()
        
        for train in trains_by_priority:
            if train.current_block == 'N/A' or train.status != 'active':
                continue
            
            # Calculate train score for priority
            train_score = self._calculate_train_score(train, params)
            
            # Determine optimal action for this train
            action = self._determine_optimal_action(
                train, network_state, processed_blocks, train_score
            )
            
            if action:
                actions.append(action)
                if action.target_block:
                    processed_blocks.add(action.target_block)
        
        # Add signal optimization actions
        signal_actions = self._optimize_signals(network_state, processed_blocks)
        actions.extend(signal_actions)
        
        return actions
    
    def _particle_swarm_optimization(self, network_state: NetworkState, 
                                   time_horizon: int) -> List[ScheduleAction]:
        """
        Simplified Particle Swarm Optimization for train scheduling.
        """
        params = self.optimization_params['particle_swarm']
        num_particles = params['num_particles']
        max_iterations = params['max_iterations']
        
        # Initialize particles
        particles = self._initialize_particles(network_state, num_particles)
        global_best = None
        global_best_fitness = float('inf')
        
        for iteration in range(max_iterations):
            for particle in particles:
                # Evaluate fitness
                fitness = self._evaluate_particle_fitness(particle, network_state)
                
                # Update personal best
                if fitness < particle['best_fitness']:
                    particle['best_fitness'] = fitness
                    particle['best_position'] = particle['position'].copy()
                
                # Update global best
                if fitness < global_best_fitness:
                    global_best_fitness = fitness
                    global_best = particle['position'].copy()
            
            # Update particle velocities and positions
            for particle in particles:
                self._update_particle(particle, global_best, params)
        
        # Convert best solution to actions
        actions = self._convert_solution_to_actions(global_best, network_state)
        
        self.logger.info(f"PSO completed after {max_iterations} iterations")
        self.logger.info(f"Best fitness achieved: {global_best_fitness:.2f}")
        
        return actions
    
    def _initialize_particles(self, network_state: NetworkState, num_particles: int) -> List[Dict]:
        """Initialize PSO particles"""
        particles = []
        trains = list(network_state.train_states.keys())
        
        for _ in range(num_particles):
            # Each particle represents a scheduling solution
            position = {}
            for train_id in trains:
                position[train_id] = {
                    'action': random.choice(['proceed', 'hold', 'slow']),
                    'priority_boost': random.uniform(0, 1),
                    'speed_factor': random.uniform(0.5, 1.5),
                    'hold_time': random.randint(0, 10)
                }
            
            particle = {
                'position': position,
                'velocity': {train_id: random.uniform(-1, 1) for train_id in trains},
                'best_position': position.copy(),
                'best_fitness': float('inf')
            }
            particles.append(particle)
        
        return particles
    
    def _evaluate_particle_fitness(self, particle: Dict, network_state: NetworkState) -> float:
        """Evaluate the fitness of a particle (lower is better)"""
        total_fitness = 0
        
        for train_id, decision in particle['position'].items():
            if train_id not in network_state.train_states:
                continue
                
            train = network_state.train_states[train_id]
            
            # Penalty for high delays
            total_fitness += train.delay * 10
            
            # Penalty for holding high-priority trains
            if decision['action'] == 'hold' and train.priority == 'high':
                total_fitness += 50
            
            # Reward for speeding up delayed trains
            if train.delay > 0 and decision['action'] == 'proceed':
                total_fitness -= 20
            
            # Junction conflict penalty
            if train.current_block in self.junction_blocks:
                conflicting_trains = self._count_conflicting_trains(train, network_state)
                total_fitness += conflicting_trains * 15
        
        return total_fitness
    
    def _update_particle(self, particle: Dict, global_best: Dict, params: Dict):
        """Update particle velocity and position"""
        inertia = params['inertia_weight']
        c1 = params['cognitive_param']
        c2 = params['social_param']
        
        for train_id in particle['velocity'].keys():
            # Simplified velocity update
            r1, r2 = random.random(), random.random()
            
            cognitive = c1 * r1 * (particle['best_position'][train_id]['speed_factor'] - 
                                 particle['position'][train_id]['speed_factor'])
            social = c2 * r2 * (global_best[train_id]['speed_factor'] - 
                              particle['position'][train_id]['speed_factor'])
            
            particle['velocity'][train_id] = (inertia * particle['velocity'][train_id] + 
                                            cognitive + social)
            
            # Update position
            particle['position'][train_id]['speed_factor'] += particle['velocity'][train_id]
            particle['position'][train_id]['speed_factor'] = max(0.1, 
                                                              min(2.0, particle['position'][train_id]['speed_factor']))
    
    def _convert_solution_to_actions(self, solution: Dict, 
                                   network_state: NetworkState) -> List[ScheduleAction]:
        """Convert PSO solution to scheduling actions"""
        actions = []
        
        for train_id, decision in solution.items():
            if train_id not in network_state.train_states:
                continue
            
            train = network_state.train_states[train_id]
            
            if decision['action'] == 'proceed':
                action = ScheduleAction(
                    train_id=train_id,
                    action_type='proceed',
                    recommended_speed=train.speed * decision['speed_factor'],
                    reason='PSO optimization - proceed to reduce delay',
                    expected_delay_reduction=max(0, train.delay * 0.1)
                )
            elif decision['action'] == 'hold':
                action = ScheduleAction(
                    train_id=train_id,
                    action_type='hold',
                    hold_duration=int(decision['hold_time']),
                    reason='PSO optimization - hold to avoid conflicts',
                    expected_delay_reduction=0
                )
            else:  # slow
                action = ScheduleAction(
                    train_id=train_id,
                    action_type='slow',
                    recommended_speed=train.speed * 0.7,
                    reason='PSO optimization - reduce speed for safety',
                    expected_delay_reduction=max(0, train.delay * 0.05)
                )
            
            actions.append(action)
        
        return actions
    
    def _get_priority_value(self, priority: str) -> int:
        """Convert priority string to numeric value"""
        priority_map = {'high': 3, 'medium': 2, 'low': 1}
        return priority_map.get(priority, 0)
    
    def _calculate_train_score(self, train: TrainState, params: Dict) -> float:
        """Calculate priority score for train scheduling"""
        priority_score = self._get_priority_value(train.priority) * params['priority_weight']
        delay_score = train.delay * params['delay_weight']
        speed_score = (100 - train.speed) * params['distance_weight'] / 100
        
        # Junction penalty
        junction_penalty = params['junction_penalty'] if train.current_block in self.junction_blocks else 0
        
        return priority_score + delay_score + speed_score + junction_penalty
    
    def _determine_optimal_action(self, train: TrainState, network_state: NetworkState,
                                processed_blocks: set, train_score: float) -> Optional[ScheduleAction]:
        """Determine the optimal action for a specific train"""
        
        # High-priority train with significant delay
        if train.priority == 'high' and train.delay > 10:
            return ScheduleAction(
                train_id=train.train_id,
                action_type='priority_override',
                recommended_speed=min(train.speed * 1.2, 160),
                reason=f'High priority train with {train.delay}min delay',
                expected_delay_reduction=train.delay * 0.3
            )
        
        # Train stopped at junction - check for conflicts
        if train.current_block in self.junction_blocks and train.speed == 0:
            conflicting_trains = self._count_conflicting_trains(train, network_state)
            
            if conflicting_trains == 0:
                return ScheduleAction(
                    train_id=train.train_id,
                    action_type='proceed',
                    recommended_speed=80,
                    target_block=self._get_next_block(train),
                    reason='Clear junction - proceed',
                    expected_delay_reduction=min(train.delay * 0.5, 10)
                )
            else:
                # Hold lower priority trains
                if train.priority == 'low':
                    return ScheduleAction(
                        train_id=train.train_id,
                        action_type='hold',
                        hold_duration=5,
                        reason=f'Junction conflict with {conflicting_trains} trains',
                        expected_delay_reduction=0
                    )
        
        # Train with excessive delay
        if train.delay > 20:
            return ScheduleAction(
                train_id=train.train_id,
                action_type='proceed',
                recommended_speed=min(train.speed * 1.1, 120),
                reason=f'Excessive delay: {train.delay}min',
                expected_delay_reduction=train.delay * 0.2
            )
        
        # Default: maintain current operation
        if train.speed > 0:
            return ScheduleAction(
                train_id=train.train_id,
                action_type='proceed',
                recommended_speed=train.speed,
                reason='Maintain current operation',
                expected_delay_reduction=0
            )
        
        return None
    
    def _count_conflicting_trains(self, train: TrainState, network_state: NetworkState) -> int:
        """Count trains that may conflict with the given train"""
        conflicts = 0
        current_block = train.current_block
        
        if current_block not in self.network_topology:
            return 0
        
        # Check adjacent blocks
        for adjacent_block in self.network_topology[current_block]:
            if adjacent_block in network_state.block_occupancy:
                other_train_id = network_state.block_occupancy[adjacent_block]
                if other_train_id != train.train_id:
                    conflicts += 1
        
        return conflicts
    
    def _get_next_block(self, train: TrainState) -> Optional[str]:
        """Get the next block in the train's route"""
        if not train.destination_blocks or train.route_index >= len(train.destination_blocks) - 1:
            return None
        return train.destination_blocks[train.route_index + 1]
    
    def _optimize_signals(self, network_state: NetworkState, processed_blocks: set) -> List[ScheduleAction]:
        """Generate signal optimization actions"""
        signal_actions = []
        
        for block_id, signal_state in network_state.signal_states.items():
            if block_id in processed_blocks:
                continue
            
            # If block is unoccupied but signal is red, suggest clearing it
            if block_id not in network_state.block_occupancy and signal_state == 'red':
                signal_actions.append(ScheduleAction(
                    train_id='SYSTEM',
                    action_type='signal_change',
                    target_block=block_id,
                    reason='Clear signal for unoccupied block',
                    expected_delay_reduction=5.0
                ))
        
        return signal_actions
    
    def evaluate_schedule_performance(self, actions: List[ScheduleAction]) -> Dict[str, float]:
        """Evaluate the expected performance of a schedule"""
        total_delay_reduction = sum(
            action.expected_delay_reduction or 0 for action in actions
        )
        
        action_counts = {}
        for action in actions:
            action_counts[action.action_type] = action_counts.get(action.action_type, 0) + 1
        
        performance_metrics = {
            'total_expected_delay_reduction': total_delay_reduction,
            'num_actions': len(actions),
            'proceed_actions': action_counts.get('proceed', 0),
            'hold_actions': action_counts.get('hold', 0),
            'priority_overrides': action_counts.get('priority_override', 0),
            'signal_changes': action_counts.get('signal_change', 0),
            'efficiency_score': total_delay_reduction / len(actions) if actions else 0
        }
        
        return performance_metrics
    
    def export_schedule(self, actions: List[ScheduleAction], output_path: str):
        """Export schedule actions to JSON file"""
        actions_data = []
        for action in actions:
            actions_data.append({
                'train_id': action.train_id,
                'action_type': action.action_type,
                'target_block': action.target_block,
                'recommended_speed': action.recommended_speed,
                'hold_duration': action.hold_duration,
                'priority_adjustment': action.priority_adjustment,
                'reason': action.reason,
                'expected_delay_reduction': action.expected_delay_reduction
            })
        
        output_file = Path(output_path)
        output_file.parent.mkdir(parents=True, exist_ok=True)
        
        with open(output_file, 'w') as f:
            json.dump(actions_data, f, indent=2)
        
        self.logger.info(f"Schedule exported to {output_path}")

def main():
    """Demonstration of the TrainScheduler class"""
    print("="*80)
    print("TRAIN SCHEDULER DEMONSTRATION")
    print("="*80)
    
    # Initialize scheduler with different algorithms
    csv_path = "data/simulation/railway_simulation.csv"
    
    if not Path(csv_path).exists():
        print(f"Railway data file not found: {csv_path}")
        print("Please run the simulation first to generate data.")
        return
    
    # Test Greedy Algorithm
    print("\n🔄 Testing Greedy Optimization Algorithm...")
    scheduler_greedy = TrainScheduler(csv_path, OptimizationAlgorithm.GREEDY)
    
    greedy_actions = scheduler_greedy.generate_optimized_schedule(time_horizon=30)
    greedy_performance = scheduler_greedy.evaluate_schedule_performance(greedy_actions)
    
    print(f"Greedy Algorithm Results:")
    print(f"  Actions generated: {greedy_performance['num_actions']}")
    print(f"  Expected delay reduction: {greedy_performance['total_expected_delay_reduction']:.1f} minutes")
    print(f"  Efficiency score: {greedy_performance['efficiency_score']:.2f}")
    
    # Test Particle Swarm Optimization
    print("\n🔄 Testing Particle Swarm Optimization Algorithm...")
    scheduler_pso = TrainScheduler(csv_path, OptimizationAlgorithm.PARTICLE_SWARM)
    
    pso_actions = scheduler_pso.generate_optimized_schedule(time_horizon=30)
    pso_performance = scheduler_pso.evaluate_schedule_performance(pso_actions)
    
    print(f"PSO Algorithm Results:")
    print(f"  Actions generated: {pso_performance['num_actions']}")
    print(f"  Expected delay reduction: {pso_performance['total_expected_delay_reduction']:.1f} minutes")
    print(f"  Efficiency score: {pso_performance['efficiency_score']:.2f}")
    
    # Export schedules
    scheduler_greedy.export_schedule(greedy_actions, "data/schedules/greedy_schedule.json")
    scheduler_pso.export_schedule(pso_actions, "data/schedules/pso_schedule.json")
    
    # Show sample actions
    print("\n📋 Sample Optimization Actions:")
    print("-" * 50)
    for action in (greedy_actions + pso_actions)[:5]:
        print(f"Train {action.train_id}: {action.action_type}")
        print(f"  Reason: {action.reason}")
        if action.expected_delay_reduction:
            print(f"  Expected delay reduction: {action.expected_delay_reduction:.1f} min")
        print()
    
    print("="*80)
    print("TrainScheduler demonstration completed!")
    print("Schedule files saved to data/schedules/")
    print("="*80)

if __name__ == "__main__":
    main()
