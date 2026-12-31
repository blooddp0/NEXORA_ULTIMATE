import sys, time, threading, urllib.request, logging
sys.path.insert(0, r"c:\Users\illie\OneDrive\Bureau\NEXORA_ULTIMATE")
logging.disable(logging.CRITICAL)
from app import create_app
app = create_app()
def run_server():
    logging.disable(logging.CRITICAL)
    app.run(host="127.0.0.1", port=5004, debug=False, use_reloader=False)
t = threading.Thread(target=run_server, daemon=True)
t.start()
time.sleep(3)
for path in ["/", "/api/health"]:
    try:
        with urllib.request.urlopen("http://127.0.0.1:5004" + path, timeout=4) as r:
            body = r.read().decode("utf-8")
            sys.stdout.write("OK " + path + " HTTP=" + str(r.status) + " NEXORA=" + str("NEXORA" in body) + "\n")
            sys.stdout.flush()
    except Exception as e:
        sys.stdout.write("FAIL " + path + " " + str(e) + "\n")
        sys.stdout.flush()
