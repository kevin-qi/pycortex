"""
PyCortex - Python wrapper for Cortex Motion Capture SDK

This package provides a complete Python interface to the Cortex SDK,
enabling real-time access to motion capture data, system control, and
mathematical utilities for 3D transformations.

Simple usage:
    from pycortex import CortexSDK
    
    sdk = CortexSDK()
    if sdk.connect():
        print("Connected!")
        print(f"Status: {sdk.get_connection_status()}")
        
        def on_frame(frame):
            print(f"Frame {frame.iFrame} received")
        
        sdk.start_streaming(on_frame)
        # ... do work ...
        sdk.disconnect()

Configuration:
    from pycortex import CortexConfig, CortexPresets
    
    # Use preset
    config = CortexPresets.localhost()
    sdk = CortexSDK(config=config)
    
    # Or customize
    config = CortexConfig(host_nic="192.168.1.100")
    sdk = CortexSDK(config=config)
"""

from .cortex_sdk import *
from .config import CortexConfig, CortexPresets, load_config, save_example_config

__version__ = "1.0.0"
__author__ = "PyCortex Contributors"
__email__ = "your.email@example.com"

# Package metadata
__all__ = cortex_sdk.__all__ + ['CortexConfig', 'CortexPresets', 'load_config', 'save_example_config']
