"""
Ableton Live Action Tracker (Polling Version)
Polls AbletonOSC every 0.5 seconds to detect changes and logs them to a file.

Requirements:
    pip install python-osc

Setup:
1. Download and install AbletonOSC from: https://github.com/ideoforms/AbletonOSC
   - Download the .zip from releases
   - Extract to: ~/Music/Ableton/User Library/Remote Scripts/AbletonOSC/
   
2. In Ableton Live:
   - Preferences > Link/Tempo/MIDI > Control Surface
   - Select "AbletonOSC" from the dropdown
   - Restart Ableton
   
3. Run this script:
   python ableton_tracker.py

4. All actions will be logged to 'ableton_session_log.txt'
"""

from pythonosc import udp_client
from pythonosc.osc_server import BlockingOSCUDPServer
from pythonosc.dispatcher import Dispatcher
import time
from datetime import datetime
import threading
import argparse

class AbletonTracker:
    def __init__(self, output_file="ableton_session_log.txt", ableton_ip="127.0.0.1", send_port=11000, receive_port=11002):
        self.output_file = output_file
        self.ableton_ip = ableton_ip
        self.send_port = send_port
        self.receive_port = receive_port
        self.client = None
        self.session_start = datetime.now()
        
        # State tracking
        self.previous_state = {
            'tracks': {},
            'tempo': None,
            'is_playing': None,
        }
        
        # Response storage
        self.responses = {}
        self.response_lock = threading.Lock()
        
        # Clear log file
        with open(self.output_file, 'w') as f:
            f.write(f"=== Ableton Live Session Log ===\n")
            f.write(f"Started: {self.session_start.strftime('%Y-%m-%d %H:%M:%S')}\n\n")
    
    def log_entry(self, message):
        """Write a timestamped entry to the log file"""
        timestamp = datetime.now().strftime("%H:%M:%S")
        elapsed = str(datetime.now() - self.session_start).split('.')[0]
        
        log_line = f"[{timestamp}] (+{elapsed}) - {message}\n"
        
        with open(self.output_file, 'a') as f:
            f.write(log_line)
        
        print(log_line.strip())
    
    def connect(self):
        """Connect to AbletonOSC"""
        print(f"Connecting to AbletonOSC at {self.ableton_ip}:{self.send_port}...")
        try:
            self.client = udp_client.SimpleUDPClient(self.ableton_ip, self.send_port)
            print(f"✓ Connected!")
            print(f"✓ Listening for responses on port {self.receive_port}")
            self.log_entry("SESSION STARTED")
            return True
        except Exception as e:
            print(f"✗ Connection failed: {e}")
            return False
    
    def handle_response(self, address, *args):
        """Handle OSC responses from Ableton"""
        with self.response_lock:
            self.responses[address] = args
    
    def start_response_listener(self):
        """Start server to listen for responses from AbletonOSC"""
        dispatcher = Dispatcher()
        dispatcher.map("/*", self.handle_response)
        
        server = BlockingOSCUDPServer((self.ableton_ip, self.receive_port), dispatcher)
        
        def serve():
            try:
                server.serve_forever()
            except:
                pass
        
        thread = threading.Thread(target=serve, daemon=True)
        thread.start()
        print(f"✓ Response listener started on port {self.receive_port}")
    
    def send_query(self, address):
        """Send a query to AbletonOSC"""
        try:
            self.client.send_message(address, [])
        except Exception as e:
            pass
    
    def get_response(self, address, timeout=0.1):
        """Get response for a specific address"""
        start = time.time()
        while time.time() - start < timeout:
            with self.response_lock:
                if address in self.responses:
                    result = self.responses[address]
                    del self.responses[address]
                    return result
            time.sleep(0.01)
        return None
    
    def query_and_get(self, address, timeout=0.1):
        """Send query and wait for response"""
        self.send_query(address)
        return self.get_response(address, timeout)
    
    def poll_transport(self):
        """Poll transport state"""
        # Check if playing
        response = self.query_and_get("/live/song/get/is_playing")
        if response and len(response) > 0:
            is_playing = bool(response[0])
            prev_playing = self.previous_state.get('is_playing')
            if prev_playing is not None and is_playing != prev_playing:
                status = "▶️  PLAY" if is_playing else "⏸️  STOP"
                self.log_entry(status)
            self.previous_state['is_playing'] = is_playing
        
        # Check tempo
        response = self.query_and_get("/live/song/get/tempo")
        if response and len(response) > 0:
            tempo = float(response[0])
            prev_tempo = self.previous_state.get('tempo')
            if prev_tempo is not None and abs(tempo - prev_tempo) > 0.1:
                self.log_entry(f"🎵 Tempo: {prev_tempo:.1f} → {tempo:.1f} BPM")
            self.previous_state['tempo'] = tempo
    
    def poll_tracks(self):
        """Poll all tracks for changes"""
        # Get number of tracks
        response = self.query_and_get("/live/song/get/num_tracks")
        if not response or len(response) == 0:
            return
        
        num_tracks = int(response[0])
        prev_num_tracks = self.previous_state.get('num_tracks', 0)
        
        if num_tracks > prev_num_tracks:
            self.log_entry(f"➕ Track added (now {num_tracks} tracks)")
        elif num_tracks < prev_num_tracks:
            self.log_entry(f"➖ Track removed (now {num_tracks} tracks)")
        
        self.previous_state['num_tracks'] = num_tracks
        
        # Poll each track
        for track_idx in range(num_tracks):
            self.poll_track(track_idx)
    
    def poll_track(self, track_idx):
        """Poll a specific track for changes"""
        track_key = f"track_{track_idx}"
        
        if track_key not in self.previous_state['tracks']:
            self.previous_state['tracks'][track_key] = {}
        
        prev_track = self.previous_state['tracks'][track_key]
        
        # Get track name
        response = self.query_and_get(f"/live/song/get/track_data", 0.05)
        if response and len(response) > track_idx * 3:
            track_name = response[track_idx * 3 + 1] if len(response) > track_idx * 3 + 1 else f"Track {track_idx + 1}"
            
            if 'name' not in prev_track:
                prev_track['name'] = track_name
            elif prev_track['name'] != track_name:
                self.log_entry(f"✏️  Renamed: {prev_track['name']} → {track_name}")
                prev_track['name'] = track_name
        else:
            track_name = prev_track.get('name', f"Track {track_idx + 1}")
        
        # Get volume
        response = self.query_and_get(f"/live/track/get/volume", 0.05)
        self.send_query(f"/live/track/get/volume")
        time.sleep(0.02)
        
        # Get mute state
        response = self.query_and_get(f"/live/track/get/mute", 0.05)
        
        # Get solo state  
        response = self.query_and_get(f"/live/track/get/solo", 0.05)
        
        # Get number of devices
        response = self.query_and_get(f"/live/track/get/num_devices", 0.05)
        if response and len(response) > 0:
            num_devices = int(response[0])
            prev_devices = prev_track.get('num_devices', 0)
            
            if num_devices > prev_devices:
                self.log_entry(f"➕ Device added to {track_name} (now {num_devices} devices)")
            elif num_devices < prev_devices:
                self.log_entry(f"➖ Device removed from {track_name} (now {num_devices} devices)")
            
            prev_track['num_devices'] = num_devices
    
    def poll_session(self, poll_interval=0.5):
        """Main polling loop"""
        print(f"\n📝 Logging to: {self.output_file}")
        print(f"🔄 Polling every {poll_interval}s...")
        print("Press Ctrl+C to stop\n")
        
        try:
            iteration = 0
            while True:
                iteration += 1
                
                # Every iteration, poll different things
                if iteration % 1 == 0:  # Every time
                    self.poll_transport()
                
                if iteration % 2 == 0:  # Every other time
                    self.poll_tracks()
                
                time.sleep(poll_interval)
        
        except KeyboardInterrupt:
            self.log_entry("SESSION ENDED")
            print("\n✓ Session tracking stopped")
            print(f"✓ Log saved to: {self.output_file}")

def main():
    parser = argparse.ArgumentParser(description='Track Ableton Live session changes via polling')
    parser.add_argument('--output', default='ableton_session_log.txt', help='Output log file')
    parser.add_argument('--send-port', type=int, default=11000, help='Port to send queries to AbletonOSC')
    parser.add_argument('--receive-port', type=int, default=11002, help='Port to receive responses from AbletonOSC')
    parser.add_argument('--interval', type=float, default=0.5, help='Polling interval in seconds')
    
    args = parser.parse_args()
    
    tracker = AbletonTracker(
        output_file=args.output,
        send_port=args.send_port,
        receive_port=args.receive_port
    )
    
    if tracker.connect():
        tracker.start_response_listener()
        time.sleep(0.5)  # Give listener time to start
        tracker.poll_session(poll_interval=args.interval)
    else:
        print("\n❌ Failed to start tracking")
        print("\nSetup checklist:")
        print("1. AbletonOSC installed in Remote Scripts")
        print("2. AbletonOSC selected in Ableton Preferences")
        print("3. Ableton Live is running")

if __name__ == "__main__":
    main()