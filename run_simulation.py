"""
Quick Start Script for Railway Simulation

This script provides an easy way to run the railway simulation
with different configurations and scenarios.
"""

import sys
import os
from pathlib import Path

# Add src directory to path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), 'src'))

from src.railway_simulation import RailwaySimulation
from src.simulation_analyzer import SimulationAnalyzer
import argparse

def run_quick_simulation(duration: int = 60):
    """Run a quick simulation for testing"""
    print(f"Starting railway simulation for {duration} minutes...")
    
    simulation = RailwaySimulation()
    simulation.time_acceleration = 10  # Speed up for demo
    
    try:
        simulation.run_simulation(duration_minutes=duration)
        
        # Show summary
        summary = simulation.get_simulation_summary()
        print("\n" + "="*60)
        print("SIMULATION COMPLETED SUCCESSFULLY")
        print("="*60)
        print(f"Total trains: {summary['total_trains']}")
        print(f"Completed trains: {summary['completed_trains']}")
        print(f"Total delays: {summary['total_delays_minutes']} minutes")
        print(f"Average delay per train: {summary['average_delay_per_train']:.2f} minutes")
        print(f"Output file: {summary['output_file']}")
        print("="*60)
        
        return True
        
    except Exception as e:
        print(f"Simulation failed: {str(e)}")
        return False

def analyze_results():
    """Analyze simulation results"""
    csv_file = "data/simulation/railway_simulation.csv"
    
    if not Path(csv_file).exists():
        print(f"No simulation data found at {csv_file}")
        print("Run the simulation first using: python run_simulation.py --simulate")
        return False
    
    print("Analyzing simulation results...")
    
    try:
        analyzer = SimulationAnalyzer(csv_file)
        
        # Generate summary report
        summary = analyzer.generate_summary_report()
        
        print("\n" + "="*60)
        print("SIMULATION ANALYSIS RESULTS")
        print("="*60)
        print(f"Total records: {summary['total_records']}")
        print(f"Unique trains: {summary['unique_trains']}")
        print(f"Simulation duration: {summary['simulation_duration_minutes']} minutes")
        print(f"Total delay events: {summary['total_delays']}")
        print(f"Average delay: {summary['average_delay']:.2f} minutes")
        print(f"Maximum delay: {summary['max_delay']} minutes")
        print(f"Average speed: {summary['average_speed']:.2f} km/h")
        
        print("\nDelay reasons:")
        for reason, count in summary['delay_reasons'].items():
            print(f"  {reason}: {count}")
        
        # Create visualizations
        analyzer.create_visualizations()
        analyzer.export_summary_report()
        
        print("\nDetailed analysis saved to data/analysis/ directory")
        print("="*60)
        
        return True
        
    except Exception as e:
        print(f"Analysis failed: {str(e)}")
        return False

def main():
    """Main function with command line interface"""
    parser = argparse.ArgumentParser(description='Railway Traffic Simulation')
    parser.add_argument('--simulate', action='store_true', 
                       help='Run the railway simulation')
    parser.add_argument('--analyze', action='store_true',
                       help='Analyze simulation results')
    parser.add_argument('--duration', type=int, default=60,
                       help='Simulation duration in minutes (default: 60)')
    parser.add_argument('--both', action='store_true',
                       help='Run simulation and then analyze results')
    
    args = parser.parse_args()
    
    if args.both:
        print("Running simulation and analysis...")
        if run_quick_simulation(args.duration):
            analyze_results()
    elif args.simulate:
        run_quick_simulation(args.duration)
    elif args.analyze:
        analyze_results()
    else:
        print("Railway Traffic Simulation System")
        print("Usage:")
        print("  python run_simulation.py --simulate [--duration MINUTES]")
        print("  python run_simulation.py --analyze")
        print("  python run_simulation.py --both [--duration MINUTES]")
        print("\nExample:")
        print("  python run_simulation.py --both --duration 120")

if __name__ == "__main__":
    main()
