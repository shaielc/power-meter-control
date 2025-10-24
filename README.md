# Keysight Power Meter Utilities

Python utilities for discovering and controlling Keysight RF Power Meters via
VISA (USB, TCPIP, GPIB).

## Features

- Automatic discovery of power meters on USB, TCPIP, and GPIB interfaces
- Power meter calibration and zeroing utilities
- Real-time power measurement with graphing
- **Optional web-based GUI** with interactive plots (Streamlit + Plotly)
- Pure Python implementation using pyvisa-py (no NI-VISA required)
- Can be used as CLI tools or imported as Python modules

## Dependencies

This project requires the following Python packages:

- **pyvisa** - Python wrapper for VISA library
- **pyvisa-py** - Pure Python backend for VISA (no NI-VISA installation needed)

## Installation

### Option 1: Install from Source (Recommended)

Clone the repository and install in development mode:

```bash
cd keysight/power-meter
pip install -e .
```

This will install the package along with its dependencies (pyvisa, pyvisa-py)
and create the `power_meter` command-line tool.

### Option 2: Install Dependencies Only

If you just want to run the scripts without installing:

```bash
pip install pyvisa pyvisa-py
```

### Linux USB Permissions Setup

For USB communication with Keysight U2000 series power meters on Linux, you
need to add a udev rule to allow non-root users to access the device.

1. Create the udev rule file:

```bash
sudo nano /etc/udev/rules.d/99-keysight-u2000.rules
```

2. Add this line to the file:

```
SUBSYSTEM=="usb", ATTR{idVendor}=="2a8d", MODE="0666"
```

3. Reload udev rules and trigger them:

```bash
sudo udevadm control --reload-rules
sudo udevadm trigger
```

4. Unplug and replug the USB device, or run:

```bash
sudo chmod 666 /dev/bus/usb/*/[device_number]
```

## Graphical User Interface (Optional)

A modern web-based GUI is available for interactive power meter control and real-time graphing.

### Installation

Install with GUI support:

```bash
pip install -e .[gui]
```

This installs additional dependencies: `streamlit`, `plotly`, and `pandas`.

### Launching the GUI

```bash
power_meter gui
```

The GUI will automatically open in your default web browser at `http://localhost:8501`.

### GUI Features

- **Device Management**
  - Scan for devices on USB/TCPIP/GPIB interfaces
  - Select and connect to power meters
  - View device information

- **Measurement Controls**
  - Set measurement frequency (with presets: 1.5, 2.4, 5.8 GHz)
  - Configure expected power range (-50 to +20 dBm)
  - Zero calibration with guided prompts
  - Start/stop continuous monitoring

- **Real-time Graphing**
  - Interactive Plotly charts with zoom/pan
  - Live power vs time display
  - Configurable update interval (0.1 - 5.0 seconds)
  - Adjustable history length (10 - 1000 samples)

- **Data Analysis**
  - Statistics: Min, Max, Average, Standard Deviation
  - Export measurements to CSV
  - Clear measurement history

### GUI Screenshot

```
┌─────────────────────────────────────────────────────────────┐
│  📡 Power Meter Control                                     │
├──────────────────┬──────────────────────────────────────────┤
│  🔌 Device       │  📊 Measurements                         │
│  ┌────────────┐  │  ┌────────────────────────────────────┐ │
│  │USB    [▼]  │  │  │   Power vs Time                    │ │
│  │[🔍 Scan]   │  │  │  0                                  │ │
│  └────────────┘  │  │-10  ╱───╲                          │ │
│  ✓ Connected     │  │-20 ╱     ╲─╮                       │ │
│                  │  │-30╯         ╲──                    │ │
│  🎛️ Controls    │  └────────────────────────────────────┘ │
│  Freq: 2.400 GHz │  Current: -23.45 dBm | Freq: 2.400 GHz│
│  Range: -24 dBm  │  Min: -25.1 | Max: -21.3 | Avg: -23.4 │
│  [⚡ Apply]      │  [▶️ Start] [🗑️ Clear] [💾 Export]    │
│  [🔧 Calibrate]  │                                         │
└──────────────────┴──────────────────────────────────────────┘
```

## Quick Start

After installation, you can use the unified `power_meter` command:

```bash
# Launch graphical interface (recommended for beginners)
power_meter gui

# Discover power meters
power_meter discover --usb-only

# Calibrate (zero) a power meter
power_meter calibrate

# Take a single measurement
power_meter measure --freq 2.4GHz

# Monitor continuously (Ctrl+C to stop)
power_meter measure --monitor --freq 1.5GHz --range -20
```

Or use it as a Python module:

```python
from power_meter import discover_instruments, measure_once

# Find USB power meters
devices = discover_instruments(interface_filter='USB')
print(f"Found {len(devices)} device(s)")

# Take a measurement
result = measure_once(interface_filter='USB', freq_ghz=2.4)
print(f"Power: {result['power']:.3f} dBm")
```

## CLI Reference

The `power_meter` command has three subcommands:

### 1. discover - Find power meters

```bash
# Discover all power meters
power_meter discover

# Only scan USB interfaces
power_meter discover --usb-only

# Only scan TCPIP interfaces
power_meter discover --tcpip-only

# Only scan GPIB interfaces
power_meter discover --gpib-only

# Show connection examples
power_meter discover --verbose

# List all VISA resources (not just power meters)
power_meter discover --list-all
```

### 2. calibrate - Zero calibration

```bash
# Perform zero calibration
power_meter calibrate
```

**Note**: Ensure no signal is applied to the sensor during calibration.

### 3. measure - Take measurements

```bash
# Single measurement (default: USB, -24dBm range)
power_meter measure

# Specify frequency
power_meter measure --freq 2.4GHz
power_meter measure --freq 1500MHz

# Specify expected power range
power_meter measure --range -20

# Continuous monitoring mode (Ctrl+C to stop)
power_meter measure --monitor

# Monitor with custom update interval (seconds)
power_meter measure --monitor --interval 0.5

# Use TCPIP interface instead of USB
power_meter measure --interface TCPIP --freq 5.8GHz

# Complete example
power_meter measure --monitor --freq 2.4GHz --range -15 --interval 0.2
```

## Module API Reference

### Discovery Functions

```python
from power_meter import (
    discover_instruments,
    create_resource_manager,
    query_instrument_id,
    is_power_meter
)
```

**`discover_instruments(interface_filter=None, power_meters_only=True)`**

Discover instruments with detailed information.

```python
from power_meter import discover_instruments

# Find all USB power meters
instruments = discover_instruments(interface_filter='USB')

for inst in instruments:
    print(f"Found: {inst['resource']}")
    print(f"ID: {inst['idn']}")
    print(f"Interface: {inst['interface']}")

# Find all instruments (not just power meters)
all_instruments = discover_instruments(
    interface_filter=None,
    power_meters_only=False
)
```

**Other Discovery Functions:**

- `create_resource_manager()` - Creates ResourceManager with @py backend
- `discover_resources(rm, interface_filter)` - Lists VISA resources
- `query_instrument_id(rm, resource)` - Queries instrument *IDN?
- `is_power_meter(idn)` - Checks if device is a power meter
- `get_interface_type(resource)` - Extracts interface type from resource string

### Calibration Functions

```python
from power_meter import zero_calibrate_power_meter

# Perform zero calibration on first USB device
zero_calibrate_power_meter()
```

### Measurement Functions

```python
from power_meter import measure_once, measure_continuous

# Take a single measurement
result = measure_once(
    interface_filter='USB',
    range_dbm=-24.0,
    freq_ghz=2.4
)
print(f"Power: {result['power']:.3f} dBm")
print(f"Frequency: {result['frequency']/1e9:.6f} GHz")

# Continuous monitoring (Ctrl+C to stop)
measure_continuous(
    interface_filter='USB',
    range_dbm=-20.0,
    freq_ghz=1.5,
    interval=0.1  # Update every 0.1 seconds
)
```

**Other Measurement Functions:**

- `configure_power_measurement(inst, range_dbm, channel, freq_ghz)` - Configure instrument
- `read_power(inst)` - Read current power value
- `read_frequency(inst)` - Read current frequency setting

## Example: Basic Power Measurement

### Using High-Level API (Recommended)

```python
from power_meter import measure_once

# Simple measurement
result = measure_once(freq_ghz=2.4, range_dbm=-24)
print(f"Power: {result['power']:.3f} dBm at {result['frequency']/1e9:.3f} GHz")
```

### Using Low-Level API

```python
from power_meter import create_resource_manager, discover_instruments

# Create resource manager
rm = create_resource_manager()

# Find power meters
devices = discover_instruments(interface_filter='USB')
if not devices:
    print("No power meters found!")
    exit(1)

# Connect to first device
inst = rm.open_resource(devices[0]['resource'])

# Configure termination
inst.write_termination = '\n'
inst.read_termination = '\n'

# Query identification
print(inst.query('*IDN?'))

# Configure power measurement
# Range: -24 dBm, Default resolution, Channel 1
inst.write('CONF:POW:AC -24,DEF,(@1)')

# Set frequency
inst.write('FREQ 1.5GHz')

# Enable continuous measurement
inst.write('INIT:CONT 1')

# Read power
power = inst.query('FETCH?')
print(f"Power: {power} dBm")

inst.close()
```

## Supported Power Meters

This tool should work with most Keysight/Agilent power meters including:

- **U2000 Series**: U2001A, U2002A, U2004A (USB)
- **N1911/N1912 Series**: N1911A, N1912A, N1913A, N1914A
- **EPM Series**: E4416A, E4417A, E4418B, E4419B
- Other SCPI-compatible power meters

## Troubleshooting

### "No instruments found"

1. **Check physical connections**: Ensure USB cable is connected properly
2. **Power on**: Verify the instrument is powered on
3. **USB permissions** (Linux): Ensure udev rule is installed correctly
4. **Try --list-all**: Run with `--list-all` to see all VISA resources
5. **Check backend**: Verify pyvisa-py is installed: `pip list | grep pyvisa`

### "Error creating ResourceManager"

- Install pyvisa-py: `pip install pyvisa-py`
- Verify installation: `python3 -c "import pyvisa; print(pyvisa.__version__)"`

### Permission denied on Linux

- Add the udev rule as described in the installation section
- Check device permissions: `ls -l /dev/bus/usb/*/*`
- Try with sudo (not recommended for regular use): `sudo python3 script.py`

### Timeout errors

- Increase timeout in your code: `inst.timeout = 5000` (5 seconds)
- Check if instrument is responding: Try querying `*IDN?` manually
- Verify correct termination characters are set

### Wrong or missing readings

- Perform zero calibration: Use `zero_power_meter.py`
- Check frequency setting matches your signal
- Verify appropriate power range is configured
- Ensure proper RF connections and sensor is connected

## SCPI Command Reference

Common SCPI commands for Keysight power meters:

```python
# Identification
inst.query('*IDN?')                    # Get instrument ID
inst.query('*OPC?')                    # Operation complete query

# Configuration
inst.write('CONF:POW:AC -20,DEF,(@1)') # Configure power, range -20dBm, ch1
inst.query('CONF?')                    # Query current configuration
inst.write('FREQ 2.4GHz')              # Set frequency
inst.query('FREQ?')                    # Query frequency

# Calibration
inst.query('CAL:ALL?')                 # Query calibration status
inst.write('CAL:ZERO:AUTO ONCE')       # Perform zero calibration

# Measurement
inst.write('INIT:CONT 1')              # Enable continuous measurement
inst.write('INIT:CONT 0')              # Disable continuous measurement
inst.query('FETCH?')                   # Fetch measurement
inst.query('READ?')                    # Initiate and fetch measurement

# Units
inst.write('UNIT:POW DBM')             # Set units to dBm
inst.write('UNIT:POW W')               # Set units to Watts
inst.query('UNIT:POW?')                # Query current units
```

## License

This project is provided as-is for use with Keysight test equipment.

## Contributing

Feel free to submit issues or pull requests for improvements.
