
# Imports
from machine import Pin
from max6675 import MAX6675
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

def read_temperatures():
    S1.low()
    sleep(1)
    print(f"1: {thermo.read():.2f}")
    S0.high()
    sleep(1)
    print(f"2: {thermo.read():.2f}")
    S1.high()
    S0.low()
    sleep(1)
    print(f"3: {thermo.read():.2f}")

def main():
    print("Setting up")
    client.setup_registers(registers=register_definitions)
    print("Done")
    setup_mux()
    try:
        while True:
            read_temperatures()
            result = client.process()
    except KeyboardInterrupt:
        print('KeyboardInterrupt, stopping RTU client...')
    except Exception as e:
        print(f'Exception during execution: {e}')

if __name__ == "__main__":
    main()
