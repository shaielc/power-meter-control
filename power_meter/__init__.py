"""
Keysight Power Meter Utilities

A Python package for discovering and controlling Keysight RF Power Meters
via VISA (USB, TCPIP, GPIB).
"""

__version__ = "0.1.0"

try:
    import pyvisa
except ImportError:
    import logging
    logger = logging.getLogger(__name__)
    logger.error("pyvisa not installed. Install with: pip install pyvisa pyvisa-py")
    raise

# Import main functions for easier access
from power_meter.resource_manager import create_resource_manager
from power_meter.discover_instruments import (
    discover_instruments,
    discover_resources,
    query_instrument_id,
    is_power_meter,
    get_interface_type,
)
from power_meter.calibrate import zero_calibrate_power_meter
from power_meter.measure import (
    configure_power_measurement,
    read_power,
    read_frequency,
    measure_once,
    measure_continuous,
)
from power_meter.exceptions import (
    PowerMeterError,
    DeviceNotFoundError,
    DeviceConnectionError,
    CalibrationError,
    MeasurementError,
    DiscoveryError,
)

__all__ = [
    '__version__',
    'create_resource_manager',
    'discover_instruments',
    'discover_resources',
    'query_instrument_id',
    'is_power_meter',
    'get_interface_type',
    'zero_calibrate_power_meter',
    'configure_power_measurement',
    'read_power',
    'read_frequency',
    'measure_once',
    'measure_continuous',
    # Exceptions
    'PowerMeterError',
    'DeviceNotFoundError',
    'DeviceConnectionError',
    'CalibrationError',
    'MeasurementError',
    'DiscoveryError',
]