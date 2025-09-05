"""
Configuration Loader Utility

This module provides functionality to load and manage configuration files
for the railway traffic optimization system.
"""

import yaml
import json
from pathlib import Path
from typing import Dict, Any
import logging

class ConfigLoader:
    """Class for loading and managing configuration files"""
    
    def __init__(self, config_path: str):
        """
        Initialize the configuration loader
        
        Args:
            config_path: Path to the configuration file
        """
        self.config_path = Path(config_path)
        self.config_data = self._load_config()
        self.logger = logging.getLogger(__name__)
    
    def _load_config(self) -> Dict[str, Any]:
        """
        Load configuration from file
        
        Returns:
            Configuration dictionary
        """
        if not self.config_path.exists():
            raise FileNotFoundError(f"Configuration file not found: {self.config_path}")
        
        try:
            with open(self.config_path, 'r') as f:
                if self.config_path.suffix.lower() == '.yaml':
                    return yaml.safe_load(f)
                elif self.config_path.suffix.lower() == '.json':
                    return json.load(f)
                else:
                    raise ValueError(f"Unsupported configuration file format: {self.config_path.suffix}")
        except Exception as e:
            raise RuntimeError(f"Error loading configuration: {str(e)}")
    
    def get(self, key: str, default: Any = None) -> Any:
        """
        Get configuration value by key
        
        Args:
            key: Configuration key
            default: Default value if key not found
            
        Returns:
            Configuration value
        """
        keys = key.split('.')
        value = self.config_data
        
        try:
            for k in keys:
                value = value[k]
            return value
        except (KeyError, TypeError):
            return default
    
    def reload(self) -> None:
        """Reload configuration from file"""
        self.config_data = self._load_config()
        self.logger.info("Configuration reloaded")
