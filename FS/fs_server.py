from flask import Flask, request, jsonify, Response
import socket

app = Flask(__name__)

def send_udp(ip, port, text, timeout=2.0):
    s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    s.settimeout(timeout)
    s.sendto(text.encode(), (ip, port))
    try:
        data, _ = s.recvfrom(2048)
        return data.decode()
    except socket.timeout:
        return None
    finally:
        s.close()

def fib(n: int) -> int:
    if n < 0:
        raise ValueError("negative not allowed")
    a, b = 0, 1
    for _ in range(n):
        a, b = b, a + b
    return a

@app.put("/register")
def register():
    try:
        body = request.get_json(force=True)
        hostname = str(body["hostname"])
        ip = str(body["ip"])
        as_ip = str(body["as_ip"])
        as_port = int(body["as_port"])
    except Exception:
        return jsonify(error="bad body"), 400

    # Build the registration message per spec
    msg = f"TYPE=A\nNAME={hostname}\nVALUE={ip}\nTTL=10\n"
    resp = send_udp(as_ip, as_port, msg)

    if not resp or "STATUS=OK" not in resp:
        return jsonify(error="AS did not confirm"), 502

    return Response("registered\n", status=201, mimetype="text/plain")

@app.get("/fibonacci")
def fibonacci():
    num = request.args.get("number", None)
    if num is None:
        return jsonify(error="missing number"), 400
    try:
        n = int(num)
    except Exception:
        return jsonify(error="bad format"), 400

    try:
        val = fib(n)
    except ValueError:
        return jsonify(error="negative not allowed"), 400

    return Response(str(val) + "\n", status=200, mimetype="text/plain")

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=9090)
