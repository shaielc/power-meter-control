from power_meter.resource_manager import create_resource_manager
from power_meter.discover_instruments import discover_instruments


def zero_calibrate_power_meter():
    rm = create_resource_manager()
    devices = discover_instruments(interface_filter='USB')
    
    if len(devices) > 1:
        device = devices[int(input(f'choose device 1 to {len(devices)}'))]

    device = devices[0]
    inst = rm.open_resource(device['resource'])

    # Ensure correct termination
    inst.write_termination = '\n'
    inst.read_termination = '\n'

    # Proper zero + calibration sequence
    print('Sequence:')
    print(inst.query('*IDN?'))
    print(inst.query('CAL:ALL?'))
    inst.write('CAL:ZERO:AUTO ONCE')
    print(inst.query('*OPC?'))
