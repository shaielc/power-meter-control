"""
Power measurement module for Keysight power meters.
"""

import sys
import time
from typing import Optional, Dict
from power_meter.resource_manager import create_resource_manager
from power_meter.discover_instruments import discover_instruments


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
    """
    rm = create_resource_manager()
    devices = discover_instruments(interface_filter=interface_filter)

    if not devices:
        print(f"No power meters found on {interface_filter or 'any'} "
              "interface", file=sys.stderr)
        sys.exit(1)

    if len(devices) > 1:
        print(f"Found {len(devices)} devices:")
        for i, dev in enumerate(devices, 1):
            print(f"  {i}. {dev['resource']} - {dev['idn']}")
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

    Note:
        Press Ctrl+C to stop monitoring
    """
    rm = create_resource_manager()
    devices = discover_instruments(interface_filter=interface_filter)

    if not devices:
        print(f"No power meters found on {interface_filter or 'any'} "
              "interface", file=sys.stderr)
        sys.exit(1)

    if len(devices) > 1:
        print(f"Found {len(devices)} devices:")
        for i, dev in enumerate(devices, 1):
            print(f"  {i}. {dev['resource']} - {dev['idn']}")
        choice = int(input(f"Choose device (1-{len(devices)}): ")) - 1
        device = devices[choice]
    else:
        device = devices[0]

    print(f"Connecting to: {device['resource']}")
    inst = rm.open_resource(device['resource'])

    # Configure termination
    inst.write_termination = '\n'
    inst.read_termination = '\n'

    # Configure measurement
    print(f"Configuring: Range={range_dbm}dBm, Freq={freq_ghz}GHz")
    configure_power_measurement(inst, range_dbm, 1, freq_ghz)

    print("\nMonitoring power (Ctrl+C to stop)...")
    print("Power (dBm)      Frequency (GHz)")
    print("-" * 40)

    try:
        while True:
            power = read_power(inst)
            frequency = read_frequency(inst) / 1e9  # Convert to GHz

            print(f'\r{power:>12.3f}     {frequency:>12.6f}',
                  end='', flush=True)

            time.sleep(interval)

    except KeyboardInterrupt:
        print("\n\nStopped monitoring.")
    finally:
        inst.close()
