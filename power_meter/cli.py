#!/usr/bin/env python3
"""
Main CLI entry point for Keysight Power Meter utilities.
"""

import argparse
import logging
import sys
from power_meter.logging_config import setup_logging
from power_meter.discover_instruments import (
    discover_instruments,
    get_connection_example
)
from power_meter.calibrate import zero_calibrate_power_meter
from power_meter.measure import measure_once, measure_continuous
from power_meter.exceptions import PowerMeterError

logger = logging.getLogger(__name__)


def cmd_discover(args):
    """Handle the discover subcommand."""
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
        logger.error("Only one interface filter can be specified")
        sys.exit(1)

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
        return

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


def cmd_calibrate(args):
    """Handle the calibrate subcommand."""
    interface_filter = args.interface if hasattr(args, 'interface') else 'USB'
    zero_calibrate_power_meter(interface_filter=interface_filter)


def cmd_measure(args):
    """Handle the measure subcommand."""
    # Determine interface filter
    interface_filter = args.interface

    # Parse frequency
    freq_ghz = None
    if args.freq:
        freq_str = args.freq.upper()
        if freq_str.endswith('GHZ'):
            freq_ghz = float(freq_str[:-3])
        elif freq_str.endswith('MHZ'):
            freq_ghz = float(freq_str[:-3]) / 1000.0
        else:
            freq_ghz = float(freq_str) / 1e9  # Assume Hz

    # Parse range
    range_dbm = float(args.range) if args.range else -24.0

    if args.monitor:
        # Continuous monitoring mode
        measure_continuous(
            interface_filter=interface_filter,
            range_dbm=range_dbm,
            freq_ghz=freq_ghz,
            interval=args.interval
        )
    else:
        # Single measurement
        result = measure_once(
            interface_filter=interface_filter,
            range_dbm=range_dbm,
            freq_ghz=freq_ghz
        )
        logger.info("Power:     %.3f dBm", result['power'])
        logger.info("Frequency: %.6f GHz", result['frequency']/1e9)


def cmd_gui(args):
    """Launch the Streamlit GUI."""
    try:
        import streamlit.web.cli as stcli
        import os

        # Get path to gui.py
        gui_path = os.path.join(
            os.path.dirname(__file__),
            'gui.py'
        )

        # Check if GUI file exists
        if not os.path.exists(gui_path):
            logger.error("GUI module not found at: %s", gui_path)
            sys.exit(1)

        logger.info("Launching Streamlit GUI...")
        logger.info("The GUI will open in your default web browser")

        # Launch streamlit
        sys.argv = ["streamlit", "run", gui_path, "--server.headless=true"]
        sys.exit(stcli.main())

    except ImportError as e:
        logger.error("Streamlit not installed.")
        logger.error("Install GUI dependencies with: pip install power-meter[gui]")
        logger.error("Or: pip install streamlit plotly pandas")
        sys.exit(1)
    except Exception as e:
        logger.error("Failed to launch GUI: %s", e)
        sys.exit(1)


def main():
    """Main CLI entry point."""
    parser = argparse.ArgumentParser(
        prog='power_meter',
        description='Keysight Power Meter Utilities',
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  power_meter discover --usb-only          # Discover USB power meters
  power_meter discover --show-examples     # Show connection examples
  power_meter calibrate                    # Zero calibrate power meter
  power_meter measure                      # Take single measurement
  power_meter measure --monitor            # Continuous monitoring
  power_meter measure --freq 2.4GHz        # Measure at specific frequency
  power_meter gui                          # Launch graphical interface
  power_meter -v discover                  # Verbose mode (debug logging)
        """
    )

    # Global verbose flag
    parser.add_argument(
        '--verbose', '-v',
        action='store_true',
        help='Enable verbose (DEBUG level) logging'
    )

    subparsers = parser.add_subparsers(dest='command', help='Subcommands')

    # Discover subcommand
    parser_discover = subparsers.add_parser(
        'discover',
        help='Discover power meters on available interfaces',
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  power_meter discover                     # Discover all power meters
  power_meter discover --usb-only          # Only scan USB
  power_meter discover --tcpip-only        # Only scan TCPIP
  power_meter discover --show-examples     # Show connection examples
  power_meter discover --list-all          # List all VISA resources
        """
    )
    parser_discover.add_argument(
        '--usb-only',
        action='store_true',
        help='Only scan USB interfaces'
    )
    parser_discover.add_argument(
        '--tcpip-only',
        action='store_true',
        help='Only scan TCPIP interfaces'
    )
    parser_discover.add_argument(
        '--gpib-only',
        action='store_true',
        help='Only scan GPIB interfaces'
    )
    parser_discover.add_argument(
        '--show-examples',
        action='store_true',
        help='Show connection examples for each discovered device'
    )
    parser_discover.add_argument(
        '--list-all',
        action='store_true',
        help='List all VISA resources (not just power meters)'
    )
    parser_discover.set_defaults(func=cmd_discover)

    # Calibrate subcommand
    parser_calibrate = subparsers.add_parser(
        'calibrate',
        help='Perform zero calibration on power meter',
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  power_meter calibrate                    # Zero calibrate power meter (USB)
  power_meter calibrate --interface TCPIP  # Use TCPIP interface
  power_meter calibrate --interface GPIB   # Use GPIB interface

Note: Ensure no signal is applied to the sensor during calibration.
      You will be prompted to confirm before calibration starts.
        """
    )
    parser_calibrate.add_argument(
        '--interface',
        choices=['USB', 'TCPIP', 'GPIB'],
        default='USB',
        help='Interface type to scan (default: USB)'
    )
    parser_calibrate.set_defaults(func=cmd_calibrate)

    # Measure subcommand
    parser_measure = subparsers.add_parser(
        'measure',
        help='Measure power',
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  power_meter measure                      # Single measurement
  power_meter measure --monitor            # Continuous monitoring
  power_meter measure --freq 2.4GHz        # Measure at 2.4 GHz
  power_meter measure --range -20          # Set expected range to -20 dBm
  power_meter measure --monitor --interval 0.5  # Monitor every 0.5 seconds
        """
    )
    parser_measure.add_argument(
        '--interface',
        choices=['USB', 'TCPIP', 'GPIB'],
        default='USB',
        help='Interface type to scan (default: USB)'
    )
    parser_measure.add_argument(
        '--freq',
        type=str,
        help='Frequency (e.g., 2.4GHz, 1500MHz, or Hz value)'
    )
    parser_measure.add_argument(
        '--range',
        type=str,
        help='Expected power range in dBm (default: -24)'
    )
    parser_measure.add_argument(
        '--monitor',
        action='store_true',
        help='Continuous monitoring mode (Ctrl+C to stop)'
    )
    parser_measure.add_argument(
        '--interval',
        type=float,
        default=0.1,
        help='Update interval in seconds for monitor mode (default: 0.1)'
    )
    parser_measure.set_defaults(func=cmd_measure)

    # GUI subcommand
    parser_gui = subparsers.add_parser(
        'gui',
        help='Launch graphical user interface',
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Example:
  power_meter gui                          # Launch GUI in browser

Note: Requires GUI dependencies. Install with: pip install power-meter[gui]
      The GUI will open in your default web browser at http://localhost:8501
        """
    )
    parser_gui.set_defaults(func=cmd_gui)

    # Parse arguments
    args = parser.parse_args()

    # Setup logging based on verbose flag
    setup_logging(verbose=args.verbose)

    # If no command specified, print help
    if not args.command:
        parser.print_help()
        sys.exit(1)

    # Execute the appropriate function with error handling
    try:
        args.func(args)
    except PowerMeterError as e:
        if args.verbose:
            # Show full traceback in verbose mode
            logger.exception("Command failed")
        else:
            # Just show error message
            logger.error(str(e))
        sys.exit(1)
    except KeyboardInterrupt:
        logger.info("Interrupted by user")
        sys.exit(130)
    except Exception as e:
        # Unexpected errors - always show traceback
        logger.exception("Unexpected error occurred")
        sys.exit(1)


if __name__ == '__main__':
    main()
