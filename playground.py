import time
from power_meter.discover_instruments import discover_instruments
import pyvisa

rm = pyvisa.ResourceManager('@py')
print(rm.list_resources())
devices = discover_instruments(interface_filter='USB')
if len(devices) > 1:
    device = devices[int(input(f'choose device 1 to {len(devices)}'))]
device = devices[0]
print(device['resource'], rm.list_resources())
inst = rm.open_resource(device['resource'])

print('SEQUENCE')
inst.write('CONF:POW:AC -24,DEF,(@1)')
print(inst.query('*OPC?'))
print(inst.query('CONF?'))
print(inst.query('UNIT:POW?'))
inst.write('FREQ 1.57542GHz')
inst.write('INIT:CONT 1')
while True:
    print('\r', inst.query('FETCH?')[:-1], inst.query('FREQ?')[:-1], end='', flush=True)
