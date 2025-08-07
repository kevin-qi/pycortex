"""
Simple usage examples demonstrating the improved PyCortex API.

This shows how to use the simplified, intuitive interface for common tasks.
"""

import sys
import os
import time

# Add parent directory to path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))

from pycortex import CortexSDK, CortexPresets

def basic_connection_example():
    """Basic connection and status checking."""
    print("🔗 Basic Connection Example")
    print("=" * 40)
    
    # Simple connection
    sdk = CortexSDK()
    
    if sdk.connect():
        print("✅ Connected to Cortex!")
        
        # Check status
        status = sdk.get_connection_status()
        print(f"📊 Status: {status}")
        
        # Get Cortex info
        info = sdk.get_cortex_info()
        if info:
            print(f"🖥️  Host: {info['host_name']} ({info['host_ip']})")
            print(f"📦 Program: {info['program_name']} v{info['program_version']}")
        
        # Get bodies
        bodies = sdk.get_bodies()
        print(f"🎯 Bodies: {len(bodies)}")
        for body in bodies:
            print(f"  - {body['name']}: {body['markers']} markers")
        
        sdk.disconnect()
    else:
        print("❌ Failed to connect to Cortex")

def streaming_example():
    """Streaming data with simplified API."""
    print("\n📡 Streaming Example")
    print("=" * 40)
    
    sdk = CortexSDK()
    
    if not sdk.connect():
        print("❌ Cannot connect to Cortex")
        return
    
    frame_count = 0
    
    def on_frame(frame):
        nonlocal frame_count
        frame_count += 1
        
        if frame_count % 60 == 0:  # Print every ~second
            print(f"📈 Frame {frame.iFrame}: {frame.nBodies} bodies")
            
            # Show marker data
            for i in range(frame.nBodies):
                body = frame.BodyData[i]
                name = body.szName.decode(errors='replace').strip('\x00')
                valid_markers = 0
                
                for j in range(body.nMarkers):
                    marker = body.Markers[j]
                    x, y, z = float(marker[0]), float(marker[1]), float(marker[2])
                    if x != 9999999.0 and y != 9999999.0 and z != 9999999.0:
                        valid_markers += 1
                
                print(f"  📍 {name}: {valid_markers}/{body.nMarkers} markers visible")
    
    if sdk.start_streaming(on_frame):
        print("✅ Streaming started - move your markers!")
        print("⏱️  Streaming for 5 seconds...")
        time.sleep(5)
        print(f"📊 Received {frame_count} frames")
    else:
        print("❌ Failed to start streaming")
    
    sdk.disconnect()

def status_monitoring_example():
    """Example of monitoring Cortex status."""
    print("\n📋 Status Monitoring Example")
    print("=" * 40)
    
    sdk = CortexSDK()
    
    # Check all status indicators
    print(f"🔧 Initialized: {sdk.is_initialized()}")
    
    if sdk.connect():
        print(f"🌐 Connected: {sdk.is_connected()}")
        print(f"📡 Streaming: {sdk.is_streaming()}")
        print(f"🔴 Recording: {sdk.is_recording()}")
        
        # Comprehensive status
        status = sdk.get_connection_status()
        print(f"📊 Full status: {status}")
        
        sdk.disconnect()

def configuration_example():
    """Example using different configurations."""
    print("\n⚙️ Configuration Example")
    print("=" * 40)
    
    # Method 1: Default (localhost)
    sdk1 = CortexSDK()
    print(f"Default config: {sdk1.config.get_network_summary()}")
    
    # Method 2: Preset
    config = CortexPresets.localhost()
    sdk2 = CortexSDK(config=config)
    print(f"Preset config: Connected = {sdk2.connect()}")
    sdk2.disconnect()
    
    # Method 3: Custom
    from pycortex import CortexConfig
    custom_config = CortexConfig(
        host_nic="127.0.0.1",
        host_port=1002,  # Different port
        verbosity_level=1  # Less verbose
    )
    sdk3 = CortexSDK(config=custom_config)
    print(f"Custom config: host_port = {custom_config.host_port}")

def main():
    """Run all examples."""
    print("🚀 PyCortex Simplified API Examples")
    print("=" * 50)
    
    try:
        basic_connection_example()
        streaming_example()
        status_monitoring_example()
        configuration_example()
        
        print("\n✅ All examples completed!")
        
    except KeyboardInterrupt:
        print("\n⏹️ Stopped by user")
    except Exception as e:
        print(f"\n❌ Error: {e}")

if __name__ == "__main__":
    main()
