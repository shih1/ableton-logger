import threading
import ableton_logger
import keyboard_logger

if __name__ == "__main__":
    print("=== Ableton Logger Starting ===\n")

    # Keyboard logger runs in a background thread (blocking join)
    kb_thread = threading.Thread(target=keyboard_logger.start, daemon=True)
    kb_thread.start()

    # OSC logger runs on the main thread
    try:
        ableton_logger.start()
    except KeyboardInterrupt:
        print("\nStopped.")
 