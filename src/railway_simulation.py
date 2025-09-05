"""
Railway Network Simulation Module

This module simulates a simplified railway network with multiple trains,
signal systems, track block occupancy, and realistic operational constraints.
"""

import csv
import random
import time
from datetime import datetime, timedelta
from dataclasses import dataclass
from typing import Dict, List, Optional, Tuple
from enum import Enum
from pathlib import Path
import logging
import threading
import queue

class SignalState(Enum):
    """Signal states for railway blocks"""
    GREEN = "green"
    RED = "red"
    YELLOW = "yellow"

class TrainPriority(Enum):
    """Train priority levels"""
    HIGH = "high"      # Express trains
    MEDIUM = "medium"  # Regular passenger
    LOW = "low"        # Freight trains

@dataclass
class TrackBlock:
    """Represents a track block/segment"""
    block_id: str
    length: float  # in km
    max_speed: int  # in km/h
    is_occupied: bool = False
    signal_state: SignalState = SignalState.GREEN
    occupying_train: Optional[str] = None

@dataclass
class Train:
    """Represents a train in the simulation"""
    train_id: str
    priority: TrainPriority
    max_speed: int  # km/h
    current_speed: int = 0
    current_block: Optional[str] = None
    position_in_block: float = 0.0  # position within current block (0.0 to 1.0)
    destination_blocks: List[str] = None  # planned route
    current_route_index: int = 0
    total_delay: int = 0  # minutes
    last_delay_reason: str = ""
    status: str = "active"  # active, stopped, completed

class RailwaySimulation:
    """Main railway network simulation class"""
    
    def __init__(self, config_file: str = None):
        """Initialize the railway simulation"""
        self.logger = self._setup_logger()
        self.simulation_start_time = datetime.now()
        self.current_sim_time = self.simulation_start_time
        self.time_acceleration = 1  # 1 real second = 1 simulated minute
        
        # Network components
        self.track_blocks: Dict[str, TrackBlock] = {}
        self.trains: Dict[str, Train] = {}
        self.signals: Dict[str, SignalState] = {}
        
        # Simulation parameters
        self.min_headway = 3  # minutes between trains
        self.signal_change_probability = 0.02  # probability per minute
        self.delay_probability = 0.05  # probability of unexpected delay
        
        # Output configuration
        self.output_file = Path("data/simulation/railway_simulation.csv")
        self.output_queue = queue.Queue()
        self.is_running = False
        
        self._initialize_network()
        self._initialize_trains()
        self._setup_csv_output()
    
    def _setup_logger(self) -> logging.Logger:
        """Setup simulation logger"""
        logger = logging.getLogger('RailwaySimulation')
        logger.setLevel(logging.INFO)
        
        if not logger.handlers:
            handler = logging.StreamHandler()
            formatter = logging.Formatter(
                '%(asctime)s - %(name)s - %(levelname)s - %(message)s'
            )
            handler.setFormatter(formatter)
            logger.addHandler(handler)
        
        return logger
    
    def _initialize_network(self):
        """Initialize the railway network with track blocks"""
        # Create a simple linear network with branches
        network_layout = [
            ("A1", 5.0, 120),  # Station A to Junction 1
            ("J1_B", 8.0, 100),  # Junction 1 to Station B
            ("J1_C", 12.0, 80),   # Junction 1 to Station C  
            ("B2", 6.0, 120),   # Station B to Junction 2
            ("C2", 10.0, 100),  # Station C to Junction 2
            ("J2_D", 15.0, 160), # Junction 2 to Station D
            ("D_E", 20.0, 140),  # Station D to Station E
            ("E_F", 18.0, 120),  # Station E to Station F
            ("F_G", 10.0, 100),  # Station F to Station G
            ("YARD", 5.0, 50),   # Yard tracks
        ]
        
        for block_id, length, max_speed in network_layout:
            self.track_blocks[block_id] = TrackBlock(
                block_id=block_id,
                length=length,
                max_speed=max_speed
            )
        
        self.logger.info(f"Initialized railway network with {len(self.track_blocks)} track blocks")
    
    def _initialize_trains(self):
        """Initialize trains with different priorities and routes"""
        train_configs = [
            # Express trains (high priority)
            ("EXP001", TrainPriority.HIGH, 160, ["A1", "J1_B", "B2", "J2_D", "D_E", "E_F"]),
            ("EXP002", TrainPriority.HIGH, 160, ["F_G", "E_F", "D_E", "J2_D", "C2", "J1_C"]),
            
            # Regular passenger trains (medium priority)
            ("PASS101", TrainPriority.MEDIUM, 120, ["A1", "J1_C", "C2", "J2_D"]),
            ("PASS102", TrainPriority.MEDIUM, 120, ["J2_D", "D_E", "E_F", "F_G"]),
            ("PASS103", TrainPriority.MEDIUM, 120, ["YARD", "A1", "J1_B", "B2"]),
            
            # Freight trains (low priority)
            ("FRT501", TrainPriority.LOW, 80, ["YARD", "A1", "J1_B", "B2", "J2_D", "D_E"]),
            ("FRT502", TrainPriority.LOW, 80, ["E_F", "D_E", "J2_D", "B2", "J1_B", "A1", "YARD"]),
        ]
        
        for train_id, priority, max_speed, route in train_configs:
            self.trains[train_id] = Train(
                train_id=train_id,
                priority=priority,
                max_speed=max_speed,
                destination_blocks=route,
                current_block=route[0],
                current_speed=0
            )
            
            # Place train at start of first block if available
            start_block = route[0]
            if not self.track_blocks[start_block].is_occupied:
                self.track_blocks[start_block].is_occupied = True
                self.track_blocks[start_block].occupying_train = train_id
                self.track_blocks[start_block].signal_state = SignalState.RED
            else:
                # If block is occupied, place train in waiting status
                self.trains[train_id].current_block = None
                self.trains[train_id].status = "waiting"
        
        self.logger.info(f"Initialized {len(self.trains)} trains")
        
        # Clear some blocks initially to allow movement
        self._initialize_signal_states()
    
    def _setup_csv_output(self):
        """Setup CSV file for simulation output"""
        self.output_file.parent.mkdir(parents=True, exist_ok=True)
        
        # Write CSV header
        with open(self.output_file, 'w', newline='') as csvfile:
            fieldnames = [
                'timestamp', 'sim_minute', 'train_id', 'current_block', 
                'speed_kmh', 'position_in_block', 'signal_state', 
                'delay_minutes', 'delay_reason', 'priority', 'status'
            ]
            writer = csv.DictWriter(csvfile, fieldnames=fieldnames)
            writer.writeheader()
        
        self.logger.info(f"CSV output file initialized: {self.output_file}")
    
    def _initialize_signal_states(self):
        """Initialize signal states to allow initial movement"""
        # Set unoccupied blocks to green initially
        for block_id, block in self.track_blocks.items():
            if not block.is_occupied:
                block.signal_state = SignalState.GREEN
    
    def _update_signals(self):
        """Update signal states based on track occupancy and random events"""
        for block_id, block in self.track_blocks.items():
            # Basic signal logic: red if occupied, green otherwise
            if block.is_occupied:
                block.signal_state = SignalState.RED
            else:
                # Random signal changes (maintenance, technical issues)
                if random.random() < self.signal_change_probability:
                    if block.signal_state == SignalState.GREEN:
                        block.signal_state = random.choice([SignalState.RED, SignalState.YELLOW])
                        self.logger.info(f"Signal at {block_id} changed to {block.signal_state.value} (maintenance)")
                    elif block.signal_state == SignalState.RED:
                        if random.random() < 0.7:  # 70% chance to clear
                            block.signal_state = SignalState.GREEN
                    elif block.signal_state == SignalState.YELLOW:
                        block.signal_state = SignalState.GREEN
                else:
                    # Normal operation: clear red signals for unoccupied blocks
                    if block.signal_state == SignalState.RED:
                        block.signal_state = SignalState.GREEN
    
    def _check_next_block_available(self, train: Train) -> bool:
        """Check if the next block in train's route is available"""
        if train.current_route_index + 1 >= len(train.destination_blocks):
            return False
        
        next_block_id = train.destination_blocks[train.current_route_index + 1]
        next_block = self.track_blocks[next_block_id]
        
        return (not next_block.is_occupied and 
                next_block.signal_state == SignalState.GREEN)
    
    def _move_train_to_next_block(self, train: Train):
        """Move train to the next block in its route"""
        # Clear current block
        if train.current_block:
            current_block = self.track_blocks[train.current_block]
            current_block.is_occupied = False
            current_block.occupying_train = None
        
        # Move to next block
        train.current_route_index += 1
        if train.current_route_index < len(train.destination_blocks):
            train.current_block = train.destination_blocks[train.current_route_index]
            train.position_in_block = 0.0
            
            # Occupy new block
            new_block = self.track_blocks[train.current_block]
            new_block.is_occupied = True
            new_block.occupying_train = train.train_id
        else:
            # Train completed route
            train.status = "completed"
            train.current_block = None
    
    def _update_train_position(self, train: Train):
        """Update train position and speed"""
        if train.status == "completed":
            return
            
        # Handle waiting trains (not yet on track)
        if train.status == "waiting":
            start_block_id = train.destination_blocks[0]
            start_block = self.track_blocks[start_block_id]
            if not start_block.is_occupied and start_block.signal_state == SignalState.GREEN:
                # Place train on track
                train.current_block = start_block_id
                train.status = "active"
                train.position_in_block = 0.0
                start_block.is_occupied = True
                start_block.occupying_train = train.train_id
                start_block.signal_state = SignalState.RED
                self.logger.info(f"Train {train.train_id} entered track at {start_block_id}")
            return
        
        if train.status != "active" or not train.current_block:
            return
        
        current_block = self.track_blocks[train.current_block]
        
        # Check for unexpected delays
        if random.random() < self.delay_probability:
            delay_reasons = [
                "signal_failure", "track_maintenance", "weather", 
                "mechanical_issue", "passenger_incident", "wildlife"
            ]
            train.last_delay_reason = random.choice(delay_reasons)
            delay_time = random.randint(1, 10)  # 1-10 minutes
            train.total_delay += delay_time
            train.current_speed = 0
            self.logger.info(f"Train {train.train_id} delayed by {delay_time} min: {train.last_delay_reason}")
            return
        
        # Check signal state and block availability
        if current_block.signal_state == SignalState.RED:
            train.current_speed = 0
            train.last_delay_reason = "red_signal"
            return
        elif current_block.signal_state == SignalState.YELLOW:
            # Slow down for yellow signal
            train.current_speed = min(train.current_speed, 30)
        else:
            # Green signal - normal operation
            # Consider priority for speed adjustment
            speed_multiplier = {
                TrainPriority.HIGH: 1.0,
                TrainPriority.MEDIUM: 0.9,
                TrainPriority.LOW: 0.8
            }
            
            max_allowed_speed = min(
                train.max_speed * speed_multiplier[train.priority],
                current_block.max_speed
            )
            
            # Accelerate towards max speed
            if train.current_speed < max_allowed_speed:
                train.current_speed = min(train.current_speed + 10, max_allowed_speed)
        
        # Update position based on speed (convert to position within block)
        if train.current_speed > 0:
            # Distance = speed * time (1 minute) converted to block position
            distance_km = train.current_speed / 60  # km per minute
            position_change = distance_km / current_block.length
            train.position_in_block += position_change
            
            # Check if train should move to next block
            if train.position_in_block >= 1.0:
                if self._check_next_block_available(train):
                    self._move_train_to_next_block(train)
                else:
                    # Wait at block boundary
                    train.position_in_block = 1.0
                    train.current_speed = 0
                    train.last_delay_reason = "waiting_next_block"
    
    def _log_simulation_data(self, sim_minute: int):
        """Log current simulation state to CSV"""
        rows_to_write = []
        
        for train in self.trains.values():
            current_block = train.current_block if train.current_block else "N/A"
            signal_state = "N/A"
            
            if train.current_block and train.current_block in self.track_blocks:
                signal_state = self.track_blocks[train.current_block].signal_state.value
            
            row_data = {
                'timestamp': self.current_sim_time.strftime('%Y-%m-%d %H:%M:%S'),
                'sim_minute': sim_minute,
                'train_id': train.train_id,
                'current_block': current_block,
                'speed_kmh': train.current_speed,
                'position_in_block': round(train.position_in_block, 3),
                'signal_state': signal_state,
                'delay_minutes': train.total_delay,
                'delay_reason': train.last_delay_reason,
                'priority': train.priority.value,
                'status': train.status
            }
            rows_to_write.append(row_data)
        
        # Write to CSV file
        with open(self.output_file, 'a', newline='') as csvfile:
            fieldnames = [
                'timestamp', 'sim_minute', 'train_id', 'current_block', 
                'speed_kmh', 'position_in_block', 'signal_state', 
                'delay_minutes', 'delay_reason', 'priority', 'status'
            ]
            writer = csv.DictWriter(csvfile, fieldnames=fieldnames)
            writer.writerows(rows_to_write)
    
    def run_simulation(self, duration_minutes: int = 120):
        """Run the railway simulation for specified duration"""
        self.is_running = True
        self.logger.info(f"Starting railway simulation for {duration_minutes} minutes")
        
        try:
            for sim_minute in range(duration_minutes):
                if not self.is_running:
                    break
                
                # Update simulation time
                self.current_sim_time = self.simulation_start_time + timedelta(minutes=sim_minute)
                
                # Update signal states
                self._update_signals()
                
                # Update all trains
                for train in self.trains.values():
                    self._update_train_position(train)
                
                # Log simulation data
                self._log_simulation_data(sim_minute)
                
                # Progress logging every 10 minutes
                if sim_minute % 10 == 0:
                    active_trains = sum(1 for t in self.trains.values() if t.status == "active")
                    self.logger.info(f"Simulation minute {sim_minute}: {active_trains} active trains")
                
                # Sleep to control simulation speed
                time.sleep(1.0 / self.time_acceleration)
            
            self.logger.info("Simulation completed successfully")
            
        except KeyboardInterrupt:
            self.logger.info("Simulation interrupted by user")
        except Exception as e:
            self.logger.error(f"Simulation error: {str(e)}")
            raise
        finally:
            self.is_running = False
    
    def stop_simulation(self):
        """Stop the simulation"""
        self.is_running = False
        self.logger.info("Simulation stop requested")
    
    def get_simulation_summary(self) -> Dict:
        """Get simulation summary statistics"""
        total_delays = sum(train.total_delay for train in self.trains.values())
        completed_trains = sum(1 for train in self.trains.values() if train.status == "completed")
        
        return {
            'total_trains': len(self.trains),
            'completed_trains': completed_trains,
            'total_delays_minutes': total_delays,
            'average_delay_per_train': total_delays / len(self.trains) if self.trains else 0,
            'output_file': str(self.output_file),
            'simulation_duration': (self.current_sim_time - self.simulation_start_time).total_seconds() / 60
        }

def main():
    """Main function to run the railway simulation"""
    simulation = RailwaySimulation()
    
    try:
        # Run simulation for 2 hours (120 minutes)
        simulation.run_simulation(duration_minutes=120)
        
        # Print summary
        summary = simulation.get_simulation_summary()
        print("\n" + "="*50)
        print("SIMULATION SUMMARY")
        print("="*50)
        for key, value in summary.items():
            print(f"{key}: {value}")
        print("="*50)
        
    except Exception as e:
        print(f"Simulation failed: {str(e)}")
        raise

if __name__ == "__main__":
    main()
