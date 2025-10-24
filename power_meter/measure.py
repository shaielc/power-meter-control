"""
Power measurement module for Keysight power meters.
"""

import logging
import time
from typing import Optional, Dict
from power_meter.resource_manager import create_resource_manager
from power_meter.discover_instruments import discover_instruments
from power_meter.exceptions import DeviceNotFoundError, MeasurementError

logger = logging.getLogger(__name__)


def configure_power_measurement(
    inst,
    range_dbm: float = -24.0,
    channel: int = 1,
    freq_ghz: Optional[float] = None
) -> None:
    """
    Configure power measurement on the instrument.

    Args:
        inst: PyVISA instrument instance
        range_dbm: Expected power range in dBm
        channel: Measurement channel (default: 1)
        freq_ghz: Frequency in GHz (optional)
    """
    # Configure power measurement
    inst.write(f'CONF:POW:AC {range_dbm},DEF,(@{channel})')
    inst.query('*OPC?')

    # Set frequency if provided
    if freq_ghz is not None:
        inst.write(f'FREQ {freq_ghz}GHz')

    # Enable continuous measurement
    inst.write('INIT:CONT 1')
    logger.info(f'Applied Freq: {inst.query("FREQ?")}')


def read_power(inst) -> float:
    """
    Read current power measurement.

    Args:
        inst: PyVISA instrument instance

    Returns:
        Power measurement value in current units
    """
    result = inst.query('FETCH?').strip()
    return float(result)


def read_frequency(inst) -> float:
    """
    Read current frequency setting.

    Args:
        inst: PyVISA instrument instance

    Returns:
        Frequency in Hz
    """
    result = inst.query('FREQ?').strip()
    return float(result)


def measure_once(
    interface_filter: Optional[str] = 'USB',
    range_dbm: float = -24.0,
    freq_ghz: Optional[float] = None
) -> Dict[str, float]:
    """
    Take a single power measurement.

    Args:
        interface_filter: Interface type ('USB', 'TCPIP', 'GPIB', or None)
        range_dbm: Expected power range in dBm
        freq_ghz: Frequency in GHz

    Returns:
        Dictionary with 'power' and 'frequency' keys

    Raises:
        DeviceNotFoundError: If no devices are found
        MeasurementError: If measurement fails
    """
    rm = create_resource_manager()
    devices = discover_instruments(interface_filter=interface_filter)

    if not devices:
        raise DeviceNotFoundError(
            f"No power meters found on {interface_filter or 'any'} interface"
        )

    if len(devices) > 1:
        logger.info("Found %d devices:", len(devices))
        for i, dev in enumerate(devices, 1):
            logger.info("  %d. %s - %s", i, dev['resource'], dev['idn'])
        choice = int(input(f"Choose device (1-{len(devices)}): ")) - 1
        device = devices[choice]
    else:
        device = devices[0]

    inst = rm.open_resource(device['resource'])

    # Configure termination
    inst.write_termination = '\n'
    inst.read_termination = '\n'

    # Configure measurement
    configure_power_measurement(inst, range_dbm, 1, freq_ghz)

    # Wait a bit for measurement to stabilize
    time.sleep(0.5)

    # Read values
    power = read_power(inst)
    frequency = read_frequency(inst)

    inst.close()

    return {
        'power': power,
        'frequency': frequency
    }


def measure_continuous(
    interface_filter: Optional[str] = 'USB',
    range_dbm: float = -24.0,
    freq_ghz: Optional[float] = None,
    interval: float = 0.1
) -> None:
    """
    Continuously monitor power measurements.

    Args:
        interface_filter: Interface type ('USB', 'TCPIP', 'GPIB', or None)
        range_dbm: Expected power range in dBm
        freq_ghz: Frequency in GHz
        interval: Update interval in seconds

    Raises:
        DeviceNotFoundError: If no devices are found
        MeasurementError: If measurement fails

    Note:
        Press Ctrl+C to stop monitoring
    """
    rm = create_resource_manager()
    devices = discover_instruments(interface_filter=interface_filter)

    if not devices:
        raise DeviceNotFoundError(
            f"No power meters found on {interface_filter or 'any'} interface"
        )

    if len(devices) > 1:
        logger.info("Found %d devices:", len(devices))
        for i, dev in enumerate(devices, 1):
            logger.info("  %d. %s - %s", i, dev['resource'], dev['idn'])
        choice = int(input(f"Choose device (1-{len(devices)}): ")) - 1
        device = devices[choice]
    else:
        device = devices[0]

    logger.info("Connecting to: %s", device['resource'])
    inst = rm.open_resource(device['resource'])

    # Configure termination
    inst.write_termination = '\n'
    inst.read_termination = '\n'

    # Configure measurement
    logger.info("Configuring: Range=%sdBm, Freq=%sGHz", range_dbm, freq_ghz)
    configure_power_measurement(inst, range_dbm, 1, freq_ghz)

    logger.info("Monitoring power (Ctrl+C to stop)...")
    logger.info("Power (dBm)      Frequency (GHz)")
    logger.info("-" * 40)

    try:
        while True:
            power = read_power(inst)
            frequency = read_frequency(inst) / 1e9  # Convert to GHz

            # Log measurement at INFO level
            # Use carriage return to overwrite line (won't work well with logging)
            # So we just log each measurement on a new line
            logger.info("%12.3f     %12.6f", power, frequency)

            time.sleep(interval)

    except KeyboardInterrupt:
        logger.info("Stopped monitoring.")
    finally:
        inst.close()
