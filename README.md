# PyCortex - Python Wrapper for Cortex Motion Capture SDK

A modern, configurable Python wrapper for the Cortex Motion Capture System SDK, providing easy access to real-time marker data, skeleton tracking, and system control.

## ✨ Features

- **🎯 Complete API Coverage**: All Cortex SDK functions mapped to Python
- **⚡ Real-time Streaming**: Live marker and skeleton data with callbacks  
- **🔧 Configuration System**: JSON/environment-based settings, no hardcoded values
- **🛡️ Type Safety**: Full type hints and modern Python practices
- **📦 Easy Installation**: `pip install -e .` or auto-detection
- **📊 Visualization Tools**: Built-in 3D plotting and console demos
- **🏗️ Cross-Architecture**: Supports both 32-bit and 64-bit Windows
- **⚙️ MATLAB Compatible**: Drop-in replacement for MATLAB workflows

## 🚀 Quick Start

### Installation

**Option 1: Development Installation**
```bash
git clone https://github.com/yourusername/pycortex.git
cd pycortex
pip install -e .                    # Editable install
pip install -e .[visualization]     # With visualization support
```

**Option 2: Production Installation**
```bash
pip install pycortex                # From PyPI (when available)
pip install pycortex[visualization] # With extras
```

**Option 3: Manual Setup**
1. Download/clone the repository
2. Place `Cortex_SDK.dll` in the project directory (auto-detected)
3. `pip install -e .` in the project directory

### Basic Usage

```python
from pycortex import CortexSDK

# Simple connection and status checking
sdk = CortexSDK()
if sdk.connect():
    print("✅ Connected to Cortex!")
    
    # Check system status
    status = sdk.get_connection_status()
    print(f"Status: {status}")
    
    # Get available bodies
    bodies = sdk.get_bodies()
    print(f"Bodies: {[b['name'] for b in bodies]}")
    
    sdk.disconnect()
```

### Advanced Usage

```python
# Full control with original API (still supported)
sdk = CortexSDK()
sdk.initialize(host_nic="192.168.1.100")

version = sdk.get_sdk_version()
print(f"SDK Version: {version}")
```

### Configuration Management

```python
from pycortex import CortexConfig, CortexPresets

# Method 1: Use presets
config = CortexPresets.localhost()          # For same machine
config = CortexPresets.remote_host("192.168.1.100")  # Remote Cortex
config = CortexPresets.matlab_compatible()  # Same as MATLAB setup

# Method 2: Customize settings
config = CortexConfig(
    host_nic="192.168.1.100",
    host_port=1002,              # Avoid conflicts
    verbosity_level=3            # More detailed logging
)

# Method 3: Load from file
config = CortexConfig.from_file("my_config.json")

# Method 4: Environment variables
# Set CORTEX_HOST_NIC=192.168.1.100 etc.
config = CortexConfig.from_env()

sdk = CortexSDK(config=config)
```

### Real-time Data Streaming

```python
from pycortex import CortexSDK

sdk = CortexSDK()
if not sdk.connect():
    print("Failed to connect")
    exit(1)

def on_frame(frame):
    print(f"Frame {frame.iFrame}: {frame.nBodies} bodies")
    
    # Access marker data
    for i in range(frame.nBodies):
        body = frame.BodyData[i]
        body_name = body.szName.decode().strip('\x00')
        print(f"  Body '{body_name}': {body.nMarkers} markers")

# Start streaming with simple method
if sdk.start_streaming(on_frame):
    print("✅ Streaming started!")
    input("Press Enter to stop...")

sdk.disconnect()
```

### Status Monitoring for Applications

```python
# Perfect for integration into larger projects
def check_cortex_status():
    sdk = CortexSDK()
    if sdk.connect():
        status = sdk.get_connection_status()
        sdk.disconnect()
        return status
    return {'connected': False}

# Usage in your application
status = check_cortex_status()
if status['connected'] and status['streaming']:
    print("✅ Cortex ready for data collection")
else:
    print("❌ Cortex not ready")
```

## 🎯 Examples and Testing

### Comprehensive Test
```bash
python examples/test.py                     # Full system test
python examples/test.py --host 192.168.1.100  # Remote host
python examples/test.py --duration 30          # Longer test
```

### Live Marker Streaming  
```bash
python examples/stream_markers.py           # Console output
python examples/stream_markers.py --mode viz         # 3D visualization
python examples/stream_markers.py --host 192.168.1.100  # Remote Cortex
```

### Command Line Tools
```bash
pycortex-test                               # After pip install
pycortex-demo --mode viz                    # Live visualization  
pycortex-config                             # Generate config file
```

## 📁 Project Structure

```
pycortex/
├── pycortex/                    # Main package
│   ├── __init__.py             # Package interface
│   ├── cortex_sdk.py           # Core SDK wrapper
│   ├── config.py               # Configuration system
│   └── Cortex_SDK.dll          # Bundled DLL (auto-detected)
├── examples/                   # Example scripts
│   ├── test.py                 # Comprehensive test suite
│   ├── stream_markers.py       # Live streaming demo
│   └── install_helper.py       # DLL setup assistant
├── setup.py                   # Package installation (legacy)
├── pyproject.toml             # Modern package config
├── README.md                  # Documentation
└── cortex_config.json         # Example configuration
```

## 🔧 DLL Location Options

The wrapper automatically searches for `Cortex_SDK.dll` in:

1. **Current working directory** (with `./` prefix for Windows)
2. **Same directory as the Python module**
3. **Common SDK installation paths**

You can also specify the path explicitly:
```python
sdk = CortexSDK(r"C:\path\to\your\Cortex_SDK.dll")
```

## 🎮 Available APIs

### Core Functions
- `get_sdk_version()` - Get SDK version info
- `initialize()` - Connect to Cortex host
- `exit()` - Clean shutdown
- `get_host_info()` - Host connection details

### Data Access
- `get_body_defs()` - Get tracked body definitions  
- `set_data_handler()` - Register real-time data callback
- `request()` - Send custom commands to Cortex
- `sky_command()` - Execute Sky scripting commands

### Configuration  
- `set_verbosity()` - Control logging level
- `configure_port_numbers()` - Network settings
- `set_client_communication_enabled()` - Enable SDK2 client mode

### Math Utilities
- `construct_rotation_matrix()` - Euler to rotation matrix
- `extract_euler_angles()` - Rotation matrix to Euler
- `euler_to_quaternion()` - Euler to quaternion conversion
- `quaternion_to_matrix()` - Quaternion to rotation matrix

## 🐛 Troubleshooting

### "Failed to load Cortex_SDK.dll"
- **Architecture mismatch**: Use 64-bit Python with `bin64/` DLL, or 32-bit Python with `bin32/` DLL
- **Missing Visual C++ Runtime**: Install Visual C++ Redistributable 2019+
- **DLL location**: Ensure `Cortex_SDK.dll` is in the project directory or provide full path

### "No Cortex host found"
- Ensure Cortex software is running and in Live Mode
- Check network connectivity between machines
- Verify firewall settings allow UDP multicast traffic

### Performance Issues
- Reduce data handler processing time
- Use queue-based threading for heavy computation
- Consider frame rate throttling in visualization

## 📋 Requirements

- **Operating System**: Windows (Cortex SDK is Windows-only)
- **Python**: 3.8+ (3.8+ required for `os.add_dll_directory()`)
- **Architecture**: Match Python architecture (32/64-bit) with DLL version
- **Dependencies**: 
  - Core: None (pure ctypes)
  - Visualization: `numpy`, `matplotlib`

## 📄 License

This project is licensed under the MIT License - see the LICENSE file for details.

## 🤝 Contributing

1. Fork the repository
2. Create a feature branch (`git checkout -b feature/amazing-feature`)
3. Commit your changes (`git commit -m 'Add amazing feature'`)
4. Push to the branch (`git push origin feature/amazing-feature`)
5. Open a Pull Request

## 📞 Support

For issues related to:
- **This Python wrapper**: Open an issue on GitHub
- **Cortex SDK itself**: Contact Motion Analysis Corporation
- **Cortex software**: Refer to official Cortex documentation

---

**Note**: This is an unofficial Python wrapper. Cortex and the Cortex SDK are products of Motion Analysis Corporation.
