"""
Data Validation Utilities

This module provides utility functions for validating
input data and simulation parameters.
"""

import pandas as pd
from typing import Dict, Any, List, Union
import logging

def validate_traffic_data(data: pd.DataFrame) -> bool:
    """
    Validate traffic data format and content
    
    Args:
        data: Traffic data DataFrame
        
    Returns:
        True if data is valid, False otherwise
    """
    logger = logging.getLogger(__name__)
    
    # Check required columns
    required_columns = ['train_id', 'departure_time', 'arrival_time', 'route']
    missing_columns = [col for col in required_columns if col not in data.columns]
    
    if missing_columns:
        logger.error(f"Missing required columns: {missing_columns}")
        return False
    
    # Check for empty data
    if data.empty:
        logger.error("Traffic data is empty")
        return False
    
    # Validate time formats
    try:
        pd.to_datetime(data['departure_time'])
        pd.to_datetime(data['arrival_time'])
    except ValueError as e:
        logger.error(f"Invalid time format: {str(e)}")
        return False
    
    logger.info("Traffic data validation passed")
    return True

def validate_config(config: Dict[str, Any]) -> bool:
    """
    Validate configuration parameters
    
    Args:
        config: Configuration dictionary
        
    Returns:
        True if config is valid, False otherwise
    """
    logger = logging.getLogger(__name__)
    
    # Check required sections
    required_sections = ['data_config', 'optimizer_config', 'model_config']
    missing_sections = [section for section in required_sections if section not in config]
    
    if missing_sections:
        logger.error(f"Missing required config sections: {missing_sections}")
        return False
    
    logger.info("Configuration validation passed")
    return True

def sanitize_input(data: Union[str, Dict, List]) -> Union[str, Dict, List]:
    """
    Sanitize input data to prevent injection attacks
    
    Args:
        data: Input data to sanitize
        
    Returns:
        Sanitized data
    """
    # TODO: Implement proper input sanitization
    return data
