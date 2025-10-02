import json
import os
import socket
import threading

UDP_IP = "0.0.0.0"
UDP_PORT = 53533
DB_FILE = "records.json"
LOCK = threading.Lock()

def load_db():
    if not os.path.exists(DB_FILE):
        return {}
    try:
        with open(DB_FILE, "r") as f:
            return json.load(f)
    except Exception:
        return {}

def save_db(db):
    tmp = DB_FILE + ".tmp"
    with open(tmp, "w") as f:
        json.dump(db, f)
    os.replace(tmp, DB_FILE)

def parse_lines(data):
    # Incoming lines like "KEY=VALUE"
    lines = data.strip().splitlines()
    parsed = {}
    for ln in lines:
        ln = ln.strip()
        if not ln:
            continue
        if "=" in ln:
            k, v = ln.split("=", 1)
            parsed[k.strip().upper()] = v.strip()
        else:
            # allow bare TYPE=A, NAME=fibonacci.com lines too
            k = ln.strip().upper()
            parsed[k] = ""
    return parsed

def handle_packet(data, addr, sock, db):
    text = data.decode(errors="ignore")
    msg = parse_lines(text)

    # Registration if VALUE present with TYPE=A and NAME=...
    is_registration = (
        msg.get("TYPE") == "A"
        and "NAME" in msg
        and "VALUE" in msg
        and "TTL" in msg
    )

    # Query if TYPE=A and NAME present and VALUE missing
    is_query = (
        msg.get("TYPE") == "A"
        and "NAME" in msg
        and "VALUE" not in msg
    )

    if is_registration:
        name = msg["NAME"]
        value = msg["VALUE"]
        ttl = int(msg.get("TTL", "10") or "10")
        with LOCK:
            db[name] = {"ip": value, "ttl": ttl}
            save_db(db)
        resp = "STATUS=OK\n"
        sock.sendto(resp.encode(), addr)
        return

    if is_query:
        name = msg["NAME"]
        with LOCK:
            rec = db.get(name)
        if rec:
            resp = f"TYPE=A\nNAME={name} VALUE={rec['ip']} TTL={rec['ttl']}\n"
        else:
            # name not found, you could also return empty
            resp = f"TYPE=A\nNAME={name}\n"
        sock.sendto(resp.encode(), addr)
        return

    # Default: unrecognized
    sock.sendto(b"STATUS=ERROR\n", addr)

def main():
    db = load_db()
    sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    sock.bind((UDP_IP, UDP_PORT))
    print(f"[AS] UDP listening on {UDP_IP}:{UDP_PORT}")

    while True:
        data, addr = sock.recvfrom(4096)
        handle_packet(data, addr, sock, db)

if __name__ == "__main__":
    main()
