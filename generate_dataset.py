"""
Enhanced Railway Simulation for Dataset Generation

This script generates comprehensive railway simulation data with realistic scenarios
including busy junctions, priority-based operations, and various delay types.
"""

import sys
import os
from pathlib import Path

# Add src directory to path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), 'src'))

from src.railway_simulation import RailwaySimulation, Train, TrainPriority, TrackBlock, SignalState
import random
import time
from datetime import datetime, timedelta

class EnhancedRailwaySimulation(RailwaySimulation):
    """Enhanced simulation with more realistic scenarios"""
    
    def __init__(self):
        super().__init__()
        # Override some parameters for better data generation
        self.delay_probability = 0.08  # Higher probability for more interesting data
        self.signal_change_probability = 0.05  # More signal changes
        self.time_acceleration = 50  # Much faster for data generation
        
        # Add more trains for busier network
        self._add_additional_trains()
        
        # Track scenario events
        self.scenario_events = []
    
    def _add_additional_trains(self):
        """Add more trains to create busier scenarios"""
        additional_trains = [
            # More express trains
            ("EXP003", TrainPriority.HIGH, 160, ["YARD", "A1", "J1_B", "B2", "J2_D", "D_E", "E_F", "F_G"]),
            ("EXP004", TrainPriority.HIGH, 160, ["F_G", "E_F", "D_E", "J2_D", "B2", "J1_B", "A1"]),
            
            # More passenger trains
            ("PASS104", TrainPriority.MEDIUM, 120, ["A1", "J1_B", "B2", "J2_D", "D_E"]),
            ("PASS105", TrainPriority.MEDIUM, 120, ["E_F", "D_E", "J2_D", "C2", "J1_C"]),
            ("PASS106", TrainPriority.MEDIUM, 120, ["J1_C", "C2", "J2_D", "D_E", "E_F"]),
            ("PASS107", TrainPriority.MEDIUM, 120, ["J2_D", "B2", "J1_B", "A1"]),
            
            # More freight trains
            ("FRT503", TrainPriority.LOW, 80, ["YARD", "A1", "J1_C", "C2", "J2_D"]),
            ("FRT504", TrainPriority.LOW, 80, ["D_E", "J2_D", "C2", "J1_C", "A1", "YARD"]),
            ("FRT505", TrainPriority.LOW, 80, ["E_F", "F_G", "E_F", "D_E", "J2_D"]),
            
            # Local/commuter trains
            ("LOCAL01", TrainPriority.MEDIUM, 100, ["A1", "J1_B", "B2"]),
            ("LOCAL02", TrainPriority.MEDIUM, 100, ["B2", "J1_B", "A1"]),
            ("LOCAL03", TrainPriority.MEDIUM, 100, ["J1_C", "C2", "J2_D"]),
        ]
        
        for train_id, priority, max_speed, route in additional_trains:
            self.trains[train_id] = Train(
                train_id=train_id,
                priority=priority,
                max_speed=max_speed,
                destination_blocks=route,
                current_block=None,  # Start all additional trains as waiting
                current_speed=0,
                status="waiting"
            )
        
        self.logger.info(f"Added {len(additional_trains)} additional trains. Total: {len(self.trains)}")
    
    def _simulate_busy_junction_scenario(self, sim_minute: int):
        """Simulate busy junction scenarios with multiple trains competing"""
        junction_blocks = ["J1_B", "J1_C", "J2_D", "B2", "C2"]
        
        for junction in junction_blocks:
            # Find trains approaching this junction
            approaching_trains = []
            for train in self.trains.values():
                if (train.status == "active" and train.current_block and 
                    train.current_route_index + 1 < len(train.destination_blocks)):
                    next_block = train.destination_blocks[train.current_route_index + 1]
                    if next_block == junction:
                        approaching_trains.append(train)
            
            # If multiple trains approaching, create priority-based delays
            if len(approaching_trains) > 1:
                # Sort by priority
                approaching_trains.sort(key=lambda t: (t.priority.value, t.train_id))
                
                # Higher priority trains get preference
                high_priority = [t for t in approaching_trains if t.priority == TrainPriority.HIGH]
                if len(high_priority) > 0 and len(approaching_trains) > 1:
                    # Delay lower priority trains
                    for train in approaching_trains:
                        if train.priority != TrainPriority.HIGH and random.random() < 0.7:
                            delay_time = random.randint(2, 8)
                            train.total_delay += delay_time
                            train.last_delay_reason = "priority_hold"
                            train.current_speed = 0
                            
                            self.scenario_events.append({
                                'minute': sim_minute,
                                'scenario': 'busy_junction',
                                'location': junction,
                                'train_delayed': train.train_id,
                                'delay_reason': 'priority_hold',
                                'delay_minutes': delay_time
                            })
    
    def _simulate_priority_scenarios(self, sim_minute: int):
        """Simulate scenarios where trains are held for higher priority trains"""
        for train in self.trains.values():
            if train.status != "active" or not train.current_block:
                continue
            
            # Check if there's a higher priority train nearby
            current_block = self.track_blocks[train.current_block]
            
            # Look for higher priority trains in adjacent blocks
            for other_train in self.trains.values():
                if (other_train.train_id != train.train_id and 
                    other_train.status == "active" and 
                    other_train.current_block and
                    other_train.priority.value < train.priority.value):  # Higher priority (lower enum value)
                    
                    # If they're on converging routes, delay the lower priority train
                    if self._trains_on_converging_paths(train, other_train):
                        if random.random() < 0.4:  # 40% chance
                            delay_time = random.randint(3, 12)
                            train.total_delay += delay_time
                            train.last_delay_reason = f"priority_yield_{other_train.train_id}"
                            train.current_speed = 0
                            
                            self.scenario_events.append({
                                'minute': sim_minute,
                                'scenario': 'priority_yield',
                                'train_delayed': train.train_id,
                                'train_priority': other_train.train_id,
                                'delay_reason': train.last_delay_reason,
                                'delay_minutes': delay_time
                            })
    
    def _trains_on_converging_paths(self, train1: Train, train2: Train) -> bool:
        """Check if two trains are on converging paths"""
        # Simple check - if they share any upcoming blocks in their routes
        remaining_blocks_1 = set(train1.destination_blocks[train1.current_route_index:])
        remaining_blocks_2 = set(train2.destination_blocks[train2.current_route_index:])
        return len(remaining_blocks_1.intersection(remaining_blocks_2)) > 0
    
    def _simulate_random_delays(self, sim_minute: int):
        """Enhanced random delay simulation with more variety"""
        delay_scenarios = [
            ("signal_malfunction", 5, 15),  # 5-15 minute delays
            ("track_maintenance", 10, 25),  # 10-25 minute delays
            ("weather_conditions", 3, 12),  # 3-12 minute delays
            ("mechanical_fault", 8, 20),    # 8-20 minute delays
            ("passenger_medical", 5, 10),   # 5-10 minute delays
            ("debris_on_track", 2, 8),      # 2-8 minute delays
            ("power_issue", 15, 30),        # 15-30 minute delays
            ("communication_failure", 5, 12), # 5-12 minute delays
            ("unauthorized_person_on_track", 10, 20),  # 10-20 minute delays
        ]
        
        for train in self.trains.values():
            if train.status == "active" and random.random() < self.delay_probability:
                delay_type, min_delay, max_delay = random.choice(delay_scenarios)
                delay_duration = random.randint(min_delay, max_delay)
                
                train.total_delay += delay_duration
                train.last_delay_reason = delay_type
                train.current_speed = 0
                
                self.scenario_events.append({
                    'minute': sim_minute,
                    'scenario': 'random_delay',
                    'train': train.train_id,
                    'delay_type': delay_type,
                    'delay_minutes': delay_duration,
                    'location': train.current_block
                })
    
    def _simulate_station_operations(self, sim_minute: int):
        """Simulate station dwell times and passenger operations"""
        station_blocks = ["A1", "YARD"]  # Simplified station list
        
        for train in self.trains.values():
            if (train.status == "active" and train.current_block in station_blocks):
                # Random station dwell time
                if random.random() < 0.3:  # 30% chance per minute at station
                    dwell_time = random.randint(2, 8)
                    train.total_delay += dwell_time
                    train.last_delay_reason = f"station_operations_{train.current_block}"
                    train.current_speed = 0
                    
                    self.scenario_events.append({
                        'minute': sim_minute,
                        'scenario': 'station_operations',
                        'train': train.train_id,
                        'station': train.current_block,
                        'dwell_minutes': dwell_time
                    })
    
    def run_enhanced_simulation(self, duration_minutes: int = 120, target_records: int = 1000):
        """Run enhanced simulation to generate comprehensive dataset"""
        self.is_running = True
        self.logger.info(f"Starting enhanced railway simulation for {duration_minutes} minutes")
        self.logger.info(f"Target: {target_records} data points with realistic scenarios")
        
        records_generated = 0
        
        try:
            for sim_minute in range(duration_minutes):
                if not self.is_running:
                    break
                
                # Update simulation time
                self.current_sim_time = self.simulation_start_time + timedelta(minutes=sim_minute)
                
                # Run enhanced scenario simulations
                self._simulate_busy_junction_scenario(sim_minute)
                self._simulate_priority_scenarios(sim_minute)
                self._simulate_random_delays(sim_minute)
                self._simulate_station_operations(sim_minute)
                
                # Update signal states
                self._update_signals()
                
                # Update all trains
                for train in self.trains.values():
                    self._update_train_position(train)
                
                # Log simulation data
                self._log_simulation_data(sim_minute)
                records_generated += len(self.trains)
                
                # Progress logging
                if sim_minute % 20 == 0:
                    active_trains = sum(1 for t in self.trains.values() if t.status == "active")
                    waiting_trains = sum(1 for t in self.trains.values() if t.status == "waiting")
                    self.logger.info(f"Minute {sim_minute}: {records_generated} records, "
                                   f"{active_trains} active, {waiting_trains} waiting trains")
                
                # Check if we've reached target records
                if records_generated >= target_records:
                    self.logger.info(f"Target of {target_records} records reached at minute {sim_minute}")
                
                # Minimal sleep for data generation
                if self.time_acceleration < 100:
                    time.sleep(0.01)
            
            self.logger.info("Enhanced simulation completed successfully")
            self.logger.info(f"Generated {records_generated} data records")
            self.logger.info(f"Recorded {len(self.scenario_events)} special scenario events")
            
            # Save scenario events log
            self._save_scenario_events()
            
        except KeyboardInterrupt:
            self.logger.info("Simulation interrupted by user")
        except Exception as e:
            self.logger.error(f"Simulation error: {str(e)}")
            raise
        finally:
            self.is_running = False
    
    def _save_scenario_events(self):
        """Save detailed scenario events to a separate file"""
        import json
        
        events_file = Path("data/simulation/scenario_events.json")
        with open(events_file, 'w') as f:
            json.dump(self.scenario_events, f, indent=2)
        
        self.logger.info(f"Scenario events saved to {events_file}")

def generate_comprehensive_dataset():
    """Generate a comprehensive railway dataset with realistic scenarios"""
    print("="*80)
    print("COMPREHENSIVE RAILWAY DATASET GENERATION")
    print("="*80)
    print("Generating dataset with realistic scenarios:")
    print("- Busy junction operations")
    print("- Priority-based train holding")
    print("- Random operational delays")
    print("- Station operations")
    print("- Signal system interactions")
    print("="*80)
    
    # Create enhanced simulation
    simulation = EnhancedRailwaySimulation()
    
    print(f"Network: {len(simulation.track_blocks)} track blocks")
    print(f"Trains: {len(simulation.trains)} trains of various priorities")
    print(f"Enhanced delay scenarios and priority operations enabled")
    print()
    
    # Run simulation to generate at least 1000 records
    target_records = 1200  # Generate a bit more than requested
    estimated_duration = max(60, target_records // len(simulation.trains))  # At least 60 minutes
    
    print(f"Running simulation for approximately {estimated_duration} minutes...")
    print(f"Target: {target_records} data points")
    print("This may take a few moments...")
    print()
    
    start_time = datetime.now()
    simulation.run_enhanced_simulation(duration_minutes=estimated_duration, target_records=target_records)
    end_time = datetime.now()
    
    # Show results
    summary = simulation.get_simulation_summary()
    
    print("\n" + "="*80)
    print("DATASET GENERATION COMPLETED")
    print("="*80)
    print(f"Execution time: {(end_time - start_time).total_seconds():.1f} seconds")
    print(f"Total trains: {summary['total_trains']}")
    print(f"Completed journeys: {summary['completed_trains']}")
    print(f"Total system delays: {summary['total_delays_minutes']} minutes")
    print(f"Average delay per train: {summary['average_delay_per_train']:.2f} minutes")
    print(f"Dataset file: {summary['output_file']}")
    
    # Count actual records
    try:
        import pandas as pd
        df = pd.read_csv(summary['output_file'])
        actual_records = len(df)
        print(f"Actual data points generated: {actual_records}")
        
        # Show breakdown by scenario types
        delay_reasons = df[df['delay_minutes'] > 0]['delay_reason'].value_counts()
        print(f"\nDelay scenario breakdown:")
        for reason, count in delay_reasons.head(10).items():
            print(f"  {reason}: {count} occurrences")
        
        # Show train status distribution
        status_dist = df['status'].value_counts()
        print(f"\nTrain status distribution:")
        for status, count in status_dist.items():
            print(f"  {status}: {count} records")
            
        print(f"\nUnique trains in dataset: {df['train_id'].nunique()}")
        print(f"Time range: {df['sim_minute'].min()}-{df['sim_minute'].max()} minutes")
        
    except Exception as e:
        print(f"Note: Could not analyze dataset file: {e}")
    
    print("="*80)
    print("Files generated:")
    print("- data/simulation/railway_simulation.csv (main dataset)")
    print("- data/simulation/scenario_events.json (scenario details)")
    print("\nUse 'python run_simulation.py --analyze' to generate visualizations")
    print("="*80)

if __name__ == "__main__":
    generate_comprehensive_dataset()
