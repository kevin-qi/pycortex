"""
Comprehensive PyCortex streaming test and demonstration.

This script tests all major components:
- Configuration system
- Connection establishment  
- Body definitions
- Real-time data streaming
- Error handling

Usage:
    python stream_test.py                    # Use default config
    python stream_test.py --config custom.json    # Use custom config
    python stream_test.py --host 192.168.1.100    # Quick host override
"""

import sys
import os
import argparse
import threading
import time
from typing import List, Tuple

# Add parent directory to path for imports
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))

from pycortex import CortexSDK, CortexConfig, CortexPresets, sFrameOfData, XEMPTY

class CortexStreamTest:
    """Comprehensive test of PyCortex functionality."""
    
    def __init__(self, config: CortexConfig):
        self.config = config
        self.sdk = CortexSDK(config=config)
        self.frame_count = 0
        self.start_time = 0
        self.last_frame_time = 0
        self.running = False
        
    def test_connection(self) -> bool:
        """Test basic connection and SDK functionality."""
        print("🔧 Testing SDK Connection")
        print("=" * 50)
        
        try:
            # Test SDK version
            version = self.sdk.get_sdk_version()
            print(f"✅ SDK Version: {version[0]}.{version[1]}.{version[2]}.{version[3]}")
            
            # Show configuration being used
            print(f"📋 Configuration:")
            print(self.config.get_network_summary())
            
            # Initialize connection
            print(f"\n🌐 Initializing connection...")
            self.sdk.initialize()
            print(f"✅ Connection initialized")
            
            # Test host info
            info = self.sdk.get_host_info()
            if info.bFoundHost:
                host_ip = ".".join(str(int(b)) for b in info.HostMachineAddress)
                host_name = info.szHostMachineName.decode(errors="replace").strip("\x00")
                host_program = info.szHostProgramName.decode(errors="replace").strip("\x00")
                host_version = ".".join(str(int(b)) for b in info.HostProgramVersion)
                
                print(f"✅ Connected to Cortex:")
                print(f"   🖥️  Host: {host_name} ({host_ip})")
                print(f"   📦 Program: {host_program} v{host_version}")
                print(f"   ⏰ Last confirmation: {info.LatestConfirmationTime}")
                
                return True
            else:
                print("❌ No Cortex host found")
                print("💡 Make sure Cortex is running and SDKv2 is enabled")
                return False
                
        except Exception as e:
            print(f"❌ Connection test failed: {e}")
            return False
    
    def test_body_definitions(self) -> bool:
        """Test retrieving body definitions."""
        print(f"\n📊 Testing Body Definitions")
        print("=" * 50)
        
        try:
            body_defs = self.sdk.get_body_defs()
            print(f"✅ Retrieved body definitions:")
            print(f"   🎯 Tracked bodies: {body_defs.nBodyDefs}")
            print(f"   📈 Analog channels: {body_defs.nAnalogChannels}")
            print(f"   ⚖️  Force plates: {body_defs.nForcePlates}")
            
            if body_defs.nBodyDefs > 0:
                print(f"\n📋 Body Details:")
                for i in range(body_defs.nBodyDefs):
                    body = body_defs.BodyDefs[i]
                    name = body.szName.decode(errors="replace") if body.szName else f"Body_{i}"
                    print(f"   {i+1}. '{name}':")
                    print(f"      📍 Markers: {body.nMarkers}")
                    print(f"      🦴 DOFs: {body.nDofs}")
                    print(f"      🔗 Segments: {body.Hierarchy.nSegments}")
                return True
            else:
                print("⚠️  No tracked bodies found")
                print("💡 Create and track some markers/rigid bodies in Cortex")
                return False
                
        except Exception as e:
            print(f"❌ Body definitions test failed: {e}")
            return False
    
    def test_streaming(self, duration: int = 10) -> bool:
        """Test real-time data streaming."""
        print(f"\n📡 Testing Real-time Streaming ({duration}s)")
        print("=" * 50)
        
        frame_received = threading.Event()
        
        def on_frame(frame: sFrameOfData):
            self.frame_count += 1
            self.last_frame_time = time.time()
            
            if self.frame_count == 1:
                frame_received.set()
                print(f"✅ First frame received!")
                self.start_time = time.time()
            
            # Print updates every second
            if self.frame_count % 60 == 0:  # Assuming ~60 FPS
                elapsed = time.time() - self.start_time
                fps = self.frame_count / elapsed if elapsed > 0 else 0
                print(f"📈 Frame {frame.iFrame:6d} | Rate: {fps:5.1f} FPS | Bodies: {frame.nBodies}")
                
                # Show detailed marker data for first body
                if frame.nBodies > 0:
                    self._print_marker_positions(frame, 0)
        
        try:
            self.sdk.set_data_handler(on_frame)
            print(f"💡 Move your markers around to see data!")
            print(f"⚠️  Ensure Cortex is in Live Mode with SDKv2 enabled")
            print(f"")
            
            # Wait for first frame
            if not frame_received.wait(timeout=5.0):
                print(f"❌ No frames received within 5 seconds")
                print(f"💡 Check Cortex settings:")
                print(f"   - View → Live Mode")
                print(f"   - Edit → Preferences → Real-time → SDKv2 Enabled")
                return False
            
            # Stream for specified duration
            end_time = time.time() + duration
            while time.time() < end_time and self.running:
                time.sleep(0.1)
            
            # Final statistics
            elapsed = time.time() - self.start_time
            avg_fps = self.frame_count / elapsed if elapsed > 0 else 0
            
            print(f"\n📊 Streaming Statistics:")
            print(f"   ⏱️  Duration: {elapsed:.1f} seconds")
            print(f"   🎬 Total frames: {self.frame_count}")
            print(f"   📈 Average FPS: {avg_fps:.1f}")
            
            return self.frame_count > 0
            
        except Exception as e:
            print(f"❌ Streaming test failed: {e}")
            return False
    
    def _extract_markers(self, frame: sFrameOfData, body_index: int) -> List[Tuple[float, float, float]]:
        """Extract valid marker positions from a specific body."""
        if body_index >= frame.nBodies:
            return []
        
        body = frame.BodyData[body_index]
        markers = []
        
        for i in range(body.nMarkers):
            marker = body.Markers[i]
            x, y, z = float(marker[0]), float(marker[1]), float(marker[2])
            if x != XEMPTY and y != XEMPTY and z != XEMPTY:
                markers.append((x, y, z))
        
        return markers
    
    def _print_marker_positions(self, frame: sFrameOfData, body_index: int) -> None:
        """Print all marker positions for a body, showing NaN for untracked markers."""
        if body_index >= frame.nBodies:
            return
        
        body = frame.BodyData[body_index]
        body_name = body.szName.decode(errors='replace').strip('\x00')
        
        print(f"   📍 Body '{body_name}' markers ({body.nMarkers} total):")
        
        valid_count = 0
        for i in range(body.nMarkers):
            marker = body.Markers[i]
            x, y, z = float(marker[0]), float(marker[1]), float(marker[2])
            
            if x != XEMPTY and y != XEMPTY and z != XEMPTY:
                print(f"      Marker {i+1:2d}: ({x:8.1f}, {y:8.1f}, {z:8.1f})")
                valid_count += 1
            else:
                print(f"      Marker {i+1:2d}: (     NaN,      NaN,      NaN)")
        
        print(f"   📊 Valid/Total: {valid_count}/{body.nMarkers}")
    
    def run_comprehensive_test(self) -> bool:
        """Run all tests in sequence."""
        print("🚀 PyCortex Comprehensive Test")
        print("=" * 60)
        
        self.running = True
        
        try:
            # Test 1: Connection
            if not self.test_connection():
                return False
            
            # Test 2: Body definitions
            if not self.test_body_definitions():
                print("⚠️  Continuing without body definitions...")
            
            # Test 3: Streaming
            if not self.test_streaming(duration=10):
                return False
            
            print(f"\n🎉 All tests completed successfully!")
            print(f"✅ PyCortex is working correctly with your Cortex system")
            return True
            
        except KeyboardInterrupt:
            print(f"\n⏹️  Test interrupted by user")
            return False
        except Exception as e:
            print(f"\n❌ Test failed with error: {e}")
            return False
        finally:
            self.running = False
            try:
                self.sdk.exit()
            except:
                pass

def parse_args():
    """Parse command line arguments."""
    parser = argparse.ArgumentParser(description="PyCortex comprehensive test")
    parser.add_argument("--config", help="Path to JSON configuration file")
    parser.add_argument("--host", help="Quick override: Cortex host IP address")
    parser.add_argument("--port", type=int, help="Quick override: Cortex host port")
    parser.add_argument("--duration", type=int, default=10, help="Streaming test duration (seconds)")
    return parser.parse_args()

def main():
    args = parse_args()
    
    # Load configuration
    if args.config:
        config = CortexConfig.from_file(args.config)
        print(f"📄 Using config file: {args.config}")
    else:
        config = CortexPresets.localhost()
        print(f"📄 Using default localhost configuration")
    
    # Apply command line overrides
    if args.host:
        config.host_nic = args.host
        print(f"🌐 Host override: {args.host}")
    
    if args.port:
        config.host_port = args.port
        config.host_multicast_port = args.port
        print(f"🔌 Port override: {args.port}")
    
    # Run the test
    tester = CortexStreamTest(config)
    success = tester.run_comprehensive_test()
    
    if success:
        print(f"\n✅ SUCCESS: PyCortex is ready to use!")
        return 0
    else:
        print(f"\n❌ FAILED: Please check Cortex settings and try again")
        return 1

if __name__ == "__main__":
    exit(main())
