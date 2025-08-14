
# Imports
from machine import I2C, Pin
from max6675 import MAX6675
from mcp23017 import MCP23017
from utime import sleep
import json
from umodbus.serial import ModbusRTU

# Hardware setup
so = Pin(16, Pin.IN)
sck = Pin(18, Pin.OUT)
cs = Pin(17, Pin.OUT)

S0 = Pin(9, Pin.OUT)
S1 = Pin(8, Pin.OUT)
S2 = Pin(7, Pin.OUT)
S3 = Pin(6, Pin.OUT)
EN = Pin(10, Pin.OUT)

thermo = MAX6675(sck, cs, so)
led = Pin("LED", Pin.OUT)

# Load configuration
def load_config(path="config.json"):
    with open(path, "r") as f:
        return json.load(f)


config_data = load_config()
print(config_data)

# MCP23017 setup if config present
mcp_outputs = {}
if "mcp23017" in config_data:
    mcp_cfg = config_data["mcp23017"]
    i2c = I2C(0, scl=Pin(5), sda=Pin(4))  # Use valid Pico I2C1 pins
    mcp = MCP23017(i2c, mcp_cfg["address"])
    for out in mcp_cfg.get("outputs", []):
        pin_num = out["pin"]
        bank = out["bank"].upper()
        name = out["name"]
        if bank == "A":
            mcp.pin_mode(pin_num, mcp.OUTPUT)
            mcp_outputs[name] = ("A", pin_num)
        elif bank == "B":
            mcp.pin_mode(pin_num + 8, mcp.OUTPUT)  # GPIOB pins are 8-15
            mcp_outputs[name] = ("B", pin_num)


# Modbus register callbacks
def my_coil_get_cb(reg_type, address, val):
    print(f'Custom callback, called on getting {reg_type} at {address}, currently: {val}')

def my_coil_set_cb(reg_type, address, val):
    print(f'Custom callback, called on setting {reg_type} at {address} to: {val}')

def my_coil_get_hreg_cb(reg_type, address, val):
    print(f'Custom hreg callback, called on getting {reg_type} at {address}, currently: {val}')

def my_coil_set_hreg_cb(reg_type, address, val):
    print(f'Custom hreg callback, called on setting {reg_type} at {address} to: {val}')


# RTU Client/Slave setup (RP2 example)
rtu_pins = (Pin(0), Pin(1))  # (TX, RX)
uart_id = 0
slave_addr = 10

client = ModbusRTU(
    addr=slave_addr,
    pins=rtu_pins,
    ctrl_pin=Pin(12),
    uart_id=uart_id
)


register_definitions = {
    "HREGS": {
        "LIGHT_1": {
            "register": 1,
            "len": 1,
            "val": 1,
            "on_get_cb": my_coil_get_hreg_cb,
            "on_set_cb": my_coil_set_hreg_cb
        },
        "LIGHT_2": {
            "register": 2,
            "len": 1,
            "val": 1,
            "on_get_cb": my_coil_get_hreg_cb,
            "on_set_cb": my_coil_set_hreg_cb
        }
    }
}


def setup_mux():
    S0.low()
    S1.low()
    S2.low()
    S3.low()
    EN.low()

def set_addr(addr, S0, S1, S2, S3):
    # S0 = LSB, S3 = MSB
    if addr & 0b0001: S0.high()
    else:             S0.low()
    if addr & 0b0010: S1.high()
    else:             S1.low()
    if addr & 0b0100: S2.high()
    else:             S2.low()
    if addr & 0b1000: S3.high()
    else:             S3.low()

def read_all_mux_channels(thermo, S0, S1, S2, S3, settle_s=1.0, do_print=True):
    """
    Steps through mux addresses 0..15 and reads thermo each time.
    Returns a list of 16 readings indexed by channel number.
    """
    readings = []

    for ch in range(16):
        set_addr(ch, S0, S1, S2, S3)
        sleep(settle_s)
        val = thermo.read()
        readings.append(val)
        if do_print:
            print(f"{ch+1}: {val:.2f}")

    sleep(settle_s)
    return readings

def main():
    print("Setting up")
    client.setup_registers(registers=register_definitions)
    print("Done")
    setup_mux()
    try:
        while True:
            read_all_mux_channels(thermo, S0, S1, S2, S3, settle_s=1.0)
            result = client.process()
    except KeyboardInterrupt:
        print('KeyboardInterrupt, stopping RTU client...')
    except Exception as e:
        print(f'Exception during execution: {e}')

if __name__ == "__main__":
    main()
