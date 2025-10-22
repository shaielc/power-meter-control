import logging
from power_meter.resource_manager import create_resource_manager
from power_meter.discover_instruments import discover_instruments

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
) -> bool:
    """
    Perform zero calibration on a power meter.

    Args:
        interface_filter: Interface type ('USB', 'TCPIP', 'GPIB')

    Returns:
        True if calibration succeeded, False otherwise
    """
    logger.info('Starting zero calibration...')
    logger.info('Ensure no signal is applied to the sensor.')

    rm = create_resource_manager()
    devices = discover_instruments(interface_filter=interface_filter)

    if not devices:
        logger.error('No power meters found on %s interface', interface_filter)
        return False

    # Device selection
    if len(devices) > 1:
        logger.info('Found %d devices:', len(devices))
        for i, dev in enumerate(devices, 1):
            logger.info('  %d. %s - %s', i, dev['resource'], dev['idn'])
        try:
            choice = int(input(f'Choose device (1-{len(devices)}): ')) - 1
            if choice < 0 or choice >= len(devices):
                logger.error('Invalid device selection')
                return False
            device = devices[choice]
        except (ValueError, KeyboardInterrupt):
            logger.error('Invalid input or cancelled')
            return False
    else:
        device = devices[0]
        logger.info('Found device: %s', device['resource'])

    # Connect to instrument
    logger.info('Connecting to: %s', device['resource'])
    try:
        inst = rm.open_resource(device['resource'])
    except Exception as e:
        logger.error('Failed to connect to device: %s', e)
        return False

    # Configure termination
    inst.write_termination = '\n'
    inst.read_termination = '\n'

    # Query instrument info
    try:
        idn = inst.query('*IDN?')
        logger.info('Instrument: %s', idn.strip())
    except Exception as e:
        logger.error('Failed to query instrument: %s', e)
        inst.close()
        return False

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
        return False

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
        return True

    except Exception as e:
        logger.error('Calibration failed: %s', e)
        inst.close()
        return False
