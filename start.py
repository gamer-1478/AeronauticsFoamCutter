#!/usr/bin/env python3
"""
One command to start the CNC Foam Cutter system.
Run: python start.py
"""

import subprocess
import webbrowser
import time
import os
import sys
import signal

def main():
    base_dir = os.path.dirname(os.path.abspath(__file__))
    runner_path = os.path.join(base_dir, 'runner', 'foam_cutter_runner.py')
    editor_path = os.path.join(base_dir, 'editor', 'index.html')
    
    print("=" * 50)
    print("  CNC Foam Cutter - Starting...")
    print("=" * 50)
    
    # Install dependencies if needed
    try:
        import serial
    except ImportError:
        print("\nInstalling pyserial...")
        subprocess.run([sys.executable, '-m', 'pip', 'install', 'pyserial'])
    
    try:
        import websockets
    except ImportError:
        print("\nInstalling websockets...")
        subprocess.run([sys.executable, '-m', 'pip', 'install', 'websockets'])
    
    # Start WebSocket server (don't capture output so we can see it)
    print("\n[1/2] Starting WebSocket server on ws://localhost:8765...")
    server_process = subprocess.Popen(
        [sys.executable, runner_path, '--server'],
        # Don't capture - let output go to console
    )
    
    # Wait for server to start
    time.sleep(2)
    
    # Check if server started
    if server_process.poll() is not None:
        print("ERROR: Server failed to start!")
        return
    
    # Open the editor in default browser
    print("[2/2] Opening editor in browser...")
    webbrowser.open('file://' + editor_path)
    
    print("\n" + "=" * 50)
    print("  Ready! Editor opened in your browser.")
    print("  WebSocket server running on ws://localhost:8765")
    print("  Press Ctrl+C to stop.")
    print("=" * 50 + "\n")
    
    # Handle Ctrl+C gracefully
    def signal_handler(sig, frame):
        print("\nShutting down...")
        server_process.terminate()
        server_process.wait()
        print("Done.")
        sys.exit(0)
    
    signal.signal(signal.SIGINT, signal_handler)
    signal.signal(signal.SIGTERM, signal_handler)
    
    # Keep running
    try:
        while True:
            time.sleep(1)
            # Check if server is still running
            if server_process.poll() is not None:
                print("Server stopped unexpectedly!")
                break
    except KeyboardInterrupt:
        signal_handler(None, None)

if __name__ == '__main__':
    main()
