"""
Railway Traffic Optimization Dashboard

A comprehensive Streamlit application for monitoring and controlling
railway traffic optimization systems with real-time visualizations,
KPI monitoring, and what-if scenario analysis.

Author: Railway Optimization Team
Date: September 2025
"""

import streamlit as st
import pandas as pd
import numpy as np
import plotly.graph_objects as go
import plotly.express as px
from plotly.subplots import make_subplots
import time
import json
import random
import logging
from datetime import datetime, timedelta
from pathlib import Path
import sys
import os

# Add project paths for imports
sys.path.insert(0, os.path.join(os.path.dirname(__file__), 'src'))
sys.path.insert(0, os.path.join(os.path.dirname(__file__), 'models'))

try:
    from models.train_scheduler import TrainScheduler, OptimizationAlgorithm
    from models.rl_agent import RailwayRLEnvironment
    from src.railway_simulation import RailwaySimulation
except ImportError as e:
    st.error(f"Import error: {e}")
    st.error("Please ensure all required modules are available.")

# Configure Streamlit page
st.set_page_config(
    page_title="🚄 Railway Traffic Control Center",
    page_icon="🚄",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Custom CSS for better styling
st.markdown("""
<style>
    .main-header {
        font-size: 2.5rem;
        color: #1f4e79;
        text-align: center;
        margin-bottom: 2rem;
        padding: 1rem;
        background: linear-gradient(90deg, #e3f2fd 0%, #bbdefb 100%);
        border-radius: 10px;
        border-left: 5px solid #1976d2;
    }
    
    .kpi-container {
        background: white;
        padding: 1rem;
        border-radius: 10px;
        box-shadow: 0 2px 4px rgba(0,0,0,0.1);
        margin: 0.5rem 0;
    }
    
    .status-good { color: #4caf50; font-weight: bold; }
    .status-warning { color: #ff9800; font-weight: bold; }
    .status-critical { color: #f44336; font-weight: bold; }
    
    .metric-card {
        background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
        color: white;
        padding: 1rem;
        border-radius: 10px;
        margin: 0.5rem 0;
    }
    
    .control-panel {
        background: #f8f9fa;
        padding: 1rem;
        border-radius: 10px;
        border: 1px solid #dee2e6;
    }
</style>
""", unsafe_allow_html=True)

class RailwayDashboard:
    """Main dashboard class for railway traffic control"""
    
    def __init__(self):
        self.logger = self._setup_logger()
        self.initialize_session_state()
        self.load_data()
        
    def _setup_logger(self):
        """Setup dashboard logger"""
        logger = logging.getLogger('RailwayDashboard')
        logger.setLevel(logging.INFO)
        
        if not logger.handlers:
            handler = logging.StreamHandler()
            formatter = logging.Formatter(
                '%(asctime)s - %(name)s - %(levelname)s - %(message)s'
            )
            handler.setFormatter(formatter)
            logger.addHandler(handler)
        
        return logger
        
    def initialize_session_state(self):
        """Initialize Streamlit session state variables"""
        if 'simulation_running' not in st.session_state:
            st.session_state.simulation_running = False
        if 'current_time' not in st.session_state:
            st.session_state.current_time = 0
        if 'train_data' not in st.session_state:
            st.session_state.train_data = None
        if 'kpi_history' not in st.session_state:
            st.session_state.kpi_history = []
        if 'last_optimization' not in st.session_state:
            st.session_state.last_optimization = None
        if 'what_if_active' not in st.session_state:
            st.session_state.what_if_active = False
        if 'scheduler' not in st.session_state:
            st.session_state.scheduler = None
        if 'railway_simulation' not in st.session_state:
            st.session_state.railway_simulation = None
        if 'last_data_update' not in st.session_state:
            st.session_state.last_data_update = datetime.now()
            
    def initialize_railway_simulation(self):
        """Initialize the railway simulation instance for real-time data"""
        try:
            if st.session_state.railway_simulation is None:
                # Create simulation instance but don't start it automatically
                st.session_state.railway_simulation = RailwaySimulation()
                self.logger.info("Railway simulation initialized")
        except Exception as e:
            st.error(f"Failed to initialize railway simulation: {e}")
            st.session_state.railway_simulation = None
            
    def load_data(self):
        """Load real-time simulation data or existing CSV data"""
        csv_path = Path("data/simulation/railway_simulation.csv")
        
        # Try to get real-time data from simulation first
        if self.load_real_time_data():
            return
            
        # Fall back to existing CSV data
        if csv_path.exists():
            try:
                df = pd.read_csv(csv_path)
                # Get the most recent data entries for each train
                df = df.sort_values('timestamp').groupby('train_id').tail(1).reset_index(drop=True)
                st.session_state.train_data = df
                
                # Initialize scheduler if not already done
                if st.session_state.scheduler is None:
                    st.session_state.scheduler = TrainScheduler(
                        str(csv_path), 
                        OptimizationAlgorithm.GREEDY
                    )
                    
                st.session_state.last_data_update = datetime.now()
                
            except Exception as e:
                st.error(f"Error loading CSV data: {e}")
                self.create_sample_data()
        else:
            self.create_sample_data()
            
    def load_real_time_data(self):
        """Load real-time data from the railway simulation"""
        try:
            # Initialize simulation if not done
            if st.session_state.railway_simulation is None:
                self.initialize_railway_simulation()
                
            if st.session_state.railway_simulation is not None:
                # Get current state from simulation
                current_state = self.get_simulation_current_state()
                if current_state:
                    # Convert simulation state to DataFrame format
                    train_data = self.convert_simulation_state_to_df(current_state)
                    st.session_state.train_data = train_data
                    
                    # Initialize scheduler with real-time data
                    if st.session_state.scheduler is None:
                        # Create a temporary CSV for scheduler initialization
                        temp_csv = "data/temp/current_state.csv"
                        os.makedirs(os.path.dirname(temp_csv), exist_ok=True)
                        train_data.to_csv(temp_csv, index=False)
                        st.session_state.scheduler = TrainScheduler(
                            temp_csv, 
                            OptimizationAlgorithm.GREEDY
                        )
                    
                    st.session_state.last_data_update = datetime.now()
                    return True
                    
        except Exception as e:
            st.warning(f"Real-time data unavailable: {e}")
            return False
            
        return False
        
    def get_simulation_current_state(self):
        """Get current state from the railway simulation"""
        if st.session_state.railway_simulation is None:
            return None
            
        try:
            simulation = st.session_state.railway_simulation
            
            # Extract current state from simulation
            current_state = {
                'trains': {},
                'blocks': {},
                'timestamp': datetime.now().isoformat()
            }
            
            # Get train states
            for train_id, train in simulation.trains.items():
                current_state['trains'][train_id] = {
                    'train_id': train_id,
                    'current_block': train.current_block,
                    'position_in_block': train.position_in_block,
                    'speed_kmh': train.current_speed,
                    'delay_minutes': train.total_delay,
                    'priority': train.priority.value,
                    'status': train.status,
                    'route_index': train.current_route_index,
                    'destination_blocks': train.destination_blocks
                }
            
            # Get block states
            for block_id, block in simulation.track_blocks.items():
                current_state['blocks'][block_id] = {
                    'block_id': block_id,
                    'is_occupied': block.is_occupied,
                    'signal_state': block.signal_state.value,
                    'occupying_train': block.occupying_train,
                    'max_speed': block.max_speed
                }
            
            return current_state
            
        except Exception as e:
            st.error(f"Error getting simulation state: {e}")
            return None
            
    def convert_simulation_state_to_df(self, state):
        """Convert simulation state to DataFrame format expected by the dashboard"""
        train_records = []
        
        for train_id, train_info in state['trains'].items():
            # Get signal state for current block
            current_block = train_info['current_block']
            signal_state = 'green'  # default
            
            if current_block and current_block in state['blocks']:
                signal_state = state['blocks'][current_block]['signal_state']
            
            record = {
                'timestamp': state['timestamp'],
                'train_id': train_id,
                'current_block': current_block if current_block else 'N/A',
                'position_in_block': train_info['position_in_block'],
                'speed_kmh': train_info['speed_kmh'],
                'delay_minutes': train_info['delay_minutes'],
                'priority': train_info['priority'],
                'signal_state': signal_state,
                'status': train_info['status']
            }
            train_records.append(record)
        
        return pd.DataFrame(train_records)
    
    def create_sample_data(self):
        """Create sample data for demonstration"""
        trains = ['EXP001', 'EXP002', 'PASS101', 'PASS102', 'FRT501', 'LOCAL01']
        blocks = ['A1', 'A2', 'B1', 'B2', 'C1', 'D_E', 'E_F', 'F_G', 'J1_B', 'YARD']
        
        np.random.seed(42)  # For reproducible demo data
        
        sample_data = []
        for i, train in enumerate(trains):
            sample_data.append({
                'train_id': train,
                'current_block': np.random.choice(blocks),
                'position_in_block': np.random.uniform(0.1, 0.9),
                'speed_kmh': np.random.uniform(0, 100),
                'delay_minutes': np.random.exponential(5),
                'priority': np.random.choice(['high', 'medium', 'low']),
                'signal_state': np.random.choice(['green', 'yellow', 'red']),
                'timestamp': datetime.now() - timedelta(minutes=i*5)
            })
        
        st.session_state.train_data = pd.DataFrame(sample_data)
        st.warning("Using sample data for demonstration. Run generate_dataset.py to create real simulation data.")

def create_network_visualization():
    """Create an interactive network visualization of the railway system"""
    
    st.subheader("🛤️ Real-Time Railway Network")
    
    # Define network layout (simplified topology)
    network_layout = {
        'A1': (1, 3), 'A2': (2, 3),
        'B1': (1, 2), 'B2': (2, 2),
        'C1': (1, 1), 'C2': (2, 1),
        'D_E': (3, 2), 'E_F': (4, 2),
        'F_G': (5, 2), 'J1_B': (1.5, 2.5),
        'J1_C': (1.5, 1.5), 'J2_D': (2.5, 2),
        'YARD': (5, 1), 'PLATFORM_1': (0, 2),
        'PLATFORM_2': (0, 1)
    }
    
    # Create plotly figure
    fig = go.Figure()
    
    # Add track connections (edges)
    connections = [
        ('A1', 'A2'), ('B1', 'B2'), ('C1', 'C2'),
        ('A1', 'J1_B'), ('B1', 'J1_B'), ('J1_B', 'D_E'),
        ('C1', 'J1_C'), ('J1_C', 'J2_D'), ('D_E', 'E_F'),
        ('E_F', 'F_G'), ('F_G', 'YARD'), ('PLATFORM_1', 'B1'),
        ('PLATFORM_2', 'C1')
    ]
    
    for start, end in connections:
        if start in network_layout and end in network_layout:
            x0, y0 = network_layout[start]
            x1, y1 = network_layout[end]
            fig.add_trace(go.Scatter(
                x=[x0, x1], y=[y0, y1],
                mode='lines',
                line=dict(color='gray', width=3),
                hoverinfo='skip',
                showlegend=False
            ))
    
    # Add track blocks (nodes)
    for block, (x, y) in network_layout.items():
        fig.add_trace(go.Scatter(
            x=[x], y=[y],
            mode='markers+text',
            marker=dict(size=20, color='lightblue', line=dict(color='navy', width=2)),
            text=[block],
            textposition="middle center",
            textfont=dict(size=10, color='navy'),
            hovertemplate=f"<b>{block}</b><br>Block Status<extra></extra>",
            showlegend=False
        ))
    
    # Add trains if data is available
    if st.session_state.train_data is not None:
        train_data = st.session_state.train_data.copy()
        
        # Get latest position for each train
        latest_positions = train_data.groupby('train_id').last()
        
        for train_id, row in latest_positions.iterrows():
            block = row['current_block']
            if block in network_layout:
                x, y = network_layout[block]
                # Add some offset based on position in block
                offset = (row['position_in_block'] - 0.5) * 0.2
                x += offset
                
                # Color based on delay
                delay = row.get('delay_minutes', 0)
                if delay > 15:
                    color = 'red'
                elif delay > 5:
                    color = 'orange'
                else:
                    color = 'green'
                
                # Speed-based size
                speed = row.get('speed_kmh', 50)
                size = max(8, min(16, speed / 6))
                
                fig.add_trace(go.Scatter(
                    x=[x], y=[y],
                    mode='markers+text',
                    marker=dict(
                        size=size,
                        color=color,
                        symbol='diamond',
                        line=dict(color='black', width=1)
                    ),
                    text=[train_id[:6]],  # Abbreviated train ID
                    textposition="top center",
                    textfont=dict(size=8, color='black'),
                    hovertemplate=(
                        f"<b>{train_id}</b><br>"
                        f"Block: {block}<br>"
                        f"Speed: {speed:.0f} km/h<br>"
                        f"Delay: {delay:.1f} min<br>"
                        f"Priority: {row.get('priority', 'N/A')}"
                        "<extra></extra>"
                    ),
                    showlegend=False
                ))
    
    # Update layout
    fig.update_layout(
        title="Railway Network - Real-Time Train Positions",
        xaxis=dict(showgrid=False, zeroline=False, showticklabels=False, range=[-0.5, 6]),
        yaxis=dict(showgrid=False, zeroline=False, showticklabels=False, range=[0.5, 3.5]),
        plot_bgcolor='white',
        height=400,
        margin=dict(l=20, r=20, t=40, b=20)
    )
    
    # Add legend for train status
    legend_html = """
    <div style="display: flex; justify-content: center; margin-top: 1rem;">
        <div style="margin: 0 1rem;">
            <span style="color: green; font-size: 20px;">●</span> On Time (≤5min delay)
        </div>
        <div style="margin: 0 1rem;">
            <span style="color: orange; font-size: 20px;">●</span> Minor Delay (5-15min)
        </div>
        <div style="margin: 0 1rem;">
            <span style="color: red; font-size: 20px;">●</span> Major Delay (>15min)
        </div>
    </div>
    """
    
    st.plotly_chart(fig, use_container_width=True)
    st.markdown(legend_html, unsafe_allow_html=True)
    
    # Auto-refresh option
    col1, col2 = st.columns([3, 1])
    with col2:
        auto_refresh = st.checkbox("Auto-refresh (5s)", value=False)
        if auto_refresh:
            time.sleep(5)
            st.rerun()

def display_kpis():
    """Display key performance indicators"""
    
    st.subheader("📊 System Performance KPIs")
    
    if st.session_state.train_data is None:
        st.warning("No data available for KPIs")
        return
    
    train_data = st.session_state.train_data.copy()
    
    # Calculate KPIs
    total_trains = len(train_data['train_id'].unique())
    total_delay = train_data['delay_minutes'].sum()
    avg_delay = train_data['delay_minutes'].mean()
    max_delay = train_data['delay_minutes'].max()
    
    # Speed metrics
    avg_speed = train_data['speed_kmh'].mean()
    stopped_trains = len(train_data[train_data['speed_kmh'] <= 5])
    
    # On-time performance
    on_time_trains = len(train_data[train_data['delay_minutes'] <= 5])
    on_time_percentage = (on_time_trains / total_trains) * 100
    
    # Priority distribution
    priority_counts = train_data['priority'].value_counts()
    
    # Create KPI metrics in columns
    col1, col2, col3, col4 = st.columns(4)
    
    with col1:
        st.metric(
            label="Total Trains",
            value=total_trains,
            delta=None
        )
        
        delay_status = "🟢" if avg_delay < 5 else "🟡" if avg_delay < 15 else "🔴"
        st.metric(
            label=f"{delay_status} Avg Delay",
            value=f"{avg_delay:.1f} min",
            delta=f"{avg_delay - 10:.1f}" if len(st.session_state.kpi_history) > 0 else None
        )
    
    with col2:
        st.metric(
            label="Total System Delay",
            value=f"{total_delay:.0f} min",
            delta=None
        )
        
        st.metric(
            label="Max Individual Delay",
            value=f"{max_delay:.1f} min",
            delta=None
        )
    
    with col3:
        performance_status = "🟢" if on_time_percentage > 80 else "🟡" if on_time_percentage > 60 else "🔴"
        st.metric(
            label=f"{performance_status} On-Time Performance",
            value=f"{on_time_percentage:.1f}%",
            delta=None
        )
        
        st.metric(
            label="Average Speed",
            value=f"{avg_speed:.0f} km/h",
            delta=None
        )
    
    with col4:
        st.metric(
            label="Active Trains",
            value=total_trains - stopped_trains,
            delta=None
        )
        
        st.metric(
            label="Stopped Trains",
            value=stopped_trains,
            delta=None,
            delta_color="inverse"
        )
    
    # Detailed performance charts
    st.subheader("📈 Performance Trends")
    
    col1, col2 = st.columns(2)
    
    with col1:
        # Delay distribution
        fig_delay = px.histogram(
            train_data, 
            x='delay_minutes',
            nbins=20,
            title="Delay Distribution",
            labels={'delay_minutes': 'Delay (minutes)', 'count': 'Number of Trains'}
        )
        fig_delay.update_layout(height=300)
        st.plotly_chart(fig_delay, use_container_width=True)
    
    with col2:
        # Speed vs Delay scatter
        fig_scatter = px.scatter(
            train_data,
            x='speed_kmh',
            y='delay_minutes',
            color='priority',
            size='delay_minutes',
            hover_data=['train_id'],
            title="Speed vs Delay Analysis",
            labels={'speed_kmh': 'Speed (km/h)', 'delay_minutes': 'Delay (minutes)'}
        )
        fig_scatter.update_layout(height=300)
        st.plotly_chart(fig_scatter, use_container_width=True)
    
    # Priority and status summary
    col1, col2 = st.columns(2)
    
    with col1:
        st.subheader("🎯 Priority Distribution")
        for priority, count in priority_counts.items():
            percentage = (count / total_trains) * 100
            st.write(f"**{priority.title()}**: {count} trains ({percentage:.1f}%)")
    
    with col2:
        st.subheader("🚦 System Status")
        if on_time_percentage > 80:
            st.success("✅ System operating efficiently")
        elif on_time_percentage > 60:
            st.warning("⚠️ Minor delays detected")
        else:
            st.error("🚨 Significant delays - optimization recommended")
        
        if stopped_trains > total_trains * 0.3:
            st.error(f"🛑 High number of stopped trains: {stopped_trains}")
        elif stopped_trains > 0:
            st.warning(f"⚠️ Some trains stopped: {stopped_trains}")

def what_if_simulation():
    """What-if scenario simulation with AI optimization"""
    
    st.subheader("🎯 What-If Scenario Analysis")
    
    st.markdown("""
    <div class="control-panel">
    <h4>🧪 Scenario Testing</h4>
    <p>Introduce disruptions to see how the AI optimizes the schedule in real-time.</p>
    </div>
    """, unsafe_allow_html=True)
    
    col1, col2 = st.columns([2, 1])
    
    with col1:
        st.write("**Scenario Configuration:**")
        
        # Scenario type selection
        scenario_type = st.selectbox(
            "Select Disruption Type:",
            ["Random Delay", "Equipment Failure", "Track Blockage", "Weather Delay", "Signal Malfunction"]
        )
        
        # Severity selection
        severity = st.select_slider(
            "Severity Level:",
            options=["Minor", "Moderate", "Severe"],
            value="Moderate"
        )
        
        # Affected area
        if st.session_state.train_data is not None:
            available_trains = st.session_state.train_data['train_id'].unique()
            available_blocks = st.session_state.train_data['current_block'].unique()
            
            affected_train = st.selectbox("Affected Train (optional):", ["Random"] + list(available_trains))
            affected_block = st.selectbox("Affected Block (optional):", ["Random"] + list(available_blocks))
    
    with col2:
        st.write("**Scenario Impact:**")
        
        # Calculate expected impact based on selections
        impact_mapping = {
            "Minor": {"delay": "5-15 min", "trains": "1-2", "color": "orange"},
            "Moderate": {"delay": "15-30 min", "trains": "2-4", "color": "red"},
            "Severe": {"delay": "30+ min", "trains": "4+ trains", "color": "darkred"}
        }
        
        impact = impact_mapping[severity]
        st.markdown(f"""
        <div style="background: #{impact['color']}20; padding: 1rem; border-radius: 5px; border-left: 3px solid {impact['color']};">
        <strong>Expected Impact:</strong><br>
        • Delay: {impact['delay']}<br>
        • Affected: {impact['trains']}<br>
        • Recovery: AI optimization
        </div>
        """, unsafe_allow_html=True)
    
    # Simulation button
    if st.button("🚀 Run What-If Simulation", type="primary"):
        run_what_if_scenario(scenario_type, severity, affected_train, affected_block)
    
    # Display previous simulation results
    if st.session_state.what_if_active and st.session_state.last_optimization:
        display_optimization_results()

def run_what_if_scenario(scenario_type, severity, affected_train, affected_block):
    """Execute the what-if scenario simulation with enhanced TrainScheduler integration"""
    
    with st.spinner("🔄 Running scenario simulation..."):
        # Create the disruption scenario
        disruption = create_disruption(scenario_type, severity, affected_train, affected_block)
        
        # Show disruption details
        st.subheader("📋 Scenario Results")
        
        col1, col2 = st.columns(2)
        
        with col1:
            st.markdown("**🚨 Disruption Introduced:**")
            st.json(disruption)
        
        # Apply AI optimization using TrainScheduler
        if st.session_state.scheduler is not None:
            try:
                # Get current system state from real-time data or CSV
                train_data = st.session_state.train_data.copy()
                
                # Apply disruption to current data
                modified_data = apply_disruption_to_data(train_data, disruption)
                st.session_state.train_data = modified_data  # Update current state
                
                # Build network state for TrainScheduler
                network_state = build_network_state_from_data(modified_data, disruption)
                
                # Call TrainScheduler to generate optimized schedule
                st.info("🤖 TrainScheduler analyzing disruption and generating optimization...")
                
                # Use the scheduler's main optimization method
                optimization_actions = st.session_state.scheduler.generate_optimized_schedule(
                    current_positions=network_state['current_positions'],
                    current_delays=network_state['current_delays'],
                    time_horizon=60  # 60-minute optimization horizon
                )
                
                # Evaluate the performance of the optimization
                performance = st.session_state.scheduler.evaluate_schedule_performance(optimization_actions)
                
                # Store optimization results
                st.session_state.last_optimization = {
                    'disruption': disruption,
                    'actions': optimization_actions,
                    'performance': performance,
                    'network_state': network_state,
                    'timestamp': datetime.now()
                }
                
                st.session_state.what_if_active = True
                
                with col2:
                    st.markdown("**🤖 AI Optimization Response:**")
                    
                    # Display key metrics from optimization
                    if performance:
                        st.success(f"✅ Generated {len(optimization_actions)} optimization actions")
                        st.success(f"📉 Expected delay reduction: {performance.get('total_expected_delay_reduction', 0):.1f} minutes")
                        st.success(f"⚡ Overall efficiency score: {performance.get('efficiency_score', 0):.2f}")
                        
                        # Show action breakdown
                        action_types = {}
                        for action in optimization_actions:
                            action_type = action.action_type
                            action_types[action_type] = action_types.get(action_type, 0) + 1
                        
                        if action_types:
                            st.markdown("**📊 Action Breakdown:**")
                            for action_type, count in action_types.items():
                                st.text(f"• {action_type.replace('_', ' ').title()}: {count}")
                    else:
                        st.warning("⚠️ Optimization completed but performance data unavailable")
                        st.success(f"✅ Generated {len(optimization_actions)} optimization actions")
                
                # Update visualization with optimized state
                update_visualization_with_optimization(optimization_actions)
                
            except Exception as e:
                st.error(f"❌ Optimization failed: {str(e)}")
                st.error("Please check scheduler configuration and data format.")
                # Create fallback mock results
                create_mock_optimization_results(disruption)
        else:
            st.warning("⚠️ TrainScheduler not available. Using mock optimization results.")
            create_mock_optimization_results(disruption)
def build_network_state_from_data(train_data, disruption):
    """Build network state structure for TrainScheduler from DataFrame"""
    
    current_positions = {}
    current_delays = {}
    block_occupancy = {}
    signal_states = {}
    
    # Process train data
    for _, row in train_data.iterrows():
        train_id = row['train_id']
        current_block = row.get('current_block', 'N/A')
        
        # Build current positions
        if current_block != 'N/A':
            current_positions[train_id] = {
                'block': current_block,
                'position': row.get('position_in_block', 0.5),
                'speed': row.get('speed_kmh', 50),
                'priority': row.get('priority', 'medium')
            }
            
            # Track block occupancy
            block_occupancy[current_block] = train_id
            
            # Signal states
            signal_states[current_block] = row.get('signal_state', 'green')
        
        # Current delays
        current_delays[train_id] = row.get('delay_minutes', 0)
    
    # Add disruption-affected blocks
    if 'affected_block' in disruption:
        affected_block = disruption['affected_block']
        if affected_block not in signal_states:
            signal_states[affected_block] = 'red'  # Disrupted block has red signal
    
    network_state = {
        'current_positions': current_positions,
        'current_delays': current_delays,
        'block_occupancy': block_occupancy,
        'signal_states': signal_states,
        'disruption_info': disruption
    }
    
    return network_state

def update_visualization_with_optimization(optimization_actions):
    """Update the visualization to show optimization effects"""
    
    if not optimization_actions:
        return
        
    # Create a summary of optimization effects
    optimization_summary = {
        'total_actions': len(optimization_actions),
        'action_types': {},
        'affected_trains': set(),
        'expected_improvements': []
    }
    
    for action in optimization_actions:
        # Count action types
        action_type = action.action_type
        optimization_summary['action_types'][action_type] = optimization_summary['action_types'].get(action_type, 0) + 1
        
        # Track affected trains
        optimization_summary['affected_trains'].add(action.train_id)
        
        # Collect expected improvements
        if hasattr(action, 'expected_delay_reduction') and action.expected_delay_reduction:
            optimization_summary['expected_improvements'].append({
                'train': action.train_id,
                'reduction': action.expected_delay_reduction,
                'action': action_type
            })
    
    # Store optimization visualization data
    st.session_state.optimization_visualization = optimization_summary

def build_network_state_from_data(train_data, disruption):
    """Build network state structure for TrainScheduler from DataFrame"""
    
    current_positions = {}
    current_delays = {}
    block_occupancy = {}
    signal_states = {}
    
    # Process train data
    for _, row in train_data.iterrows():
        train_id = row['train_id']
        current_block = row.get('current_block', 'N/A')
        
        # Build current positions
        if current_block != 'N/A':
            current_positions[train_id] = {
                'block': current_block,
                'position': row.get('position_in_block', 0.5),
                'speed': row.get('speed_kmh', 50),
                'priority': row.get('priority', 'medium')
            }
            
            # Track block occupancy
            block_occupancy[current_block] = train_id
            
            # Signal states
            signal_states[current_block] = row.get('signal_state', 'green')
        
        # Current delays
        current_delays[train_id] = row.get('delay_minutes', 0)
    
    # Add disruption-affected blocks
    if 'affected_block' in disruption:
        affected_block = disruption['affected_block']
        if affected_block not in signal_states:
            signal_states[affected_block] = 'red'  # Disrupted block has red signal
    
    network_state = {
        'current_positions': current_positions,
        'current_delays': current_delays,
        'block_occupancy': block_occupancy,
        'signal_states': signal_states,
        'disruption_info': disruption
    }
    
    return network_state

def update_visualization_with_optimization(optimization_actions):
    """Update the visualization to show optimization effects"""
    
    if not optimization_actions:
        return
        
    # Create a summary of optimization effects
    optimization_summary = {
        'total_actions': len(optimization_actions),
        'action_types': {},
        'affected_trains': set(),
        'expected_improvements': []
    }
    
    for action in optimization_actions:
        # Count action types
        action_type = action.action_type
        optimization_summary['action_types'][action_type] = optimization_summary['action_types'].get(action_type, 0) + 1
        
        # Track affected trains
        optimization_summary['affected_trains'].add(action.train_id)
        
        # Collect expected improvements
        if hasattr(action, 'expected_delay_reduction') and action.expected_delay_reduction:
            optimization_summary['expected_improvements'].append({
                'train': action.train_id,
                'reduction': action.expected_delay_reduction,
                'action': action_type
            })
    
    # Store optimization visualization data
    st.session_state.optimization_visualization = optimization_summary

def create_disruption(scenario_type, severity, affected_train, affected_block):
    """Create a disruption scenario"""
    
    severity_multipliers = {"Minor": 1, "Moderate": 2, "Severe": 3}
    base_delay = 10 * severity_multipliers[severity]
    
    disruption = {
        "type": scenario_type,
        "severity": severity,
        "timestamp": datetime.now().isoformat(),
        "delay_minutes": base_delay + random.uniform(-5, 10),
        "affected_train": affected_train if affected_train != "Random" else f"TRAIN_{random.randint(100, 999)}",
        "affected_block": affected_block if affected_block != "Random" else f"BLOCK_{random.choice(['A1', 'B2', 'C1', 'D_E'])}",
        "description": generate_scenario_description(scenario_type, severity)
    }
    
    return disruption

def generate_scenario_description(scenario_type, severity):
    """Generate realistic scenario descriptions"""
    
    descriptions = {
        "Random Delay": {
            "Minor": "Passenger boarding delay at station",
            "Moderate": "Signal communication timeout",
            "Severe": "Multiple cascading delays across network"
        },
        "Equipment Failure": {
            "Minor": "Engine diagnostic warning - reduced speed",
            "Moderate": "Brake system malfunction requiring inspection",
            "Severe": "Complete engine failure - train stranded"
        },
        "Track Blockage": {
            "Minor": "Debris on track cleared by maintenance",
            "Moderate": "Fallen tree blocking single track",
            "Severe": "Major track damage requiring repair crew"
        },
        "Weather Delay": {
            "Minor": "Light fog reducing visibility",
            "Moderate": "Heavy rain affecting signal systems",
            "Severe": "Severe storm - multiple track sections affected"
        },
        "Signal Malfunction": {
            "Minor": "Single signal showing caution",
            "Moderate": "Junction signal system offline",
            "Severe": "Complete signal network communication failure"
        }
    }
    
    return descriptions.get(scenario_type, {}).get(severity, "Unspecified disruption")

def apply_disruption_to_data(train_data, disruption):
    """Apply the disruption to the train data"""
    modified_data = train_data.copy()
    
    # Find affected train
    affected_train = disruption['affected_train']
    if affected_train in modified_data['train_id'].values:
        # Apply delay to specific train
        mask = modified_data['train_id'] == affected_train
        modified_data.loc[mask, 'delay_minutes'] += disruption['delay_minutes']
        
        # Potentially affect speed
        if disruption['severity'] in ['Moderate', 'Severe']:
            modified_data.loc[mask, 'speed_kmh'] *= 0.5  # Reduce speed
    else:
        # Apply to random train if specified train not found
        random_train = modified_data.sample(1)
        idx = random_train.index[0]
        modified_data.loc[idx, 'delay_minutes'] += disruption['delay_minutes']
    
    return modified_data

def display_optimization_results():
    """Display the results of the AI optimization"""
    
    opt_result = st.session_state.last_optimization
    
    st.subheader("🤖 AI Optimization Analysis")
    
    col1, col2 = st.columns(2)
    
    with col1:
        st.markdown("**📊 Optimization Performance:**")
        performance = opt_result['performance']
        
        st.metric("Actions Generated", performance['num_actions'])
        st.metric("Expected Delay Reduction", f"{performance['total_expected_delay_reduction']:.1f} min")
        st.metric("Efficiency Score", f"{performance['efficiency_score']:.2f}")
        
        # Recovery time estimate
        recovery_time = performance['total_expected_delay_reduction'] / max(performance['num_actions'], 1)
        st.metric("Avg Recovery per Action", f"{recovery_time:.1f} min")
    
    with col2:
        st.markdown("**🎯 Action Summary:**")
        actions = opt_result['actions']
        
        if actions:
            action_types = {}
            for action in actions:
                action_type = action.action_type
                action_types[action_type] = action_types.get(action_type, 0) + 1
            
            for action_type, count in action_types.items():
                st.write(f"• **{action_type.replace('_', ' ').title()}**: {count} actions")
        else:
            st.info("No specific actions required - system stable")
    
    # Detailed actions list
    if st.expander("📋 Detailed Action List"):
        for i, action in enumerate(actions, 1):
            st.write(f"**{i}. {action.train_id}** - {action.action_type}")
            st.write(f"   Reason: {action.reason}")
            if hasattr(action, 'expected_delay_reduction') and action.expected_delay_reduction:
                st.write(f"   Expected benefit: {action.expected_delay_reduction:.1f} minutes")
            st.write("---")

def create_mock_optimization_results(disruption):
    """Create mock optimization results for demo purposes"""
    
    mock_performance = {
        'num_actions': random.randint(3, 8),
        'total_expected_delay_reduction': disruption['delay_minutes'] * random.uniform(0.6, 0.9),
        'efficiency_score': random.uniform(80, 120)
    }
    
    st.session_state.last_optimization = {
        'disruption': disruption,
        'actions': [],  # Mock empty actions
        'performance': mock_performance,
        'timestamp': datetime.now()
    }
    
    st.session_state.what_if_active = True

def create_sidebar():
    """Create the sidebar with system controls and real-time data management"""
    
    st.sidebar.title("🚄 Control Center")
    
    # System status
    st.sidebar.subheader("🔄 System Status")
    
    if st.session_state.train_data is not None:
        total_trains = len(st.session_state.train_data['train_id'].unique())
        avg_delay = st.session_state.train_data['delay_minutes'].mean()
        
        status_color = "🟢" if avg_delay < 5 else "🟡" if avg_delay < 15 else "🔴"
        st.sidebar.write(f"{status_color} **System Health**: {'Good' if avg_delay < 5 else 'Warning' if avg_delay < 15 else 'Critical'}")
        st.sidebar.write(f"🚂 **Active Trains**: {total_trains}")
        st.sidebar.write(f"⏱️ **Avg Delay**: {avg_delay:.1f} min")
        
        # Show last data update time
        if 'last_data_update' in st.session_state:
            time_diff = (datetime.now() - st.session_state.last_data_update).seconds
            if time_diff < 60:
                st.sidebar.write(f"� **Data Age**: {time_diff}s")
            else:
                st.sidebar.write(f"📡 **Data Age**: {time_diff//60}m {time_diff%60}s")
    else:
        st.sidebar.write("�🔴 **System Status**: No Data")
    
    st.sidebar.markdown("---")
    
    # Real-time data controls
    st.sidebar.subheader("📡 Real-Time Data")
    
    # Data source selection
    data_source = st.sidebar.radio(
        "Data Source:",
        ["Live Simulation", "CSV File", "Sample Data"],
        help="Choose whether to use live simulation data, existing CSV, or sample data"
    )
    
    # Control buttons based on data source
    if data_source == "Live Simulation":
        col1, col2 = st.sidebar.columns(2)
        with col1:
            if st.button("▶️ Start Sim"):
                start_simulation()
        with col2:
            if st.button("⏸️ Stop Sim"):
                stop_simulation()
                
        # Show simulation status
        sim_running = st.session_state.get('simulation_running', False)
        status_text = "🟢 Running" if sim_running else "🔴 Stopped"
        st.sidebar.write(f"**Simulation**: {status_text}")
    
    if st.sidebar.button("🔄 Refresh Data"):
        with st.spinner("Refreshing data..."):
            dashboard.load_data()
            st.session_state.last_data_update = datetime.now()
        st.success("Data refreshed!")
        st.rerun()
    
    if st.sidebar.button("🗑️ Clear Cache"):
        st.cache_data.clear()
        st.session_state.what_if_active = False
        st.session_state.last_optimization = None
        st.sidebar.success("Cache cleared!")
    
    # Auto-refresh settings
    st.sidebar.subheader("⚙️ Auto-Refresh")
    
    enable_auto_refresh = st.sidebar.checkbox("Enable Auto-refresh")
    
    if enable_auto_refresh:
        auto_refresh_interval = st.sidebar.select_slider(
            "Refresh interval:",
            options=[5, 10, 15, 30, 60],
            value=10,
            format_func=lambda x: f"{x}s"
        )
        
        # Auto-refresh implementation
        if enable_auto_refresh:
            time.sleep(auto_refresh_interval)
            dashboard.load_data()
            st.rerun()
    
    st.sidebar.markdown("---")
    
    # TrainScheduler controls
    st.sidebar.subheader("🤖 AI Scheduler")
    
    if st.session_state.scheduler is not None:
        st.sidebar.write("✅ **Status**: Active")
        
        if st.sidebar.button("🎯 Auto-Optimize Now"):
            run_auto_optimization()
    else:
        st.sidebar.write("❌ **Status**: Inactive")
        if st.sidebar.button("🔧 Initialize Scheduler"):
            initialize_scheduler()
    
    # System information
    st.sidebar.subheader("ℹ️ System Info")
    current_time = datetime.now()
    st.sidebar.write(f"**Current Time**: {current_time.strftime('%H:%M:%S')}")
    st.sidebar.write(f"**Session Start**: {current_time.strftime('%d/%m/%Y %H:%M')}")
    
    # Display data source info
    if st.session_state.train_data is not None:
        data_shape = st.session_state.train_data.shape
        st.sidebar.write(f"**Data Records**: {data_shape[0]}")
        st.sidebar.write(f"**Data Columns**: {data_shape[1]}")
    
    # Quick actions
    st.sidebar.subheader("⚡ Quick Actions")
    if st.sidebar.button("🚨 Emergency Stop All"):
        emergency_stop_all_trains()
        st.sidebar.error("Emergency stop activated!")

def start_simulation():
    """Start the railway simulation for real-time data"""
    try:
        if st.session_state.railway_simulation is None:
            st.session_state.railway_simulation = RailwaySimulation()
        
        # Start simulation in background (this would need threading in real implementation)
        st.session_state.simulation_running = True
        st.sidebar.success("Simulation started!")
        
    except Exception as e:
        st.sidebar.error(f"Failed to start simulation: {e}")

def stop_simulation():
    """Stop the railway simulation"""
    try:
        if st.session_state.railway_simulation:
            st.session_state.railway_simulation.stop_simulation()
        st.session_state.simulation_running = False
        st.sidebar.success("Simulation stopped!")
        
    except Exception as e:
        st.sidebar.error(f"Failed to stop simulation: {e}")

def run_auto_optimization():
    """Run automatic optimization without disruption"""
    try:
        if st.session_state.scheduler and st.session_state.train_data is not None:
            with st.spinner("Running automatic optimization..."):
                
                # Get current state
                train_data = st.session_state.train_data
                network_state = build_network_state_from_data(train_data, {})
                
                # Generate optimization
                optimization_actions = st.session_state.scheduler.generate_optimized_schedule(
                    current_positions=network_state['current_positions'],
                    current_delays=network_state['current_delays'],
                    time_horizon=30
                )
                
                # Evaluate performance
                performance = st.session_state.scheduler.evaluate_schedule_performance(optimization_actions)
                
                # Store results
                st.session_state.last_optimization = {
                    'disruption': {'type': 'Auto Optimization', 'timestamp': datetime.now().isoformat()},
                    'actions': optimization_actions,
                    'performance': performance,
                    'timestamp': datetime.now()
                }
                
                st.sidebar.success(f"✅ Optimization complete! {len(optimization_actions)} actions generated.")
                
    except Exception as e:
        st.sidebar.error(f"Auto-optimization failed: {e}")

def initialize_scheduler():
    """Initialize the TrainScheduler"""
    try:
        csv_path = "data/simulation/railway_simulation.csv"
        if Path(csv_path).exists():
            st.session_state.scheduler = TrainScheduler(csv_path, OptimizationAlgorithm.GREEDY)
            st.sidebar.success("Scheduler initialized!")
        else:
            st.sidebar.error("No data file found for scheduler initialization")
    except Exception as e:
        st.sidebar.error(f"Scheduler initialization failed: {e}")

def emergency_stop_all_trains():
    """Emergency stop for all trains (mock implementation)"""
    if st.session_state.train_data is not None:
        # In a real system, this would send stop commands to all trains
        st.session_state.train_data['speed_kmh'] = 0
        st.balloons()  # Visual feedback

def main():
    """Main application function"""
    
    # App header
    st.markdown("""
    <div class="main-header">
        🚄 Railway Traffic Control Center
        <div style="font-size: 1rem; margin-top: 0.5rem;">
            Real-time monitoring • AI optimization • What-if analysis
        </div>
    </div>
    """, unsafe_allow_html=True)
    
    # Initialize dashboard
    global dashboard
    dashboard = RailwayDashboard()
    
    # Create sidebar
    create_sidebar()
    
    # Main content tabs
    tab1, tab2, tab3 = st.tabs(["🛤️ Network View", "📊 Performance KPIs", "🎯 What-If Analysis"])
    
    with tab1:
        create_network_visualization()
        
        # Recent alerts section
        st.subheader("🔔 Recent System Alerts")
        
        if st.session_state.train_data is not None:
            # Find trains with issues
            problem_trains = st.session_state.train_data[
                st.session_state.train_data['delay_minutes'] > 10
            ].sort_values('delay_minutes', ascending=False)
            
            if len(problem_trains) > 0:
                for _, train in problem_trains.head(3).iterrows():
                    severity = "🚨" if train['delay_minutes'] > 20 else "⚠️"
                    st.warning(f"{severity} **{train['train_id']}**: {train['delay_minutes']:.1f}min delay in block {train['current_block']}")
            else:
                st.success("✅ No critical alerts - all systems operating normally")
        else:
            st.info("ℹ️ No alert data available")
    
    with tab2:
        display_kpis()
        
        # Additional performance metrics
        if st.session_state.train_data is not None:
            st.subheader("🔍 Detailed Analysis")
            
            # Train performance table
            train_summary = st.session_state.train_data.groupby('train_id').agg({
                'delay_minutes': ['mean', 'max'],
                'speed_kmh': 'mean',
                'priority': 'first'
            }).round(2)
            
            train_summary.columns = ['Avg Delay', 'Max Delay', 'Avg Speed', 'Priority']
            
            st.dataframe(train_summary, use_container_width=True)
    
    with tab3:
        what_if_simulation()
        
        # Historical scenarios
        if st.session_state.what_if_active:
            st.subheader("📈 Scenario Impact Analysis")
            
            # Simple before/after comparison
            if st.session_state.train_data is not None:
                original_delay = st.session_state.train_data['delay_minutes'].sum()
                
                if st.session_state.last_optimization:
                    reduction = st.session_state.last_optimization['performance']['total_expected_delay_reduction']
                    projected_delay = original_delay - reduction
                    
                    col1, col2, col3 = st.columns(3)
                    
                    with col1:
                        st.metric("Before Optimization", f"{original_delay:.0f} min")
                    
                    with col2:
                        st.metric("After AI Optimization", f"{projected_delay:.0f} min", 
                                f"-{reduction:.0f} min")
                    
                    with col3:
                        improvement = (reduction / original_delay) * 100 if original_delay > 0 else 0
                        st.metric("Improvement", f"{improvement:.1f}%")

    # Footer
    st.markdown("---")
    st.markdown("""
    <div style="text-align: center; color: #666; font-size: 0.9rem;">
        🚄 Railway Traffic Optimization System | Built with Streamlit | 
        <a href="#" style="color: #1976d2;">Documentation</a> | 
        <a href="#" style="color: #1976d2;">Support</a>
    </div>
    """, unsafe_allow_html=True)

if __name__ == "__main__":
    main()
