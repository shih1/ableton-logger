from pythonosc.dispatcher import Dispatcher
from pythonosc.osc_server import BlockingOSCUDPServer
from pythonosc.osc_message_builder import OscMessageBuilder

ABLETON_IP = "127.0.0.1"
ABLETON_PORT = 11000  # AbletonOSC listens here
LISTEN_PORT = 11001   # We listen here; sending from this port means replies come back here

SUBSCRIPTIONS = [
    "/live/song/start_listen/is_playing",
    "/live/song/start_listen/tempo",
    "/live/song/start_listen/record_mode",
    "/live/song/start_listen/metronome",
    "/live/song/start_listen/overdub",
    "/live/song/start_listen/loop",
]

def telemetry_handler(address, *args):
    print(f"[OSC]      {address} | {args}")

def send_subscriptions(sock):
    for address in SUBSCRIPTIONS:
        builder = OscMessageBuilder(address=address)
        msg = builder.build()
        sock.sendto(msg.dgram, (ABLETON_IP, ABLETON_PORT))
        print(f"  subscribed: {address}")

def start():
    dispatcher = Dispatcher()
    dispatcher.set_default_handler(telemetry_handler)

    server = BlockingOSCUDPServer(("0.0.0.0", LISTEN_PORT), dispatcher)
    print(f"[OSC] Listening on port {LISTEN_PORT}...")

    send_subscriptions(server.socket)
    print()

    server.serve_forever()

if __name__ == "__main__":
    try:
        start()
    except KeyboardInterrupt:
        print("\nAbleton logger stopped.")
