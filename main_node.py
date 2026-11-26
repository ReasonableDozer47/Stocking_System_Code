import network
import socket
import time
from machine import Pin
import machine

SSID = "CenturyLink4990"
PASSWORD = "a6dc3r86f7b4e3"

HUB_IP = "192.168.0.44"

DEVICE_ID = machine.unique_id().hex()

status_pin = Pin(21, Pin.IN)

RUN = True

# =========================================================
# WIFI CONNECT
# =========================================================
wlan = network.WLAN(network.STA_IF)
wlan.active(True)
wlan.connect(SSID, PASSWORD)

timeout = 0
while not wlan.isconnected() and timeout < 20:
    time.sleep(1)
    timeout += 1

print("Node started:", wlan.ifconfig())
print("Device ID:", DEVICE_ID)


# =========================================================
# SEND FUNCTION
# =========================================================
def send_to_hub(path):
    s = None

    try:
        request = (
            "GET {} HTTP/1.1\r\n"
            "Host: {}\r\n"
            "Connection: close\r\n"
            "\r\n"
        ).format(path, HUB_IP)

        addr = socket.getaddrinfo(HUB_IP, 80)[0][-1]

        s = socket.socket()
        s.settimeout(5)

        s.connect(addr)
        s.send(request.encode())

        # Read and discard the hub's response
        try:
            while True:
                data = s.recv(512)
                if not data:
                    break
        except:
            pass

        return True

    except Exception as e:
        print("Send error:", e)
        return False

    finally:
        if s:
            try:
                s.close()
            except:
                pass


# =========================================================
# MAIN LOOP
# =========================================================
heartbeat_counter = 0

while RUN:

    try:
        # -------------------------
        # SENSOR READ
        # -------------------------
        if status_pin.value():
            sensor_value = "Stocked"
        else:
            sensor_value = "Restock_Needed"

        # -------------------------
        # SEND SENSOR UPDATE
        # -------------------------
        send_to_hub(
            "/update?id={}&value={}".format(
                DEVICE_ID,
                sensor_value
            )
        )

        # -------------------------
        # SEND HEARTBEAT
        #
        # Each loop takes about 3 seconds,
        # so this sends a heartbeat roughly
        # every 60 seconds.
        # -------------------------
        heartbeat_counter += 1

        if heartbeat_counter >= 20:
            send_to_hub(
                "/heartbeat?id={}".format(DEVICE_ID)
            )

            heartbeat_counter = 0

        # -------------------------
        # SAFE DELAY
        # -------------------------
        for _ in range(10):
            time.sleep(0.3)

            if not RUN:
                break

    except Exception as e:
        print("Loop error:", e)
        time.sleep(2)


# =========================================================
# EXIT
# =========================================================
print("Node stopped safely")
