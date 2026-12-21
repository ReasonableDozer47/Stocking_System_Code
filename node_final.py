import network
import socket
import time
from machine import Pin
import machine

SSID = "Jacoby"
PASSWORD = "BehindTh3*ightBall!"

HUB_IP = "192.168.111.200"
SUBNET_MASK = "255.255.255.0"
GATEWAY = "192.168.111.1"
DNS = "8.8.8.8"
HOST_ADDR = ""
HUB_ADDR = ""
HUB_SUFF = ".254"
TIMEOUT = 10
DEVICE_ID = ""
ADDR = ""
status_pin = Pin(21, Pin.IN)

RUN = True
def address_editor(address = str):
    split_i = address.rindex(".")
    new_address = address[:split_i] + HUB_SUFF
    return new_address

def connect_wifi():
    wifi = network.WLAN(network.WLAN.IF_STA) 		# creates WiFi helper
    wifi.active(False)
    time.sleep(1)
    wifi.active(True)		#Activates helper
    wifi.disconnect()
    time.sleep(1)
    wifi.connect(SSID, PASSWORD)		#Connects to given
    x = wifi.config("mac").hex()
    time.sleep(1)
    count = 0
    
    while not(wifi.isconnected()):
        if count < TIMEOUT:
             time.sleep(1)
        else:
            machine.reset()
            print("reset")
        count += 1
        
    HOST_ADDR = wifi.ifconfig()[2] 		#Gets router IP
    
    if HOST_ADDR == "0.0.0.0":
        machine.reset()
    global HUB_IP
    global ADDR
    global DEVICE_ID
    HUB_IP = address_editor(HOST_ADDR)
    ADDR = wifi.ipconfig("addr4")
    DEVICE_ID = x
    print(wifi.ifconfig())
# =========================================================
# WIFI CONNECT
# =========================================================
"""wlan = network.WLAN(network.STA_IF)
wlan.active(True)
print(wlan.scan())
wlan.connect(SSID, PASSWORD)
x = wlan.config("mac").hex()
timeout = 0
while not wlan.isconnected() and timeout < 20:
    time.sleep(1)
    print(wlan.status())
    timeout += 1

ADDR = wlan.ipconfig("addr4")
DEVICE_ID = x
print("Node started:", wlan.ifconfig())
print("Device ID:", DEVICE_ID)"""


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
    connect_wifi()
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
