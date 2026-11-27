import network
import socket
import time
from machine import Pin
import machine
import json

SSID = "Puzach"
PASSWORD = "Nathan5*"
HOST_ADDR = ""

HUB_ADDR = ""
HUB_SUFF = ".254"
TIMEOUT = 10


device_names = {}
device_status = {}
test = "placeholder"
x = 0
#NOTE: ONLY TAKE ADDR AND WIFI PORTIONS + add excepection for socket failure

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
    time.sleep(1)
    count = 0
    
    while not(wifi.isconnected()):
        if count < TIMEOUT:
             time.sleep(1)
        else:
            machine.reset()
        count += 1
        
    HOST_ADDR = wifi.ifconfig()[2] 		#Gets router IP
    if HOST_ADDR == "0.0.0.0":
        machine.reset()
        
    wifi.ifconfig([address_editor(HOST_ADDR), "255.255.255.0", HOST_ADDR, HOST_ADDR]) 		#sets hub IP
    print(wifi.ifconfig())


ws = socket.socket(socket.AF_INET, socket.SOCK_STREAM) #TCP socket for WiFi communication
try:
    ws.bind(('', 80))
except:
    machine.reset()
ws.listen(5)
def parse_request(request):
    if request.find("/set?value="):
        new_name = request.split("=")
        test = new_name
        print(new_name)
def webpage():
    html = """
           <html><h1>This is a webpage</h1>
           
           <script>
           function rename (value){{
           fetch("/set?value=" + value);}}
           </script>
           <input type = "text">
           <p><meta http-equiv = "refresh" content = 10>l is {} </p>
        
           </html>     """.format(x)
    return html
    
    
def main():
    connect_wifi()
    global x
    while True:
        conn, addr = ws.accept()
        request = conn.recv(1024)
        request = str(request)
        response = webpage()
        conn.send('HTTP/1.1 200 OK\n')
        conn.send('Content-Type: text/html\n')
        conn.send('Connection: close\n\n')
        conn.sendall(response)
        conn.close()
        time.sleep(1)
        x += 1
main()
