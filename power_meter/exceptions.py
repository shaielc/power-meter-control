"""
Custom exceptions for power_meter package.
"""


class PowerMeterError(Exception):
    """Base exception for all power meter errors."""
    pass


class DeviceNotFoundError(PowerMeterError):
    """Raised when no devices are found on the specified interface."""
    pass


class DeviceConnectionError(PowerMeterError):
    """Raised when unable to connect to a device."""
    pass


class CalibrationError(PowerMeterError):
    """Raised when calibration fails."""
    pass


class MeasurementError(PowerMeterError):
    """Raised when measurement fails."""
    pass


class DiscoveryError(PowerMeterError):
    """Raised when device discovery fails."""
    pass
