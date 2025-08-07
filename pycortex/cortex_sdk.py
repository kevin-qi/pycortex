"""
Python ctypes wrapper for Cortex_SDK.dll based on Cortex.h

This module maps the exported C API to Python and provides light convenience
wrappers. It aims to expose all functionality described in Cortex.h.

Usage example:

    from cortex_sdk import CortexSDK, maVerbosityLevel

    sdk = CortexSDK()  # searches for Cortex_SDK.dll in PATH/CWD
    version = sdk.get_sdk_version()
    print("SDK version:", version)

    # Optional: set log callback
    def on_log(level: int, msg: bytes) -> None:
        print(f"[SDK-{level}]", msg.decode(errors="replace"))

    sdk.set_error_msg_handler(on_log)

Notes:
- Many DLL functions return pointers to memory owned by the DLL ("hot" data).
  Do not free them and copy data if you need to keep it beyond the next call.
- This wrapper keeps references to Python callback objects to prevent GC.
"""

from __future__ import annotations

import os
import sys
import ctypes
from ctypes import (
    c_int,
    c_uint8,
    c_ubyte,
    c_float,
    c_double,
    c_char,
    c_char_p,
    c_bool,
    c_short,
    c_long,
    c_void_p,
    POINTER,
    Structure,
    Union,
)
from enum import IntEnum
from typing import Callable, Optional, Tuple, Dict, List, Any
import logging


# =====================================================================================
# Constants and basic types (mirroring Cortex.h)
# =====================================================================================

# Get logger for this module
logger = logging.getLogger(__name__)

MAX_N_BODIES: int = 100
XEMPTY: float = 9999999.0

# Rotation order constants
ZYX_ORDER = 1
XYZ_ORDER = 2
YXZ_ORDER = 3
YZX_ORDER = 4
ZXY_ORDER = 5
XZY_ORDER = 6
XYX_ORDER = 7
XZX_ORDER = 8
YZY_ORDER = 9
YXY_ORDER = 10
ZXZ_ORDER = 11
ZYZ_ORDER = 12


# =====================================================================================
# Enums
# =====================================================================================

class maReturnCode(IntEnum):
    RC_Okay = 0
    RC_GeneralError = 1
    RC_ApiError = 2
    RC_NetworkError = 3
    RC_TimeOut = 4
    RC_MemoryError = 5
    RC_Unrecognized = 6


class maVerbosityLevel(IntEnum):
    VL_None = 0
    VL_Error = 1
    VL_Warning = 2
    VL_Info = 3
    VL_Debug = 4


class maThreadPriority(IntEnum):
    TP_Default = 0
    TP_Lowest = 1
    TP_BelowNormal = 2
    TP_Normal = 3
    TP_AboveNormal = 4
    TP_Highest = 5


class maSkyReturnType(IntEnum):
    SKY_VOID = 0
    SKY_STRING = 1
    SKY_BOOL = 2
    SKY_CHAR = 3
    SKY_SHORT = 4
    SKY_INT = 5
    SKY_LONG = 6
    SKY_FLOAT = 7
    SKY_DOUBLE = 8


# =====================================================================================
# Array typedefs
# =====================================================================================

tSegmentData = c_double * 7  # X,Y,Z, aX,aY,aZ, Length
tMarkerData = c_float * 3  # X,Y,Z
tForceData = c_float * 7  # X,Y,Z, fX,fY,fZ, mZ
tDofData = c_double  # single value, usually angle in degrees
tCamTrackParameters = c_double * 14


# =====================================================================================
# Structs
# =====================================================================================


class sHostInfo(Structure):
    _fields_ = [
        ("bFoundHost", c_int),
        ("LatestConfirmationTime", c_int),
        ("szHostMachineName", c_char * 128),
        ("HostMachineAddress", c_ubyte * 4),
        ("szHostProgramName", c_char * 128),
        ("HostProgramVersion", c_ubyte * 4),
    ]


class sHierarchy(Structure):
    _fields_ = [
        ("nSegments", c_int),
        ("szSegmentNames", POINTER(c_char_p)),  # char**
        ("iParents", POINTER(c_int)),  # int*
    ]


class sBodyDef(Structure):
    _fields_ = [
        ("szName", c_char_p),
        ("nMarkers", c_int),
        ("szMarkerNames", POINTER(c_char_p)),
        ("Hierarchy", sHierarchy),
        ("nDofs", c_int),
        ("szDofNames", POINTER(c_char_p)),
    ]


class sAsyncDeviceChannel(Structure):
    _fields_ = [
        ("szDeviceName", c_char_p),
        ("szChannelName", c_char_p),
    ]


class sBodyDefs(Structure):
    _fields_ = [
        ("nBodyDefs", c_int),
        ("BodyDefs", sBodyDef * MAX_N_BODIES),
        ("nAnalogChannels", c_int),
        ("szAnalogChannelNames", POINTER(c_char_p)),
        ("nForcePlates", c_int),
        ("AnalogBitDepth", c_int),
        ("AnalogLoVoltage", POINTER(c_float)),
        ("AnalogHiVoltage", POINTER(c_float)),
        ("nAsyncDeviceChannels", c_int),
        ("AsyncDeviceChannels", POINTER(sAsyncDeviceChannel)),
        ("AllocatedSpace", c_void_p),
    ]


class sBodyData(Structure):
    _fields_ = [
        ("szName", c_char * 128),
        ("nMarkers", c_int),
        ("Markers", POINTER(tMarkerData)),
        ("fAvgMarkerResidual", c_float),
        ("nSegments", c_int),
        ("Segments", POINTER(tSegmentData)),
        ("nDofs", c_int),
        ("Dofs", POINTER(tDofData)),
        ("fAvgDofResidual", c_float),
        ("nIterations", c_int),
        ("ZoomEncoderValue", c_int),
        ("FocusEncoderValue", c_int),
        ("IrisEncoderValue", c_int),
        ("CamTrackParams", tCamTrackParameters),
        ("nEvents", c_int),
        ("Events", POINTER(c_char_p)),
    ]


class sAnalogData(Structure):
    _fields_ = [
        ("nAnalogChannels", c_int),
        ("nAnalogSamples", c_int),
        ("AnalogSamples", POINTER(c_short)),
        ("nForcePlates", c_int),
        ("nForceSamples", c_int),
        ("Forces", POINTER(tForceData)),
        ("nAngleEncoders", c_int),
        ("nAngleEncoderSamples", c_int),
        ("AngleEncoderSamples", POINTER(c_double)),
    ]


class sAsyncDeviceChannelData(Structure):
    _fields_ = [
        ("iChannel", c_int),
        ("nSamples", c_int),
        ("Stamps", POINTER(c_double)),
        ("Values", POINTER(c_double)),
    ]


class sAsyncDeviceData(Structure):
    _fields_ = [
        ("nChannels", c_int),
        ("Data", POINTER(sAsyncDeviceChannelData)),
    ]


class sRecordingStatus(Structure):
    _fields_ = [
        ("bRecording", c_int),
        ("iFirstFrame", c_int),
        ("iLastFrame", c_int),
        ("szFilename", c_char * 256),
    ]


class sTimeCode(Structure):
    _fields_ = [
        ("iStandard", c_int),
        ("iHours", c_int),
        ("iMinutes", c_int),
        ("iSeconds", c_int),
        ("iFrames", c_int),
    ]


class sFrameOfData(Structure):
    _fields_ = [
        ("iFrame", c_int),
        ("fDelay", c_float),
        ("nBodies", c_int),
        ("BodyData", sBodyData * MAX_N_BODIES),
        ("nUnidentifiedMarkers", c_int),
        ("UnidentifiedMarkers", POINTER(tMarkerData)),
        ("AnalogData", sAnalogData),
        ("AsyncDeviceData", sAsyncDeviceData),
        ("RecordingStatus", sRecordingStatus),
        ("TimeCode", sTimeCode),
    ]


class _SkyReturnData(Union):
    _fields_ = [
        ("String", c_char * 2048),
        ("Char", c_char),
        ("Bool", c_bool),
        ("Short", c_short),
        ("Int", c_int),
        ("Long", c_long),
        ("Float", c_float),
        ("Double", c_double),
    ]


class sSkyReturn(Structure):
    _fields_ = [
        ("ReturnCode", c_int),  # maReturnCode
        ("ReturnType", c_int),  # maSkyReturnType
        ("ReturnData", _SkyReturnData),
    ]


# =====================================================================================
# Callback types
# =====================================================================================

ERROR_MSG_HANDLER = ctypes.CFUNCTYPE(None, c_int, c_char_p)
DATA_HANDLER = ctypes.CFUNCTYPE(None, POINTER(sFrameOfData))


# =====================================================================================
# Loader and binding
# =====================================================================================


def _load_library(dll_path: Optional[str]) -> ctypes.CDLL:
    if dll_path is None:
        # Try to find Cortex_SDK.dll in common locations
        candidates = [
            "./Cortex_SDK.dll",  # Current working directory (Windows needs ./ prefix!)
            os.path.join(".", "Cortex_SDK.dll"),  # Alternative current dir syntax
            os.path.join(os.path.dirname(__file__), "Cortex_SDK.dll"),  # Same dir as this module
            # Common SDK installation patterns
            os.path.join(os.path.dirname(__file__), "Cortex_SDK_2.0.3", "bin64", "Cortex_SDK.dll"),
            os.path.join(os.getcwd(), "Cortex_SDK_2.0.3", "bin64", "Cortex_SDK.dll"),
        ]
        
        for candidate in candidates:
            if os.path.isfile(candidate):
                dll_path = candidate
                break
        else:
            dll_path = "Cortex_SDK.dll"  # Fallback to original behavior
    
    try:
        # Try both calling conventions - some Windows DLLs use stdcall
        try:
            # First try cdecl (typical for extern "C")
            return ctypes.CDLL(dll_path)
        except OSError:
            # If that fails, try stdcall (typical for Windows APIs)
            return ctypes.WinDLL(dll_path)
    except OSError as exc:
        # Provide helpful debug info
        cwd = os.getcwd()
        module_dir = os.path.dirname(__file__)
        error_msg = str(exc)
        
        hints = []
        if "126" in error_msg or "specified module could not be found" in error_msg.lower():
            hints.append("- Missing dependencies: Try copying ALL files from the original SDK bin64/ folder")
            hints.append("- Install Visual C++ Redistributable 2019+ if not already installed")
        if "193" in error_msg or "not a valid Win32 application" in error_msg.lower():
            hints.append("- Architecture mismatch: Ensure you're using 64-bit Python with bin64/ DLL")
        
        hint_text = "\n".join(hints) if hints else "- Check Windows Event Viewer for more detailed error info"
        
        raise RuntimeError(
            f"Failed to load '{dll_path}'.\n"
            f"Current working directory: {cwd}\n"
            f"Module directory: {module_dir}\n"
            f"Error details: {error_msg}\n"
            f"Troubleshooting:\n{hint_text}"
        ) from exc


def _bind_functions(lib: ctypes.CDLL) -> None:
    # int Cortex_GetSdkVersion(unsigned char Version[4]);
    lib.Cortex_GetSdkVersion.restype = c_int
    lib.Cortex_GetSdkVersion.argtypes = [ctypes.POINTER(c_uint8)]

    # int Cortex_SetVerbosityLevel(int iLevel);
    lib.Cortex_SetVerbosityLevel.restype = c_int
    lib.Cortex_SetVerbosityLevel.argtypes = [c_int]

    # int Cortex_GetVerbosityLevel();
    lib.Cortex_GetVerbosityLevel.restype = c_int
    lib.Cortex_GetVerbosityLevel.argtypes = []

    # int Cortex_SetMinTimeout(int msTimeout);
    lib.Cortex_SetMinTimeout.restype = c_int
    lib.Cortex_SetMinTimeout.argtypes = [c_int]

    # int Cortex_GetMinTimeout();
    lib.Cortex_GetMinTimeout.restype = c_int
    lib.Cortex_GetMinTimeout.argtypes = []

    # int Cortex_SetErrorMsgHandlerFunc(void (*MyFunction)(int iLogLevel, char* szLogMessage));
    lib.Cortex_SetErrorMsgHandlerFunc.restype = c_int
    lib.Cortex_SetErrorMsgHandlerFunc.argtypes = [ERROR_MSG_HANDLER]

    # int Cortex_SetDataHandlerFunc(void (*MyFunction)(sFrameOfData* pFrameOfData));
    lib.Cortex_SetDataHandlerFunc.restype = c_int
    lib.Cortex_SetDataHandlerFunc.argtypes = [DATA_HANDLER]

    # int Cortex_SendDataToClients(sFrameOfData* pFrameOfData);
    lib.Cortex_SendDataToClients.restype = c_int
    lib.Cortex_SendDataToClients.argtypes = [POINTER(sFrameOfData)]

    # void Cortex_SetClientCommunicationEnabled(int bEnabled);
    lib.Cortex_SetClientCommunicationEnabled.restype = None
    lib.Cortex_SetClientCommunicationEnabled.argtypes = [c_int]

    # int Cortex_IsClientCommunicationEnabled();
    lib.Cortex_IsClientCommunicationEnabled.restype = c_int
    lib.Cortex_IsClientCommunicationEnabled.argtypes = []

    # void Cortex_ClientCommunicationMaxHops(int MaxHops);
    lib.Cortex_ClientCommunicationMaxHops.restype = None
    lib.Cortex_ClientCommunicationMaxHops.argtypes = [c_int]

    # void Cortex_SetThreadPriorities(maThreadPriority, maThreadPriority, maThreadPriority);
    lib.Cortex_SetThreadPriorities.restype = None
    lib.Cortex_SetThreadPriorities.argtypes = [c_int, c_int, c_int]

    # int Cortex_ConfigurePortNumbers(int, int, int, int, int, int);
    lib.Cortex_ConfigurePortNumbers.restype = c_int
    lib.Cortex_ConfigurePortNumbers.argtypes = [c_int, c_int, c_int, c_int, c_int, c_int]

    # int Cortex_Initialize(char*, char*, char*, char*, char*);
    lib.Cortex_Initialize.restype = c_int
    lib.Cortex_Initialize.argtypes = [c_char_p, c_char_p, c_char_p, c_char_p, c_char_p]

    # int Cortex_GetPortNumbers(int*, int*, int*, int*, int*, int*);
    lib.Cortex_GetPortNumbers.restype = c_int
    lib.Cortex_GetPortNumbers.argtypes = [
        POINTER(c_int),
        POINTER(c_int),
        POINTER(c_int),
        POINTER(c_int),
        POINTER(c_int),
        POINTER(c_int),
    ]

    # int Cortex_GetAddresses(char*, char*, char*, char*, char*);
    # Use output buffers; declare as POINTER(c_char) for mutability
    lib.Cortex_GetAddresses.restype = c_int
    lib.Cortex_GetAddresses.argtypes = [
        POINTER(c_char),
        POINTER(c_char),
        POINTER(c_char),
        POINTER(c_char),
        POINTER(c_char),
    ]

    # int Cortex_GetHostInfo(sHostInfo *pHostInfo);
    lib.Cortex_GetHostInfo.restype = c_int
    lib.Cortex_GetHostInfo.argtypes = [POINTER(sHostInfo)]

    # int Cortex_Exit();
    lib.Cortex_Exit.restype = c_int
    lib.Cortex_Exit.argtypes = []

    # int Cortex_Request(char* szCommand, void** ppResponse, int *pnBytes);
    lib.Cortex_Request.restype = c_int
    lib.Cortex_Request.argtypes = [c_char_p, POINTER(c_void_p), POINTER(c_int)]

    # sSkyReturn *Cortex_SkyCommand(char *szCommand, int msTimeout);
    lib.Cortex_SkyCommand.restype = POINTER(sSkyReturn)
    lib.Cortex_SkyCommand.argtypes = [c_char_p, c_int]

    # sBodyDefs* Cortex_GetBodyDefs();
    lib.Cortex_GetBodyDefs.restype = POINTER(sBodyDefs)
    lib.Cortex_GetBodyDefs.argtypes = []

    # int Cortex_FreeBodyDefs(sBodyDefs* pBodyDefs);
    lib.Cortex_FreeBodyDefs.restype = c_int
    lib.Cortex_FreeBodyDefs.argtypes = [POINTER(sBodyDefs)]

    # int Cortex_CopyFrame(const sFrameOfData* pSrc, sFrameOfData* pDst);
    lib.Cortex_CopyFrame.restype = c_int
    lib.Cortex_CopyFrame.argtypes = [POINTER(sFrameOfData), POINTER(sFrameOfData)]

    # int Cortex_FreeFrame(sFrameOfData* pFrame);
    lib.Cortex_FreeFrame.restype = c_int
    lib.Cortex_FreeFrame.argtypes = [POINTER(sFrameOfData)]

    # int Cortex_SendHtr(sHierarchy *pHierarchy, tSegmentData *pFrame);
    lib.Cortex_SendHtr.restype = c_int
    lib.Cortex_SendHtr.argtypes = [POINTER(sHierarchy), POINTER(tSegmentData)]

    # int Cortex_SetMetered(bool bActive, float fFixedLatency);
    lib.Cortex_SetMetered.restype = c_int
    lib.Cortex_SetMetered.argtypes = [c_bool, c_float]

    # void Cortex_ConstructRotationMatrix(double angles[3], int order, double matrix[3][3])
    lib.Cortex_ConstructRotationMatrix.restype = None
    lib.Cortex_ConstructRotationMatrix.argtypes = [c_double * 3, c_int, (c_double * 3) * 3]

    # void Cortex_ExtractEulerAngles(double matrix[3][3], int order, double angles[3])
    lib.Cortex_ExtractEulerAngles.restype = None
    lib.Cortex_ExtractEulerAngles.argtypes = [(c_double * 3) * 3, c_int, c_double * 3]

    # void Cortex_EulerToQuaternion(double angles[3], int order, double q[4])
    lib.Cortex_EulerToQuaternion.restype = None
    lib.Cortex_EulerToQuaternion.argtypes = [c_double * 3, c_int, c_double * 4]

    # void Cortex_QuaternionToM3x3(double q[4], double m[3][3])
    lib.Cortex_QuaternionToM3x3.restype = None
    lib.Cortex_QuaternionToM3x3.argtypes = [c_double * 4, (c_double * 3) * 3]


# =====================================================================================
# Public high-level wrapper
# =====================================================================================


class CortexSDK:
    """High-level wrapper around Cortex_SDK.dll"""

    def __init__(self, dll_path: Optional[str] = None, config: Optional['CortexConfig'] = None) -> None:
        from .config import CortexConfig, load_config
        
        # Load configuration
        self.config = config if config is not None else load_config()
        
        # Use DLL path from config if not explicitly provided
        if dll_path is None:
            dll_path = self.config.dll_path
            
        self._lib = _load_library(dll_path)
        _bind_functions(self._lib)
        self._error_cb_ref: Optional[ERROR_MSG_HANDLER] = None
        self._data_cb_ref: Optional[DATA_HANDLER] = None
        self._initialized = False
        self._connected = False
        
        # Apply initial configuration
        self._apply_config_settings()

    def _apply_config_settings(self) -> None:
        """Apply configuration settings to the SDK."""
        # Set verbosity level
        self.set_verbosity(self.config.verbosity_level)
        
        # Set minimum timeout
        self.set_min_timeout_ms(self.config.min_timeout_ms)
        
        # Configure client communication
        self.set_client_communication_enabled(self.config.enable_client_communication)
        if self.config.enable_client_communication:
            self.set_client_communication_max_hops(self.config.client_max_hops)
        
        # Configure ports if needed (before initialize)
        if any([
            self.config.talk_to_host_port != 0,
            self.config.host_port != 1001,
            self.config.host_multicast_port != 1001,
        ]):
            self.configure_port_numbers(
                self.config.talk_to_host_port,
                self.config.host_port,
                self.config.host_multicast_port,
                self.config.talk_to_clients_request_port,
                self.config.talk_to_clients_multicast_port,
                self.config.clients_multicast_port,
            )

    # -------------------------------
    # Basic configuration
    # -------------------------------
    def get_sdk_version(self) -> Tuple[int, int, int, int]:
        version = (c_uint8 * 4)()
        rc = self._lib.Cortex_GetSdkVersion(version)
        if rc != maReturnCode.RC_Okay:
            raise RuntimeError(f"Cortex_GetSdkVersion failed with {rc}")
        return tuple(int(v) for v in version)  # ModuleID, Major, Minor, Bugfix

    def set_verbosity(self, level: maVerbosityLevel | int) -> None:
        rc = self._lib.Cortex_SetVerbosityLevel(int(level))
        if rc != maReturnCode.RC_Okay:
            raise RuntimeError(f"Cortex_SetVerbosityLevel failed with {rc}")

    def get_verbosity(self) -> maVerbosityLevel:
        return maVerbosityLevel(self._lib.Cortex_GetVerbosityLevel())

    def set_min_timeout_ms(self, ms: int) -> None:
        rc = self._lib.Cortex_SetMinTimeout(int(ms))
        if rc != maReturnCode.RC_Okay:
            raise RuntimeError(f"Cortex_SetMinTimeout failed with {rc}")

    def get_min_timeout_ms(self) -> int:
        return int(self._lib.Cortex_GetMinTimeout())

    # -------------------------------
    # Callbacks
    # -------------------------------
    def set_error_msg_handler(self, callback: Callable[[int, bytes], None]) -> None:
        def _trampoline(level: int, message: bytes) -> None:  # type: ignore[override]
            try:
                callback(level, message)
            except Exception as e:
                # Protect SDK thread from user callback exceptions
                # In debug builds, this could be logged to stderr
                import sys
                if hasattr(sys, 'gettrace') and sys.gettrace() is not None:
                    # Running in debugger - show the error
                    print(f"Error in error_msg_handler callback: {e}", file=sys.stderr)

        cb = ERROR_MSG_HANDLER(_trampoline)
        rc = self._lib.Cortex_SetErrorMsgHandlerFunc(cb)
        if rc != maReturnCode.RC_Okay:
            raise RuntimeError(f"Cortex_SetErrorMsgHandlerFunc failed with {rc}")
        self._error_cb_ref = cb

    def set_data_handler(self, callback: Callable[[sFrameOfData], None]) -> None:
        def _trampoline(p_frame: POINTER(sFrameOfData)) -> None:  # type: ignore[override]
            try:
                callback(p_frame.contents)
            except Exception as e:
                # Protect SDK thread from user callback exceptions
                # Data callbacks are performance-critical, so minimal error handling
                import sys
                if hasattr(sys, 'gettrace') and sys.gettrace() is not None:
                    # Running in debugger - show the error
                    print(f"Error in data_handler callback: {e}", file=sys.stderr)

        cb = DATA_HANDLER(_trampoline)
        rc = self._lib.Cortex_SetDataHandlerFunc(cb)
        if rc != maReturnCode.RC_Okay:
            raise RuntimeError(f"Cortex_SetDataHandlerFunc failed with {rc}")
        self._data_cb_ref = cb

    # -------------------------------
    # Client communication toggles
    # -------------------------------
    def set_client_communication_enabled(self, enabled: bool) -> None:
        self._lib.Cortex_SetClientCommunicationEnabled(1 if enabled else 0)

    def is_client_communication_enabled(self) -> bool:
        return bool(self._lib.Cortex_IsClientCommunicationEnabled())

    def set_client_communication_max_hops(self, max_hops: int) -> None:
        self._lib.Cortex_ClientCommunicationMaxHops(int(max_hops))

    def set_thread_priorities(
        self,
        listen_for_host: maThreadPriority | int,
        listen_for_data: maThreadPriority | int,
        listen_for_clients: maThreadPriority | int,
    ) -> None:
        self._lib.Cortex_SetThreadPriorities(
            int(listen_for_host), int(listen_for_data), int(listen_for_clients)
        )

    def configure_port_numbers(
        self,
        talk_to_host_port: int,
        host_port: int,
        host_multicast_port: int,
        talk_to_clients_request_port: int = 0,
        talk_to_clients_multicast_port: int = 0,
        clients_multicast_port: int = -1,
    ) -> None:
        rc = self._lib.Cortex_ConfigurePortNumbers(
            int(talk_to_host_port),
            int(host_port),
            int(host_multicast_port),
            int(talk_to_clients_request_port),
            int(talk_to_clients_multicast_port),
            int(clients_multicast_port),
        )
        if rc != maReturnCode.RC_Okay:
            raise RuntimeError(f"Cortex_ConfigurePortNumbers failed with {rc}")

    def initialize(
        self,
        talk_to_host_nic: Optional[str] = None,
        host_nic: Optional[str] = None,
        host_multicast_addr: Optional[str] = None,
        talk_to_clients_nic: Optional[str] = None,
        clients_multicast_addr: Optional[str] = None,
    ) -> None:
        """Initialize connection using config defaults if parameters not provided."""
        
        # Use config values as defaults
        talk_to_host_nic = talk_to_host_nic or self.config.talk_to_host_nic
        host_nic = host_nic or self.config.host_nic
        host_multicast_addr = host_multicast_addr or self.config.host_multicast_addr
        talk_to_clients_nic = talk_to_clients_nic or self.config.talk_to_clients_nic
        clients_multicast_addr = clients_multicast_addr or self.config.clients_multicast_addr
        
        def _to_c(s: Optional[str]) -> Optional[bytes]:
            if s is None or s == "0":
                return None
            return s.encode("ascii")

        rc = self._lib.Cortex_Initialize(
            _to_c(talk_to_host_nic),
            _to_c(host_nic),
            _to_c(host_multicast_addr),
            _to_c(talk_to_clients_nic),
            _to_c(clients_multicast_addr),
        )
        if rc != maReturnCode.RC_Okay:
            raise RuntimeError(f"Cortex_Initialize failed with {rc}")
        
        self._initialized = True
        # Check if we can find a host
        info = self.get_host_info()
        self._connected = bool(info.bFoundHost)

    # -------------------------------
    # Status and connection utilities
    # -------------------------------
    def is_initialized(self) -> bool:
        """Check if SDK has been initialized."""
        return self._initialized
    
    def is_connected(self) -> bool:
        """Check if connected to Cortex host."""
        if not self._initialized:
            return False
        # Refresh connection status
        try:
            info = self.get_host_info()
            self._connected = bool(info.bFoundHost)
            return self._connected
        except (RuntimeError, OSError, AttributeError) as e:
            # Handle specific SDK errors (network issues, DLL problems, struct access)
            logger.debug(f"Connection check failed: {e}")
            self._connected = False
            return False
    
    def is_streaming(self) -> bool:
        """Check if Cortex is actively streaming data."""
        if not self.is_connected():
            return False
        try:
            # Check if we can get body definitions (indicates streaming capability)
            defs = self.get_body_defs()
            return defs is not None and defs.nBodyDefs >= 0
        except (RuntimeError, OSError, AttributeError) as e:
            # Handle specific SDK errors - body defs request failed
            logger.debug(f"Streaming check failed: {e}")
            return False
    
    def is_recording(self) -> bool:
        """Check if Cortex is currently recording."""
        if not self.is_connected():
            return False
        try:
            # Use a request to check recording status
            rc, response_ptr, nbytes = self.request("GetRecordingStatus")
            if rc == maReturnCode.RC_Okay and nbytes > 0:
                # If we got a response, try to parse recording status
                # This is a simple heuristic - recording status requests typically succeed when recording
                return True
            return False
        except (RuntimeError, OSError, ValueError) as e:
            # Handle SDK request failures
            return False
    
    def get_connection_status(self) -> Dict[str, bool]:
        """Get comprehensive connection status."""
        return {
            'initialized': self.is_initialized(),
            'connected': self.is_connected(),
            'streaming': self.is_streaming(),
            'recording': self.is_recording()
        }
    
    def get_cortex_info(self) -> Optional[Dict[str, Any]]:
        """Get Cortex host information in a simple dict format."""
        if not self.is_connected():
            return None
        
        try:
            info = self.get_host_info()
            host_ip = ".".join(str(int(b)) for b in info.HostMachineAddress)
            host_name = info.szHostMachineName.decode(errors="replace").strip("\x00")
            host_program = info.szHostProgramName.decode(errors="replace").strip("\x00")
            host_version = ".".join(str(int(b)) for b in info.HostProgramVersion)
            
            return {
                'host_name': host_name,
                'host_ip': host_ip,
                'program_name': host_program,
                'program_version': host_version,
                'last_confirmation': info.LatestConfirmationTime
            }
        except (RuntimeError, AttributeError, UnicodeDecodeError) as e:
            # Handle SDK errors, struct access issues, or string decoding problems
            return None

    # -------------------------------
    # Simplified convenience methods
    # -------------------------------
    def connect(self, **kwargs) -> bool:
        """
        Simple connection method that combines initialization with status checking.
        
        Args:
            **kwargs: Any arguments to pass to initialize()
            
        Returns:
            bool: True if successfully connected, False otherwise
        """
        try:
            self.initialize(**kwargs)
            return self.is_connected()
        except (RuntimeError, OSError, ValueError) as e:
            # Handle SDK initialization errors specifically
            return False
    
    def start_streaming(self, callback: Callable[[sFrameOfData], None]) -> bool:
        """
        Simplified method to start data streaming.
        
        Args:
            callback: Function to call when frame data arrives
            
        Returns:
            bool: True if streaming started successfully
        """
        try:
            if not self.is_connected():
                return False
            self.set_data_handler(callback)
            return True
        except (RuntimeError, OSError) as e:
            # Handle SDK data handler registration errors
            return False
    
    def get_bodies(self) -> List[Dict[str, Any]]:
        """
        Get body definitions in a simple list of dictionaries.
        
        Returns:
            List of body information dictionaries
        """
        bodies = []
        try:
            if not self.is_connected():
                return bodies
                
            body_defs = self.get_body_defs()
            if body_defs is None:
                return bodies
                
            for i in range(body_defs.nBodyDefs):
                body = body_defs.BodyDefs[i]
                name = body.szName.decode(errors="replace") if body.szName else f"Body_{i}"
                bodies.append({
                    'name': name,
                    'markers': body.nMarkers,
                    'dofs': body.nDofs,
                    'segments': body.Hierarchy.nSegments
                })
        except (RuntimeError, AttributeError, UnicodeDecodeError) as e:
            # Handle SDK errors, struct access issues, or string decoding problems
            # Return empty list rather than failing
            pass
        return bodies
    
    def get_marker_positions(self, body_name: Optional[str] = None) -> Dict[str, List[Tuple[float, float, float]]]:
        """
        Get current marker positions for all bodies or a specific body.
        
        Args:
            body_name: Optional body name to filter by
            
        Returns:
            Dictionary mapping body names to lists of (x, y, z) positions
            
        Note:
            This is a placeholder method. Marker positions are only available 
            in frame callbacks during streaming. This method serves as a template
            for users to implement position tracking in their applications.
        """
        # This method is intentionally minimal - actual marker positions
        # are only available during streaming via frame callbacks
        return {}
    
    def disconnect(self) -> None:
        """Simplified disconnect method."""
        try:
            self.exit()
        except (RuntimeError, OSError) as e:
            # Log SDK exit errors but don't fail
            pass
        finally:
            # Always update state regardless of exit() success
            self._initialized = False
            self._connected = False

    def get_port_numbers(self) -> Tuple[int, int, int, int, int, int]:
        a = c_int()
        b = c_int()
        c = c_int()
        d = c_int()
        e = c_int()
        f = c_int()
        rc = self._lib.Cortex_GetPortNumbers(
            ctypes.byref(a), ctypes.byref(b), ctypes.byref(c), ctypes.byref(d), ctypes.byref(e), ctypes.byref(f)
        )
        if rc != maReturnCode.RC_Okay:
            raise RuntimeError(f"Cortex_GetPortNumbers failed with {rc}")
        return a.value, b.value, c.value, d.value, e.value, f.value

    def get_addresses(self, buffer_size: int = 64) -> Tuple[str, str, str, str, str]:
        bufs = [ctypes.create_string_buffer(buffer_size) for _ in range(5)]
        rc = self._lib.Cortex_GetAddresses(
            bufs[0], bufs[1], bufs[2], bufs[3], bufs[4]
        )
        if rc != maReturnCode.RC_Okay:
            raise RuntimeError(f"Cortex_GetAddresses failed with {rc}")
        return tuple(b.value.decode(errors="replace") for b in bufs)  # type: ignore[return-value]

    def get_host_info(self) -> sHostInfo:
        info = sHostInfo()
        rc = self._lib.Cortex_GetHostInfo(ctypes.byref(info))
        if rc != maReturnCode.RC_Okay:
            raise RuntimeError(f"Cortex_GetHostInfo failed with {rc}")
        return info

    def exit(self) -> None:
        rc = self._lib.Cortex_Exit()
        if rc != maReturnCode.RC_Okay:
            raise RuntimeError(f"Cortex_Exit failed with {rc}")

    # -------------------------------
    # Requests and Sky commands
    # -------------------------------
    def request(self, command: str) -> Tuple[int, int, int]:
        """Send a request string to Cortex.

        Returns (return_code, response_ptr, num_bytes)
        """
        p_response = c_void_p()
        nbytes = c_int()
        rc = self._lib.Cortex_Request(command.encode("ascii"), ctypes.byref(p_response), ctypes.byref(nbytes))
        return int(rc), int(ctypes.cast(p_response, c_void_p).value or 0), int(nbytes.value)

    def sky_command(self, command: str, timeout_ms: int) -> sSkyReturn:
        result_ptr = self._lib.Cortex_SkyCommand(command.encode("ascii"), int(timeout_ms))
        if not result_ptr:
            raise RuntimeError("Cortex_SkyCommand returned NULL")
        return result_ptr.contents

    # -------------------------------
    # Body defs and frames
    # -------------------------------
    def get_body_defs(self) -> sBodyDefs:
        p = self._lib.Cortex_GetBodyDefs()
        if not p:
            raise RuntimeError("Cortex_GetBodyDefs returned NULL")
        return p.contents

    def free_body_defs(self, body_defs: sBodyDefs) -> None:
        rc = self._lib.Cortex_FreeBodyDefs(ctypes.byref(body_defs))
        if rc != maReturnCode.RC_Okay:
            raise RuntimeError(f"Cortex_FreeBodyDefs failed with {rc}")

    def copy_frame(self, src: sFrameOfData) -> sFrameOfData:
        dst = sFrameOfData()
        rc = self._lib.Cortex_CopyFrame(ctypes.byref(src), ctypes.byref(dst))
        if rc != maReturnCode.RC_Okay:
            raise RuntimeError(f"Cortex_CopyFrame failed with {rc}")
        return dst

    def free_frame(self, frame: sFrameOfData) -> None:
        rc = self._lib.Cortex_FreeFrame(ctypes.byref(frame))
        if rc != maReturnCode.RC_Okay:
            raise RuntimeError(f"Cortex_FreeFrame failed with {rc}")

    def send_htr(self, hierarchy: sHierarchy, frame_segments: tSegmentData) -> None:
        rc = self._lib.Cortex_SendHtr(ctypes.byref(hierarchy), ctypes.byref(frame_segments))
        if rc != maReturnCode.RC_Okay:
            raise RuntimeError(f"Cortex_SendHtr failed with {rc}")

    def set_metered(self, active: bool, fixed_latency: float) -> None:
        rc = self._lib.Cortex_SetMetered(bool(active), c_float(fixed_latency))
        if rc != maReturnCode.RC_Okay:
            raise RuntimeError(f"Cortex_SetMetered failed with {rc}")

    # -------------------------------
    # Math utilities
    # -------------------------------
    def construct_rotation_matrix(self, angles_deg: Tuple[float, float, float], order: int) -> Tuple[Tuple[float, float, float], Tuple[float, float, float], Tuple[float, float, float]]:
        in_angles = (c_double * 3)(*map(float, angles_deg))
        matrix = ((c_double * 3) * 3)()
        self._lib.Cortex_ConstructRotationMatrix(in_angles, int(order), matrix)
        return (
            (matrix[0][0], matrix[0][1], matrix[0][2]),
            (matrix[1][0], matrix[1][1], matrix[1][2]),
            (matrix[2][0], matrix[2][1], matrix[2][2]),
        )

    def extract_euler_angles(self, matrix: Tuple[Tuple[float, float, float], Tuple[float, float, float], Tuple[float, float, float]], order: int) -> Tuple[float, float, float]:
        m = ((c_double * 3) * 3)()
        for i in range(3):
            for j in range(3):
                m[i][j] = float(matrix[i][j])
        angles = (c_double * 3)()
        self._lib.Cortex_ExtractEulerAngles(m, int(order), angles)
        return (angles[0], angles[1], angles[2])

    def euler_to_quaternion(self, angles_deg: Tuple[float, float, float], order: int) -> Tuple[float, float, float, float]:
        in_angles = (c_double * 3)(*map(float, angles_deg))
        q = (c_double * 4)()
        self._lib.Cortex_EulerToQuaternion(in_angles, int(order), q)
        return (q[0], q[1], q[2], q[3])

    def quaternion_to_matrix(self, q_xyzw: Tuple[float, float, float, float]) -> Tuple[Tuple[float, float, float], Tuple[float, float, float], Tuple[float, float, float]]:
        q = (c_double * 4)(*map(float, q_xyzw))
        m = ((c_double * 3) * 3)()
        self._lib.Cortex_QuaternionToM3x3(q, m)
        return (
            (m[0][0], m[0][1], m[0][2]),
            (m[1][0], m[1][1], m[1][2]),
            (m[2][0], m[2][1], m[2][2]),
        )


__all__ = [
    # Enums
    "maReturnCode",
    "maVerbosityLevel",
    "maThreadPriority",
    "maSkyReturnType",
    # Constants
    "MAX_N_BODIES",
    "XEMPTY",
    "ZYX_ORDER",
    "XYZ_ORDER",
    "YXZ_ORDER",
    "YZX_ORDER",
    "ZXY_ORDER",
    "XZY_ORDER",
    "XYX_ORDER",
    "XZX_ORDER",
    "YZY_ORDER",
    "YXY_ORDER",
    "ZXZ_ORDER",
    "ZYZ_ORDER",
    # Structs
    "sHostInfo",
    "sHierarchy",
    "sBodyDef",
    "sAsyncDeviceChannel",
    "sBodyDefs",
    "sBodyData",
    "sAnalogData",
    "sAsyncDeviceChannelData",
    "sAsyncDeviceData",
    "sRecordingStatus",
    "sTimeCode",
    "sFrameOfData",
    "sSkyReturn",
    # Arrays
    "tSegmentData",
    "tMarkerData",
    "tForceData",
    "tDofData",
    "tCamTrackParameters",
    # Wrapper
    "CortexSDK",
]


