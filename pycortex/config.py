"""
Configuration management for PyCortex.

This module handles network settings, ports, and other configurable parameters.
Users can customize these without modifying the core code.
"""

import os
from dataclasses import dataclass, field
from typing import Optional, Dict, Any
import json

@dataclass
class CortexConfig:
    """Configuration for Cortex SDK connection."""
    
    # Network settings
    talk_to_host_nic: str = "127.0.0.1"
    host_nic: str = "127.0.0.1"
    host_multicast_addr: str = "225.1.1.1"
    talk_to_clients_nic: str = "0"  # "0" means auto-select
    clients_multicast_addr: str = "225.1.1.2"
    
    # Port settings
    talk_to_host_port: int = 0  # 0 = auto-select available port
    host_port: int = 1001
    host_multicast_port: int = 1001
    talk_to_clients_request_port: int = 0  # 0 = auto-select
    talk_to_clients_multicast_port: int = 0  # 0 = auto-select
    clients_multicast_port: int = -1  # -1 = disabled
    
    # SDK settings
    verbosity_level: int = 2  # VL_Warning
    min_timeout_ms: int = 500
    
    # DLL settings
    dll_path: Optional[str] = None
    dll_search_paths: list = field(default_factory=lambda: [
        "./Cortex_SDK.dll",
        "./pycortex/Cortex_SDK.dll",
        "Cortex_SDK.dll"
    ])
    
    # Client communication
    enable_client_communication: bool = False
    client_max_hops: int = 2
    
    @classmethod
    def from_file(cls, config_path: str) -> 'CortexConfig':
        """Load configuration from a JSON file."""
        if not os.path.exists(config_path):
            raise FileNotFoundError(f"Config file not found: {config_path}")
        
        with open(config_path, 'r') as f:
            data = json.load(f)
        
        return cls(**data)
    
    def to_file(self, config_path: str) -> None:
        """Save configuration to a JSON file."""
        # Convert to dict, handling special types
        data = {}
        for key, value in self.__dict__.items():
            data[key] = value
        
        with open(config_path, 'w') as f:
            json.dump(data, f, indent=2)
    
    @classmethod
    def from_env(cls) -> 'CortexConfig':
        """Load configuration from environment variables."""
        config = cls()
        
        # Map environment variables to config fields
        env_mappings = {
            'CORTEX_TALK_TO_HOST_NIC': 'talk_to_host_nic',
            'CORTEX_HOST_NIC': 'host_nic',
            'CORTEX_HOST_MULTICAST_ADDR': 'host_multicast_addr',
            'CORTEX_TALK_TO_CLIENTS_NIC': 'talk_to_clients_nic',
            'CORTEX_CLIENTS_MULTICAST_ADDR': 'clients_multicast_addr',
            'CORTEX_HOST_PORT': 'host_port',
            'CORTEX_DLL_PATH': 'dll_path',
            'CORTEX_VERBOSITY': 'verbosity_level',
        }
        
        for env_var, field_name in env_mappings.items():
            value = os.environ.get(env_var)
            if value is not None:
                # Convert to appropriate type
                field_type = type(getattr(config, field_name))
                if field_type == int:
                    setattr(config, field_name, int(value))
                else:
                    setattr(config, field_name, value)
        
        return config
    
    def update_from_dict(self, updates: Dict[str, Any]) -> None:
        """Update configuration from a dictionary."""
        for key, value in updates.items():
            if hasattr(self, key):
                setattr(self, key, value)
    
    def get_network_summary(self) -> str:
        """Get a human-readable summary of network settings."""
        return f"""Network Configuration:
  Talk to Host NIC: {self.talk_to_host_nic}
  Host NIC: {self.host_nic}
  Host Multicast: {self.host_multicast_addr}:{self.host_multicast_port}
  Clients Multicast: {self.clients_multicast_addr}
  Client Communication: {'Enabled' if self.enable_client_communication else 'Disabled'}"""


# Preset configurations for common scenarios
class CortexPresets:
    """Common configuration presets."""
    
    @staticmethod
    def localhost() -> CortexConfig:
        """Configuration for Cortex running on the same machine."""
        return CortexConfig(
            talk_to_host_nic="127.0.0.1",
            host_nic="127.0.0.1",
            host_multicast_addr="225.1.1.1",
            talk_to_clients_nic="0",
            clients_multicast_addr="225.1.1.2"
        )
    
    @staticmethod
    def remote_host(host_ip: str) -> CortexConfig:
        """Configuration for Cortex running on a remote machine."""
        return CortexConfig(
            talk_to_host_nic="0",  # Auto-select local interface
            host_nic=host_ip,
            host_multicast_addr="225.1.1.1",
            talk_to_clients_nic="0",
            clients_multicast_addr="225.1.1.2"
        )
    
    @staticmethod
    def matlab_compatible() -> CortexConfig:
        """Configuration compatible with MATLAB Cortex interface."""
        return CortexConfig(
            talk_to_host_nic="127.0.0.1",
            host_nic="127.0.0.1", 
            host_multicast_addr="225.1.1.1",
            talk_to_clients_nic="0",
            clients_multicast_addr="225.1.1.2",
            host_port=1001,
            host_multicast_port=1001
        )
    
    @staticmethod
    def custom_ports(host_port: int = 1002) -> CortexConfig:
        """Configuration with custom ports to avoid conflicts."""
        return CortexConfig(
            talk_to_host_nic="127.0.0.1",
            host_nic="127.0.0.1",
            host_multicast_addr="225.1.1.1", 
            talk_to_clients_nic="0",
            clients_multicast_addr="225.1.1.2",
            host_port=host_port,
            host_multicast_port=host_port
        )


def load_config(config_path: Optional[str] = None) -> CortexConfig:
    """
    Load configuration with the following priority:
    1. Specified config file
    2. Environment variables
    3. Default localhost configuration
    """
    if config_path and os.path.exists(config_path):
        return CortexConfig.from_file(config_path)
    
    # Try to load from environment
    config = CortexConfig.from_env()
    
    # If no environment variables were set, use localhost defaults
    if config.talk_to_host_nic == "127.0.0.1":  # Default value unchanged
        return CortexPresets.localhost()
    
    return config


def save_example_config(path: str = "cortex_config.json") -> None:
    """Save an example configuration file with documentation."""
    config = CortexPresets.localhost()
    
    # Add comments as a separate dictionary
    example_data = {
        "_comment": "PyCortex Configuration File",
        "_documentation": {
            "talk_to_host_nic": "Local IP to send requests from ('0' = auto)",
            "host_nic": "IP of machine running Cortex",
            "host_multicast_addr": "Multicast address for data streaming",
            "host_port": "Port for communication with Cortex",
            "verbosity_level": "0=None, 1=Error, 2=Warning, 3=Info, 4=Debug",
            "dll_path": "Optional: full path to Cortex_SDK.dll"
        },
        **config.__dict__
    }
    
    with open(path, 'w') as f:
        json.dump(example_data, f, indent=2)
    
    print(f"Example configuration saved to: {path}")


if __name__ == "__main__":
    # Demo/test the configuration system
    print("PyCortex Configuration System Demo")
    print("=" * 40)
    
    # Show default config
    config = CortexPresets.localhost()
    print("Default localhost configuration:")
    print(config.get_network_summary())
    
    # Save example config
    save_example_config()
    
    print("\nConfiguration system ready!")
