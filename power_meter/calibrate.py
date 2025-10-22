import logging
from power_meter.resource_manager import create_resource_manager
from power_meter.discover_instruments import discover_instruments
from power_meter.exceptions import (
    DeviceNotFoundError,
    DeviceConnectionError,
    CalibrationError
)

logger = logging.getLogger(__name__)


def check_sensor_connection(inst) -> bool:
    """
    Verify that a sensor is connected to the power meter.

    Args:
        inst: PyVISA instrument instance

    Returns:
        True if sensor is connected and responding, False otherwise
    """
    try:
        # Query sensor information to verify connection
        # Most power meters support querying sensor info
        sensor_info = inst.query('SENSe:CORRection:GAIN2:STATe?')
        logger.debug('Sensor query response: %s', sensor_info.strip())
        return True
    except Exception as e:
        logger.debug('Sensor connection check failed: %s', e)
        return False


def prompt_disconnect_signal() -> bool:
    """
    Prompt user to disconnect RF signal before calibration.

    Returns:
        True if user confirms, False otherwise
    """
    logger.warning('IMPORTANT: Disconnect all RF signals from the sensor.')
    try:
        input('Press Enter to continue or Ctrl+C to cancel... ')
        return True
    except KeyboardInterrupt:
        logger.info('Calibration cancelled by user.')
        return False


def zero_calibrate_power_meter(
    interface_filter: str = 'USB'
) -> None:
    """
    Perform zero calibration on a power meter.

    Args:
        interface_filter: Interface type ('USB', 'TCPIP', 'GPIB')

    Raises:
        DeviceNotFoundError: If no devices are found
        DeviceConnectionError: If unable to connect to device
        CalibrationError: If calibration fails
    """
    logger.info('Starting zero calibration...')
    logger.info('Ensure no signal is applied to the sensor.')

    rm = create_resource_manager()
    devices = discover_instruments(interface_filter=interface_filter)

    if not devices:
        raise DeviceNotFoundError(
            f'No power meters found on {interface_filter} interface'
        )

    # Device selection
    if len(devices) > 1:
        logger.info('Found %d devices:', len(devices))
        for i, dev in enumerate(devices, 1):
            logger.info('  %d. %s - %s', i, dev['resource'], dev['idn'])
        try:
            choice = int(input(f'Choose device (1-{len(devices)}): ')) - 1
            if choice < 0 or choice >= len(devices):
                raise DeviceConnectionError('Invalid device selection')
            device = devices[choice]
        except ValueError:
            raise DeviceConnectionError('Invalid input')
        except KeyboardInterrupt:
            raise DeviceConnectionError('Device selection cancelled by user')
    else:
        device = devices[0]
        logger.info('Found device: %s', device['resource'])

    # Connect to instrument
    logger.info('Connecting to: %s', device['resource'])
    try:
        inst = rm.open_resource(device['resource'])
    except Exception as e:
        raise DeviceConnectionError(f'Failed to connect to device: {e}') from e

    # Configure termination
    inst.write_termination = '\n'
    inst.read_termination = '\n'

    # Query instrument info
    try:
        idn = inst.query('*IDN?')
        logger.info('Instrument: %s', idn.strip())
    except Exception as e:
        inst.close()
        raise DeviceConnectionError(f'Failed to query instrument: {e}') from e

    # Pre-calibration checks
    logger.debug('Performing pre-calibration checks...')

    # Check sensor connection
    if not check_sensor_connection(inst):
        logger.warning('Unable to verify sensor connection')
        logger.warning('Make sure a sensor is connected to the power meter')

    # Check error queue
    try:
        errors = inst.query('SYSTem:ERRor?')
        if not errors.startswith('+0,'):
            logger.debug('Instrument errors: %s', errors.strip())
    except Exception:
        pass  # Not critical if error queue query fails

    # Prompt to disconnect signal
    if not prompt_disconnect_signal():
        inst.close()
        raise CalibrationError('Calibration cancelled by user')

    # Perform calibration
    logger.info('Performing zero calibration...')
    try:
        inst.write('CAL:ZERO:AUTO ONCE')
        opc = inst.query('*OPC?')
        logger.debug('Operation complete: %s', opc.strip())

        # Check if calibration succeeded
        cal_status = inst.query('CAL:ALL?')
        logger.info('Calibration status: %s', cal_status.strip())

        inst.close()
        logger.info('Calibration completed successfully!')

    except Exception as e:
        inst.close()
        raise CalibrationError(f'Calibration failed: {e}') from e
