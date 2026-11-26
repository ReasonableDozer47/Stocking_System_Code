import network
import uasyncio as asyncio
from machine import Pin
import time

SSID = "CenturyLink4990"
PASSWORD = "a6dc3r86f7b4e3"

IP = "192.168.0.44"
SUBNET_MASK = "255.255.255.0"
GATEWAY = "192.168.0.1"
DNS = "8.8.8.8"

ir = Pin(5, Pin.IN)

devices = {}         # real sensor value
device_names = {}    # display names
last_seen = {}       # heartbeat timestamps


# =========================
# WIFI
# =========================
wlan = network.WLAN(network.STA_IF)
wlan.active(True)
wlan.ifconfig((IP, SUBNET_MASK, GATEWAY, DNS))
wlan.connect(SSID, PASSWORD)

while not wlan.isconnected():
    time.sleep(1)

print("Hub IP:", wlan.ifconfig()[0])


# =========================================================
# PARSERS
# =========================================================
def parse_request(request):
    try:
        if "/update?" not in request:
            return None, None

        data = request.split("/update?")[1].split(" ")[0]

        params = {}
        for item in data.split("&"):
            k, v = item.split("=")
            params[k] = v

        return params.get("id"), params.get("value")

    except:
        return None, None


def parse_heartbeat(request):
    try:
        if "/heartbeat?" not in request:
            return None

        data = request.split("/heartbeat?")[1].split(" ")[0]

        params = {}
        for item in data.split("&"):
            k, v = item.split("=")
            params[k] = v

        return params.get("id")

    except:
        return None


# =========================================================
# WEB SERVER
# =========================================================
async def handle_client(reader, writer):

    try:
        request = await reader.read(1024)

        if not request:
            return

        request = request.decode()


        # -------------------------
        # SENSOR UPDATE
        # -------------------------
        node_id, value = parse_request(request)

        if node_id and value:
            devices[node_id] = value
            last_seen[node_id] = time.ticks_ms()

            if node_id not in device_names:
                device_names[node_id] = node_id


        # -------------------------
        # HEARTBEAT UPDATE
        # -------------------------
        hb = parse_heartbeat(request)

        if hb:
            last_seen[hb] = time.ticks_ms()


        # -------------------------
        # DELETE NODE
        # -------------------------
        if "/delete?" in request:

            try:
                data = request.split("/delete?")[1].split(" ")[0]

                params = {}

                for item in data.split("&"):
                    k, v = item.split("=")
                    params[k] = v

                delete_id = params.get("node")

                if delete_id:
                    devices.pop(delete_id, None)
                    device_names.pop(delete_id, None)
                    last_seen.pop(delete_id, None)

                    print("Deleted:", delete_id)

            except Exception as e:
                print("Delete error:", e)


        # -------------------------
        # NAME CHANGE
        # -------------------------
        if "/set?" in request:

            try:
                data = request.split("/set?")[1].split(" ")[0]

                params = {}

                for item in data.split("&"):
                    k, v = item.split("=")
                    params[k] = v

                node_id = params.get("node")
                new_name = params.get("name")

                if node_id and new_name:
                    device_names[node_id] = new_name
                    print("Rename:", node_id, "->", new_name)

            except Exception as e:
                print("Rename error:", e)


        # -------------------------
        # MASTER SENSOR
        # -------------------------
        devices["Master"] = (
            "Stocked" 
            if ir.value() == 1 
            else "Restock_Necessary"
        )


        # -------------------------
        # RESPONSE
        # -------------------------
        if "/set?" in request or "/delete?" in request:

            response = "HTTP/1.1 200 OK\r\n\r\nOK"

        else:

            html = """\
<html>
<head>
<meta http-equiv="refresh" content="10">

<script>
function rename(node, name){
    fetch("/set?node=" + node + "&name=" + name);
}

function deleteNode(node){
    if(confirm("Delete " + node + "?")){
        fetch("/delete?node=" + node);
    }
}
</script>

</head>

<body>

<h1>Jacoby Cues Inventory Page</h1>
"""


            now = time.ticks_ms()


            for node_id in devices:

                name = device_names.get(node_id, node_id)

                status = devices.get(node_id, "Unknown")


                if node_id in last_seen:

                    if time.ticks_diff(
                        now,
                        last_seen[node_id]
                    ) > 30000:

                        status = "Inactive"


                html += """
<p>
<b>{}</b> (ID: {})
<br>

<input type="text"
       value="{}"
       onchange="rename('{}', this.value)">

<input type="checkbox"
       onchange="deleteNode('{}')">

<br>

Status: {}

</p>
""".format(
                    name,
                    node_id,
                    name,
                    node_id,
                    node_id,
                    status
                )


            html += "</body></html>"


            response = (
                "HTTP/1.1 200 OK\r\n"
                "Content-Type: text/html\r\n"
                "\r\n"
                + html
            )


        await writer.awrite(response)


    except Exception as e:
        print("Client error:", e)


    finally:

        try:
            await writer.aclose()

        except:
            pass



# =========================================================
# MASTER LOOP
# =========================================================
async def master_loop():

    while True:

        devices["Master"] = (
            "Stocked"
            if ir.value() == 1
            else "Restock_Necessary"
        )

        await asyncio.sleep(10)



# =========================================================
# MAIN
# =========================================================
async def main():

    print("Starting hub...")

    asyncio.create_task(master_loop())

    server = await asyncio.start_server(
        handle_client,
        "0.0.0.0",
        80
    )

    print("Web server running")

    while True:
        await asyncio.sleep(3600)



asyncio.run(main())