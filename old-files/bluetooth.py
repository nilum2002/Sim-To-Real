import bluetooth
import time

ble = bluetooth.BLE()
ble.active(True)

UART_UUID = bluetooth.UUID(
    "6E400001-B5A3-F393-E0A9-E50E24DCCA9E"
)

TX_UUID = bluetooth.UUID(
    "6E400003-B5A3-F393-E0A9-E50E24DCCA9E"
)

RX_UUID = bluetooth.UUID(
    "6E400002-B5A3-F393-E0A9-E50E24DCCA9E"
)

TX = (TX_UUID, bluetooth.FLAG_NOTIFY)
RX = (RX_UUID, bluetooth.FLAG_WRITE)

UART_SERVICE = (UART_UUID, (TX, RX))

((tx_handle, rx_handle),) = ble.gatts_register_services(
    (UART_SERVICE,)
)

connections = set()


def advertise():
    name = b"Self-Rising-Robot"

    payload = (
        b"\x02\x01\x06"
        + bytes([len(name) + 1, 0x09])
        + name
    )

    ble.gap_advertise(100000, adv_data=payload)
    print("Advertising...")


def send(data):
    for conn in connections:
        ble.gatts_notify(conn, tx_handle, data)


def ble_irq(event, data):

    if event == 1:  # Connected
        conn_handle, _, _ = data
        connections.add(conn_handle)
        print("Connected")

    elif event == 2:  # Disconnected
        conn_handle, _, _ = data
        connections.discard(conn_handle)
        print("Disconnected")
        advertise()

    elif event == 3:  # Received data
        conn_handle, value_handle = data

        if value_handle == rx_handle:
            message = ble.gatts_read(rx_handle)

            print("Received:", message)

            send(b"ACK")


ble.irq(ble_irq)
advertise()

while True:
    time.sleep_ms(100)