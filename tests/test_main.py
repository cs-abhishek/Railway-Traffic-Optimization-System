"""
Test Suite for Railway Traffic Optimization System

This module contains unit tests for the core functionality.
"""

import unittest
import sys
import os
from pathlib import Path

# Add src directory to path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'src'))

from src.traffic_optimizer import TrafficOptimizer
from src.data_processor import DataProcessor
from utils.config_loader import ConfigLoader

class TestTrafficOptimizer(unittest.TestCase):
    """Test cases for TrafficOptimizer class"""
    
    def setUp(self):
        """Set up test fixtures"""
        self.config = {
            'algorithm': 'genetic_algorithm',
            'population_size': 10,
            'generations': 5
        }
        self.optimizer = TrafficOptimizer(self.config)
    
    def test_optimizer_initialization(self):
        """Test optimizer initialization"""
        self.assertIsNotNone(self.optimizer)
        self.assertEqual(self.optimizer.config, self.config)
    
    def test_performance_metrics_calculation(self):
        """Test performance metrics calculation"""
        schedule = []  # Empty schedule for testing
        metrics = self.optimizer.calculate_performance_metrics(schedule)
        
        self.assertIn('average_delay', metrics)
        self.assertIn('throughput', metrics)
        self.assertIn('efficiency_score', metrics)

class TestDataProcessor(unittest.TestCase):
    """Test cases for DataProcessor class"""
    
    def setUp(self):
        """Set up test fixtures"""
        self.config = {
            'input_directory': 'data/input',
            'output_directory': 'data/output'
        }
        self.processor = DataProcessor(self.config)
    
    def test_processor_initialization(self):
        """Test processor initialization"""
        self.assertIsNotNone(self.processor)
        self.assertEqual(self.processor.config, self.config)
    
    def test_process_traffic_data(self):
        """Test traffic data processing"""
        processed_data = self.processor.process_traffic_data()
        
        self.assertIn('trains', processed_data)
        self.assertIn('routes', processed_data)
        self.assertIn('stations', processed_data)
        self.assertIn('constraints', processed_data)

if __name__ == '__main__':
    unittest.main()
