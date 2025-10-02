from flask import Flask, request, jsonify, Response
import requests
import socket

app = Flask(__name__)

def udp_query_as(as_ip, as_port, hostname, timeout=2.0):
    s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    s.settimeout(timeout)
    msg = f"TYPE=A\nNAME={hostname}\n"
    s.sendto(msg.encode(), (as_ip, as_port))
    try:
        data, _ = s.recvfrom(2048)
        text = data.decode()

        # Parse ALL key=value tokens across all lines
        parts = {}
        for line in text.strip().splitlines():
            for tok in line.strip().split():
                if "=" in tok:
                    k, v = tok.split("=", 1)
                    parts[k.strip().upper()] = v.strip()

        return parts.get("VALUE")  # the IP
    except socket.timeout:
        return None
    finally:
        s.close()


@app.get("/fibonacci")
def route_fib():
    hostname = request.args.get("hostname")
    fs_port = request.args.get("fs_port")
    number = request.args.get("number")
    as_ip = request.args.get("as_ip")
    as_port = request.args.get("as_port")

    if not all([hostname, fs_port, number, as_ip, as_port]):
        return jsonify(error="missing parameters"), 400

    try:
        fs_port_i = int(fs_port)
        as_port_i = int(as_port)
        _ = int(number)  # validate format here, FS also validates
    except Exception:
        return jsonify(error="bad parameter formats"), 400

    ip = udp_query_as(as_ip, as_port_i, hostname)
    if not ip:
        return jsonify(error="AS resolution failed"), 502

    try:
        url = f"http://{ip}:{fs_port_i}/fibonacci"
        r = requests.get(url, params={"number": number}, timeout=3)
    except Exception:
        return jsonify(error="FS unreachable"), 502

    return Response(r.text, status=r.status_code, mimetype="text/plain")

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=8080)
