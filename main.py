#!/usr/bin/env python3
"""
Railway Traffic Optimization System
Main Application Entry Point

This is the main application file for the railway traffic optimization project.
It orchestrates the various components of the system including data processing,
AI models, and traffic optimization algorithms.
"""

import logging
from pathlib import Path
import sys
import os

# Add src directory to path for imports
sys.path.insert(0, os.path.join(os.path.dirname(__file__), 'src'))

from src.traffic_optimizer import TrafficOptimizer
from src.data_processor import DataProcessor
from utils.config_loader import ConfigLoader
from utils.logger import setup_logger

def main():
    """Main application entry point"""
    
    # Setup logging
    logger = setup_logger('railway_optimizer', 'logs/application.log')
    logger.info("Starting Railway Traffic Optimization System")
    
    try:
        # Load configuration
        config = ConfigLoader('config/config.yaml')
        
        # Initialize data processor
        data_processor = DataProcessor(config.get('data_config'))
        
        # Initialize traffic optimizer
        optimizer = TrafficOptimizer(config.get('optimizer_config'))
        
        # Process input data
        logger.info("Processing input data...")
        processed_data = data_processor.process_traffic_data()
        
        # Run optimization
        logger.info("Running traffic optimization...")
        optimization_result = optimizer.optimize(processed_data)
        
        # Save results
        logger.info("Saving optimization results...")
        data_processor.save_results(optimization_result, 'data/results/')
        
        logger.info("Railway traffic optimization completed successfully")
        
    except Exception as e:
        logger.error(f"Application error: {str(e)}")
        raise
    
    logger.info("Application finished")

if __name__ == "__main__":
    main()
