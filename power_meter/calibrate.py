import logging
from power_meter.resource_manager import create_resource_manager
from power_meter.discover_instruments import discover_instruments

logger = logging.getLogger(__name__)


def zero_calibrate_power_meter():
    rm = create_resource_manager()
    devices = discover_instruments(interface_filter='USB')

    if len(devices) > 1:
        device = devices[int(input(f'choose device 1 to {len(devices)}'))]
    else:
        device = devices[0]

    inst = rm.open_resource(device['resource'])

    # Ensure correct termination
    inst.write_termination = '\n'
    inst.read_termination = '\n'

    # Proper zero + calibration sequence
    logger.info('Calibration sequence:')
    idn = inst.query('*IDN?')
    logger.info('Instrument: %s', idn.strip())
    cal_status = inst.query('CAL:ALL?')
    logger.info('Calibration status: %s', cal_status.strip())
    logger.info('Performing zero calibration...')
    inst.write('CAL:ZERO:AUTO ONCE')
    opc = inst.query('*OPC?')
    logger.info('Operation complete: %s', opc.strip())
