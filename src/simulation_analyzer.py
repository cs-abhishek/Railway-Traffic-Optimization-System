"""
Railway Simulation Analysis Tool

This script provides utilities to analyze and visualize the output
from the railway simulation.
"""

import pandas as pd
import matplotlib.pyplot as plt
import seaborn as sns
from pathlib import Path
import logging
from typing import Dict, List

class SimulationAnalyzer:
    """Class for analyzing railway simulation results"""
    
    def __init__(self, csv_file_path: str):
        """
        Initialize the analyzer
        
        Args:
            csv_file_path: Path to the simulation CSV output file
        """
        self.csv_path = Path(csv_file_path)
        self.data = None
        self.logger = self._setup_logger()
        
        if self.csv_path.exists():
            self.load_data()
        else:
            self.logger.warning(f"CSV file not found: {csv_file_path}")
    
    def _setup_logger(self) -> logging.Logger:
        """Setup logger for analysis"""
        logger = logging.getLogger('SimulationAnalyzer')
        logger.setLevel(logging.INFO)
        
        if not logger.handlers:
            handler = logging.StreamHandler()
            formatter = logging.Formatter('%(asctime)s - %(name)s - %(levelname)s - %(message)s')
            handler.setFormatter(formatter)
            logger.addHandler(handler)
        
        return logger
    
    def load_data(self):
        """Load simulation data from CSV file"""
        try:
            self.data = pd.read_csv(self.csv_path)
            self.data['timestamp'] = pd.to_datetime(self.data['timestamp'])
            self.logger.info(f"Loaded {len(self.data)} records from simulation")
        except Exception as e:
            self.logger.error(f"Error loading data: {str(e)}")
            raise
    
    def generate_summary_report(self) -> Dict:
        """Generate a comprehensive summary report"""
        if self.data is None:
            raise ValueError("No data loaded")
        
        report = {}
        
        # Basic statistics
        report['total_records'] = len(self.data)
        report['unique_trains'] = self.data['train_id'].nunique()
        report['simulation_duration_minutes'] = self.data['sim_minute'].max()
        
        # Delay analysis
        delay_data = self.data[self.data['delay_minutes'] > 0]
        report['total_delays'] = len(delay_data)
        report['average_delay'] = delay_data['delay_minutes'].mean() if len(delay_data) > 0 else 0
        report['max_delay'] = delay_data['delay_minutes'].max() if len(delay_data) > 0 else 0
        
        # Speed analysis
        report['average_speed'] = self.data['speed_kmh'].mean()
        report['max_speed_recorded'] = self.data['speed_kmh'].max()
        
        # Signal analysis
        signal_counts = self.data['signal_state'].value_counts().to_dict()
        report['signal_state_distribution'] = signal_counts
        
        # Priority analysis
        priority_stats = self.data.groupby('priority').agg({
            'delay_minutes': ['mean', 'max', 'sum'],
            'speed_kmh': 'mean'
        }).round(2)
        report['priority_statistics'] = priority_stats.to_dict()
        
        # Delay reasons
        delay_reasons = delay_data['delay_reason'].value_counts().to_dict()
        report['delay_reasons'] = delay_reasons
        
        return report
    
    def analyze_train_performance(self, train_id: str = None) -> pd.DataFrame:
        """Analyze performance of specific train or all trains"""
        if self.data is None:
            raise ValueError("No data loaded")
        
        if train_id:
            train_data = self.data[self.data['train_id'] == train_id]
            if train_data.empty:
                raise ValueError(f"No data found for train {train_id}")
        else:
            train_data = self.data
        
        # Calculate performance metrics per train
        performance = train_data.groupby('train_id').agg({
            'delay_minutes': ['sum', 'mean', 'max'],
            'speed_kmh': ['mean', 'max'],
            'sim_minute': ['min', 'max']
        }).round(2)
        
        # Flatten column names
        performance.columns = ['_'.join(col).strip() for col in performance.columns]
        
        # Calculate journey duration
        performance['journey_duration'] = (
            performance['sim_minute_max'] - performance['sim_minute_min']
        )
        
        return performance
    
    def create_visualizations(self, output_dir: str = "data/analysis"):
        """Create visualization plots for the simulation data"""
        if self.data is None:
            raise ValueError("No data loaded")
        
        output_path = Path(output_dir)
        output_path.mkdir(parents=True, exist_ok=True)
        
        # Set style
        plt.style.use('seaborn-v0_8')
        
        # 1. Speed over time for each train
        plt.figure(figsize=(12, 8))
        for train_id in self.data['train_id'].unique():
            train_data = self.data[self.data['train_id'] == train_id]
            plt.plot(train_data['sim_minute'], train_data['speed_kmh'], 
                    label=train_id, marker='o', markersize=2)
        
        plt.xlabel('Simulation Time (minutes)')
        plt.ylabel('Speed (km/h)')
        plt.title('Train Speeds Over Time')
        plt.legend(bbox_to_anchor=(1.05, 1), loc='upper left')
        plt.grid(True, alpha=0.3)
        plt.tight_layout()
        plt.savefig(output_path / 'train_speeds_timeline.png', dpi=300, bbox_inches='tight')
        plt.close()
        
        # 2. Delay distribution by priority
        plt.figure(figsize=(10, 6))
        delay_data = self.data[self.data['delay_minutes'] > 0]
        if not delay_data.empty:
            sns.boxplot(data=delay_data, x='priority', y='delay_minutes')
            plt.title('Delay Distribution by Train Priority')
            plt.ylabel('Delay (minutes)')
            plt.xlabel('Train Priority')
            plt.tight_layout()
            plt.savefig(output_path / 'delay_by_priority.png', dpi=300, bbox_inches='tight')
        plt.close()
        
        # 3. Signal state distribution
        plt.figure(figsize=(8, 6))
        signal_counts = self.data['signal_state'].value_counts()
        plt.pie(signal_counts.values, labels=signal_counts.index, autopct='%1.1f%%')
        plt.title('Signal State Distribution')
        plt.tight_layout()
        plt.savefig(output_path / 'signal_distribution.png', dpi=300, bbox_inches='tight')
        plt.close()
        
        # 4. Train utilization heatmap
        plt.figure(figsize=(12, 8))
        # Create a pivot table for track block utilization
        block_utilization = self.data.pivot_table(
            index='current_block', 
            columns='sim_minute', 
            values='train_id', 
            aggfunc='count', 
            fill_value=0
        )
        
        # Sample every 10 minutes to make the heatmap readable
        if block_utilization.shape[1] > 20:
            step = max(1, block_utilization.shape[1] // 20)
            block_utilization = block_utilization.iloc[:, ::step]
        
        sns.heatmap(block_utilization, cmap='YlOrRd', cbar_kws={'label': 'Number of Trains'})
        plt.title('Track Block Utilization Over Time')
        plt.xlabel('Simulation Time (minutes)')
        plt.ylabel('Track Block')
        plt.tight_layout()
        plt.savefig(output_path / 'track_utilization.png', dpi=300, bbox_inches='tight')
        plt.close()
        
        self.logger.info(f"Visualizations saved to {output_path}")
    
    def export_summary_report(self, output_file: str = "data/analysis/simulation_report.txt"):
        """Export a text summary report"""
        if self.data is None:
            raise ValueError("No data loaded")
        
        report = self.generate_summary_report()
        output_path = Path(output_file)
        output_path.parent.mkdir(parents=True, exist_ok=True)
        
        with open(output_path, 'w') as f:
            f.write("RAILWAY SIMULATION ANALYSIS REPORT\n")
            f.write("=" * 50 + "\n\n")
            
            f.write("BASIC STATISTICS:\n")
            f.write(f"Total Records: {report['total_records']}\n")
            f.write(f"Unique Trains: {report['unique_trains']}\n")
            f.write(f"Simulation Duration: {report['simulation_duration_minutes']} minutes\n\n")
            
            f.write("DELAY ANALYSIS:\n")
            f.write(f"Total Delay Events: {report['total_delays']}\n")
            f.write(f"Average Delay: {report['average_delay']:.2f} minutes\n")
            f.write(f"Maximum Delay: {report['max_delay']} minutes\n\n")
            
            f.write("SPEED ANALYSIS:\n")
            f.write(f"Average Speed: {report['average_speed']:.2f} km/h\n")
            f.write(f"Maximum Speed: {report['max_speed_recorded']} km/h\n\n")
            
            f.write("SIGNAL STATE DISTRIBUTION:\n")
            for state, count in report['signal_state_distribution'].items():
                f.write(f"{state}: {count}\n")
            f.write("\n")
            
            f.write("DELAY REASONS:\n")
            for reason, count in report['delay_reasons'].items():
                f.write(f"{reason}: {count}\n")
            f.write("\n")
        
        self.logger.info(f"Summary report exported to {output_path}")

def main():
    """Main function to demonstrate the analysis tools"""
    # Analyze simulation results
    analyzer = SimulationAnalyzer("data/simulation/railway_simulation.csv")
    
    if analyzer.data is not None:
        # Generate and print summary
        summary = analyzer.generate_summary_report()
        print("Simulation Summary:")
        for key, value in summary.items():
            if isinstance(value, dict):
                print(f"{key}:")
                for k, v in value.items():
                    print(f"  {k}: {v}")
            else:
                print(f"{key}: {value}")
        
        # Create visualizations
        analyzer.create_visualizations()
        
        # Export detailed report
        analyzer.export_summary_report()
        
        print("\nAnalysis complete! Check the data/analysis/ directory for outputs.")
    else:
        print("No simulation data found. Run the railway simulation first.")

if __name__ == "__main__":
    main()
