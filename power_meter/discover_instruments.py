#!/usr/bin/env python3
"""
Discover Keysight RF Power Meters and other VISA instruments.

This module can be used as a standalone script or imported to discover
instruments programmatically.
"""

import argparse
import logging
import sys
from typing import List, Dict, Optional
import pyvisa
from power_meter.resource_manager import create_resource_manager
from power_meter.exceptions import DiscoveryError, DeviceNotFoundError

logger = logging.getLogger(__name__)


def discover_resources(rm: pyvisa.ResourceManager,
                       interface_filter: Optional[str] = None) -> List[str]:
    """
    Discover all VISA resources, optionally filtered by interface type.

    Args:
        rm: PyVISA ResourceManager instance
        interface_filter: Filter string like 'USB', 'TCPIP', 'GPIB', or None for all

    Returns:
        List of resource strings
    """
    if interface_filter:
        query = f"{interface_filter}?*::INSTR"
    else:
        query = "?*::INSTR"

    resources = rm.list_resources(query)
    return list(resources)


def query_instrument_id(rm: pyvisa.ResourceManager, resource: str) -> Optional[str]:
    """
    Query instrument identification string.

    Args:
        rm: PyVISA ResourceManager instance
        resource: Resource string to query

    Returns:
        IDN string or None if query failed
    """
    inst = rm.open_resource(resource)
    inst.timeout = 2000  # 2 second timeout
    idn = inst.query('*IDN?').strip()
    inst.close()
    return idn


def is_power_meter(idn: str) -> bool:
    """
    Check if the instrument identification suggests it's a power meter.

    Args:
        idn: Instrument identification string

    Returns:
        True if the device appears to be a power meter
    """
    if not idn:
        return False

    idn_lower = idn.lower()
    # Common power meter model patterns
    power_meter_indicators = [
        'power meter',
        'u2000',
        'u2001',
        'u2002',
        'u2004',
        'n1911',
        'n1912',
        'n1913',
        'n1914',
        'e4416',
        'e4417',
        'e4418',
        'e4419',
        'epm',
    ]

    return any(indicator in idn_lower for indicator in power_meter_indicators)


def get_interface_type(resource: str) -> str:
    """
    Extract interface type from resource string.

    Args:
        resource: VISA resource string

    Returns:
        Interface type (USB, TCPIP, GPIB, etc.)
    """
    return resource.split('::')[0] if '::' in resource else 'UNKNOWN'


def discover_instruments(interface_filter: Optional[str] = None,
                        power_meters_only: bool = True) -> List[Dict[str, str]]:
    """
    Discover instruments with detailed information.

    Args:
        interface_filter: Filter by interface type ('USB', 'TCPIP', 'GPIB', or None)
        power_meters_only: If True, only return power meters

    Returns:
        List of dicts containing 'resource', 'idn', and 'interface' keys
    """
    rm = create_resource_manager()
    resources = discover_resources(rm, interface_filter)

    instruments = []
    for resource in resources:
        idn = query_instrument_id(rm, resource)
        interface = get_interface_type(resource)

        if idn:
            if power_meters_only:
                if is_power_meter(idn):
                    instruments.append({
                        'resource': resource,
                        'idn': idn,
                        'interface': interface
                    })
            else:
                instruments.append({
                    'resource': resource,
                    'idn': idn,
                    'interface': interface
                })

    return instruments


def get_connection_example(interface: str, resource: str) -> str:
    """
    Generate a connection example for the given interface type.

    Args:
        interface: Interface type (USB, TCPIP, GPIB)
        resource: Full resource string

    Returns:
        Example code string
    """
    examples = {
        'USB': f"""
    import pyvisa
    rm = pyvisa.ResourceManager('@py')
    inst = rm.open_resource('{resource}')
    print(inst.query('*IDN?'))
    inst.close()
""",
        'TCPIP': f"""
    import pyvisa
    rm = pyvisa.ResourceManager('@py')
    inst = rm.open_resource('{resource}')
    print(inst.query('*IDN?'))
    inst.close()
""",
        'GPIB': f"""
    import pyvisa
    rm = pyvisa.ResourceManager('@py')
    inst = rm.open_resource('{resource}')
    print(inst.query('*IDN?'))
    inst.close()
"""
    }

    return examples.get(interface, f"    # Connect to: {resource}")


def main():
    """Main entry point for CLI usage."""
    from power_meter.logging_config import setup_logging

    parser = argparse.ArgumentParser(
        description='Discover Keysight RF Power Meters on available interfaces',
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  python3 discover_instruments.py                # Discover all instruments
  python3 discover_instruments.py --usb-only     # Only scan USB
  python3 discover_instruments.py --tcpip-only   # Only scan TCPIP
  python3 discover_instruments.py -v             # Enable debug logging
  python3 discover_instruments.py --show-examples # Show connection examples
        """
    )

    parser.add_argument('--usb-only', action='store_true',
                        help='Only scan USB interfaces')
    parser.add_argument('--tcpip-only', action='store_true',
                        help='Only scan TCPIP interfaces')
    parser.add_argument('--gpib-only', action='store_true',
                        help='Only scan GPIB interfaces')
    parser.add_argument('--verbose', '-v', action='store_true',
                        help='Enable verbose (DEBUG level) logging')
    parser.add_argument('--show-examples', action='store_true',
                        help='Show connection examples for each device')
    parser.add_argument('--list-all', action='store_true',
                        help='List all VISA resources (not just power meters)')

    args = parser.parse_args()

    # Setup logging
    setup_logging(verbose=args.verbose)

    # Determine interface filter
    interface_filter = None
    if args.usb_only:
        interface_filter = 'USB'
    elif args.tcpip_only:
        interface_filter = 'TCPIP'
    elif args.gpib_only:
        interface_filter = 'GPIB'

    # Check for conflicting arguments
    if sum([args.usb_only, args.tcpip_only, args.gpib_only]) > 1:
        raise DiscoveryError("Only one interface filter can be specified at a time")

    # Discover instruments
    logger.info("Scanning for instruments...")
    instruments = discover_instruments(
        interface_filter=interface_filter,
        power_meters_only=not args.list_all
    )

    # Display results
    if not instruments:
        if args.list_all:
            logger.warning("No VISA instruments found.")
        else:
            logger.warning("No power meters found.")
        logger.info("Troubleshooting:")
        logger.info("  - Ensure instruments are powered on and connected")
        logger.info("  - Check USB/network cables")
        logger.info("  - Try --list-all to see all VISA resources")
        logger.info("  - Verify pyvisa-py is installed: pip install pyvisa-py")
        raise DeviceNotFoundError("No devices found")

    logger.info("Found %d instrument(s):", len(instruments))

    for i, inst in enumerate(instruments, 1):
        logger.info("%d. %s Interface", i, inst['interface'])
        logger.info("   Resource: %s", inst['resource'])
        logger.info("   ID:       %s", inst['idn'])

        if args.show_examples:
            logger.info("   Example:")
            example = get_connection_example(inst['interface'],
                                            inst['resource'])
            for line in example.strip().split('\n'):
                logger.info("   %s", line)


if __name__ == '__main__':
    from power_meter.exceptions import PowerMeterError
    try:
        main()
    except PowerMeterError as e:
        # For standalone script, show error and exit
        logger.error(str(e))
        sys.exit(1)
    except KeyboardInterrupt:
        logger.info("Interrupted by user")
        sys.exit(130)
