"""
Streamlit GUI for Keysight Power Meter Control.

Launch with: power_meter gui
Or directly: streamlit run power_meter/gui.py
"""

import streamlit as st
import plotly.graph_objects as go
import pandas as pd
from datetime import datetime
import time
from typing import Optional, List, Dict

from power_meter.resource_manager import create_resource_manager
from power_meter.discover_instruments import discover_instruments
from power_meter.calibrate import zero_calibrate_power_meter
from power_meter.measure import configure_power_measurement, read_power, read_frequency
from power_meter.exceptions import PowerMeterError

# Page configuration
st.set_page_config(
    page_title="Power Meter Control",
    page_icon="📡",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Initialize session state
if 'devices' not in st.session_state:
    st.session_state.devices = []
if 'selected_device' not in st.session_state:
    st.session_state.selected_device = None
if 'connected_inst' not in st.session_state:
    st.session_state.connected_inst = None
if 'monitoring' not in st.session_state:
    st.session_state.monitoring = False
if 'measurement_history' not in st.session_state:
    st.session_state.measurement_history = []
if 'frequency_ghz' not in st.session_state:
    st.session_state.frequency_ghz = 2.4
if 'power_range_dbm' not in st.session_state:
    st.session_state.power_range_dbm = -24.0
if 'update_interval' not in st.session_state:
    st.session_state.update_interval = 0.5
if 'max_history_points' not in st.session_state:
    st.session_state.max_history_points = 100


def scan_devices(interface_filter: Optional[str] = None):
    """Scan for power meter devices."""
    try:
        devices = discover_instruments(
            interface_filter=interface_filter,
            power_meters_only=True
        )
        st.session_state.devices = devices
        if devices:
            st.success(f"Found {len(devices)} device(s)")
        else:
            st.warning("No devices found")
    except Exception as e:
        st.error(f"Error scanning for devices: {e}")
        st.session_state.devices = []


def connect_to_device(device: Dict[str, str]):
    """Connect to the selected device."""
    try:
        # Disconnect from current device if any
        if st.session_state.connected_inst:
            try:
                st.session_state.connected_inst.close()
            except:
                pass
            st.session_state.connected_inst = None

        # Connect to new device
        rm = create_resource_manager()
        inst = rm.open_resource(device['resource'])
        inst.write_termination = '\n'
        inst.read_termination = '\n'

        # Configure measurement
        configure_power_measurement(
            inst,
            range_dbm=st.session_state.power_range_dbm,
            channel=1,
            freq_ghz=st.session_state.frequency_ghz
        )

        st.session_state.connected_inst = inst
        st.session_state.selected_device = device
        st.success(f"Connected to {device['resource']}")

    except Exception as e:
        st.error(f"Failed to connect: {e}")
        st.session_state.connected_inst = None
        st.session_state.selected_device = None


def take_measurement() -> Optional[Dict[str, float]]:
    """Take a single power measurement."""
    if not st.session_state.connected_inst:
        return None

    try:
        power = read_power(st.session_state.connected_inst)
        frequency = read_frequency(st.session_state.connected_inst)
        timestamp = datetime.now()

        return {
            'timestamp': timestamp,
            'power': power,
            'frequency': frequency / 1e9  # Convert to GHz
        }
    except Exception as e:
        st.error(f"Measurement error: {e}")
        return None


def update_configuration():
    """Update instrument configuration."""
    if not st.session_state.connected_inst:
        return

    try:
        configure_power_measurement(
            st.session_state.connected_inst,
            range_dbm=st.session_state.power_range_dbm,
            channel=1,
            freq_ghz=st.session_state.frequency_ghz
        )
        st.success("Configuration updated")
    except Exception as e:
        st.error(f"Configuration error: {e}")


def create_power_plot(history: List[Dict]) -> go.Figure:
    """Create Plotly figure for power measurements."""
    if not history:
        # Empty plot
        fig = go.Figure()
        fig.update_layout(
            title="Power vs Time",
            xaxis_title="Time",
            yaxis_title="Power (dBm)",
            template="plotly_white",
            height=400
        )
        return fig

    df = pd.DataFrame(history)

    fig = go.Figure()
    fig.add_trace(go.Scatter(
        x=df['timestamp'],
        y=df['power'],
        mode='lines+markers',
        name='Power',
        line=dict(color='#1f77b4', width=2),
        marker=dict(size=4)
    ))

    fig.update_layout(
        title="Power vs Time",
        xaxis_title="Time",
        yaxis_title="Power (dBm)",
        template="plotly_white",
        height=400,
        hovermode='x unified',
        showlegend=True
    )

    return fig


# ============================================================================
# Main UI Layout
# ============================================================================

st.title("📡 Power Meter Control")
st.markdown("---")

# Sidebar for settings
with st.sidebar:
    st.header("⚙️ Settings")

    st.session_state.update_interval = st.slider(
        "Update Interval (s)",
        min_value=0.1,
        max_value=5.0,
        value=st.session_state.update_interval,
        step=0.1,
        help="How often to update measurements when monitoring"
    )

    st.session_state.max_history_points = st.slider(
        "History Length",
        min_value=10,
        max_value=1000,
        value=st.session_state.max_history_points,
        step=10,
        help="Maximum number of data points to display"
    )

    st.markdown("---")
    st.markdown("### About")
    st.markdown("Keysight Power Meter Control Interface")
    st.markdown("Built with Streamlit")

# Main content area - two columns
col_left, col_right = st.columns([1, 2])

# ============================================================================
# Left Column: Device Selection and Controls
# ============================================================================

with col_left:
    st.header("🔌 Device")

    # Interface filter
    interface_options = ["All", "USB", "TCPIP", "GPIB"]
    selected_interface = st.selectbox(
        "Interface Type",
        options=interface_options,
        index=1  # Default to USB
    )
    interface_filter = None if selected_interface == "All" else selected_interface

    # Scan button
    if st.button("🔍 Scan for Devices", use_container_width=True):
        with st.spinner("Scanning..."):
            scan_devices(interface_filter)

    # Device selection
    if st.session_state.devices:
        device_options = [
            f"{d['resource']} - {d['idn'][:50]}..."
            if len(d['idn']) > 50 else f"{d['resource']} - {d['idn']}"
            for d in st.session_state.devices
        ]

        selected_idx = st.selectbox(
            "Available Devices",
            options=range(len(device_options)),
            format_func=lambda i: device_options[i]
        )

        selected_device = st.session_state.devices[selected_idx]

        # Connect button
        is_connected = (
            st.session_state.selected_device and
            st.session_state.selected_device['resource'] == selected_device['resource']
        )

        button_label = "✓ Connected" if is_connected else "Connect"
        button_disabled = bool(is_connected)

        if st.button(button_label, use_container_width=True, disabled=button_disabled):
            connect_to_device(selected_device)

    # Show connected device info
    if st.session_state.selected_device:
        st.success("Connected")
        with st.expander("Device Info"):
            st.text(f"Resource: {st.session_state.selected_device['resource']}")
            st.text(f"ID: {st.session_state.selected_device['idn']}")

    st.markdown("---")

    # ========================================================================
    # Controls
    # ========================================================================

    st.header("🎛️ Controls")

    # Frequency control with presets
    col_freq1, col_freq2 = st.columns([2, 1])
    with col_freq1:
        freq_input = st.number_input(
            "Frequency (GHz)",
            min_value=0.01,
            max_value=100.0,
            value=st.session_state.frequency_ghz,
            step=0.1,
            format="%.3f",
            key="freq_input"
        )

    with col_freq2:
        st.markdown("<div style='margin-top: 28px;'>", unsafe_allow_html=True)
        if st.button("2.4", use_container_width=True):
            st.session_state.frequency_ghz = 2.4
            st.rerun()
        if st.button("5.8", use_container_width=True):
            st.session_state.frequency_ghz = 5.8
            st.rerun()

    st.session_state.frequency_ghz = freq_input

    # Power range
    st.session_state.power_range_dbm = st.slider(
        "Expected Power Range (dBm)",
        min_value=-50.0,
        max_value=20.0,
        value=st.session_state.power_range_dbm,
        step=1.0
    )

    # Apply configuration button
    if st.button("⚡ Apply Configuration", use_container_width=True,
                 disabled=not st.session_state.connected_inst):
        update_configuration()

    # Calibrate button
    st.markdown("---")
    if st.button("🔧 Zero Calibrate", use_container_width=True,
                 disabled=not st.session_state.connected_inst):
        if st.session_state.connected_inst:
            try:
                # Close current connection
                st.session_state.connected_inst.close()
                st.session_state.connected_inst = None

                # Run calibration
                with st.spinner("Calibrating... Please disconnect RF signal"):
                    zero_calibrate_power_meter(
                        interface_filter=interface_filter or 'USB'
                    )
                    st.success("Calibration complete!")

                # Reconnect
                if st.session_state.selected_device:
                    connect_to_device(st.session_state.selected_device)

            except PowerMeterError as e:
                st.error(f"Calibration failed: {e}")
            except Exception as e:
                st.error(f"Unexpected error: {e}")

# ============================================================================
# Right Column: Measurements and Graph
# ============================================================================

with col_right:
    st.header("📊 Measurements")

    # Start/Stop monitoring
    col_btn1, col_btn2, col_btn3 = st.columns([1, 1, 1])

    with col_btn1:
        if st.session_state.monitoring:
            if st.button("⏸️ Stop Monitoring", use_container_width=True):
                st.session_state.monitoring = False
                st.rerun()
        else:
            if st.button("▶️ Start Monitoring", use_container_width=True,
                        disabled=not st.session_state.connected_inst):
                st.session_state.monitoring = True
                st.rerun()

    with col_btn2:
        if st.button("🗑️ Clear History", use_container_width=True):
            st.session_state.measurement_history = []
            st.rerun()

    with col_btn3:
        if st.session_state.measurement_history:
            df_export = pd.DataFrame(st.session_state.measurement_history)
            csv = df_export.to_csv(index=False)
            st.download_button(
                label="💾 Export CSV",
                data=csv,
                file_name=f"power_measurements_{datetime.now().strftime('%Y%m%d_%H%M%S')}.csv",
                mime="text/csv",
                use_container_width=True
            )

    # Take measurement and update graph
    if st.session_state.monitoring and st.session_state.connected_inst:
        measurement = take_measurement()
        if measurement:
            st.session_state.measurement_history.append(measurement)

            # Limit history size
            if len(st.session_state.measurement_history) > st.session_state.max_history_points:
                st.session_state.measurement_history.pop(0)

    # Current reading display
    if st.session_state.measurement_history:
        latest = st.session_state.measurement_history[-1]

        col_m1, col_m2, col_m3 = st.columns(3)
        with col_m1:
            st.metric(
                label="Current Power",
                value=f"{latest['power']:.2f} dBm"
            )
        with col_m2:
            st.metric(
                label="Frequency",
                value=f"{latest['frequency']:.3f} GHz"
            )
        with col_m3:
            st.metric(
                label="Samples",
                value=len(st.session_state.measurement_history)
            )

    # Plot
    st.plotly_chart(
        create_power_plot(st.session_state.measurement_history),
        use_container_width=True
    )

    # Statistics
    if st.session_state.measurement_history:
        df_stats = pd.DataFrame(st.session_state.measurement_history)
        powers = df_stats['power']

        col_s1, col_s2, col_s3, col_s4 = st.columns(4)
        with col_s1:
            st.metric("Min", f"{powers.min():.2f} dBm")
        with col_s2:
            st.metric("Max", f"{powers.max():.2f} dBm")
        with col_s3:
            st.metric("Average", f"{powers.mean():.2f} dBm")
        with col_s4:
            st.metric("Std Dev", f"{powers.std():.2f} dB")

# Auto-refresh for continuous monitoring
if st.session_state.monitoring:
    time.sleep(st.session_state.update_interval)
    st.rerun()
