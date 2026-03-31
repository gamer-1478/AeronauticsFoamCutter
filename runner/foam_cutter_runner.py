#!/usr/bin/env python3
"""
Foam Cutter Runner - Serial controller with WebSocket server for Electron integration

Modes:
  1. Interactive CLI - Direct command entry
  2. File runner - Execute .cut files
  3. Server mode - WebSocket server for Electron editor communication

Commands (matching firmware):
  X100  - Move motor 1 by 100 steps
  Y100  - Move motor 2 by 100 steps  
  Z100  - Move motor 3 by 100 steps
  A100  - Move motor 4 by 100 steps
  M100  - Move ALL motors by 100 steps
  S10   - Set step delay to 10ms
  H     - Home (reset positions)
  P     - Print positions
  T     - Test all motors
"""

import serial
import serial.tools.list_ports
import sys
import time
import argparse
import json
import threading
import asyncio

# Optional WebSocket support
try:
    import websockets
    HAS_WEBSOCKETS = True
except ImportError:
    HAS_WEBSOCKETS = False

class FoamCutterController:
    def __init__(self, port=None, baud=9600):
        self.port = port
        self.baud = baud
        self.ser = None
        self.connected = False
        self.position = {'X': 0, 'Y': 0, 'Z': 0, 'A': 0}
        self.step_delay = 5
        self.callbacks = []
        
    def find_arduino(self):
        """Find Arduino serial port"""
        ports = serial.tools.list_ports.comports()
        for port in ports:
            # Common Arduino identifiers
            if any(x in port.description for x in ['Arduino', 'CH340', 'USB', 'Serial']):
                return port.device
            if any(x in port.device for x in ['usbserial', 'ttyUSB', 'ttyACM']):
                return port.device
            if 'COM' in port.device:  # Windows
                return port.device
        return None
    
    def list_ports(self):
        """List available serial ports"""
        ports = []
        for p in serial.tools.list_ports.comports():
            ports.append({
                'device': p.device,
                'description': p.description,
                'hwid': p.hwid
            })
        return ports
    
    def connect(self, port=None):
        """Connect to Arduino"""
        port = port or self.port or self.find_arduino()
        if not port:
            return {'success': False, 'error': 'No Arduino found'}
        
        try:
            self.ser = serial.Serial(port, self.baud, timeout=2)
            time.sleep(2)  # Wait for Arduino reset
            
            # Read startup messages
            startup_msgs = []
            while self.ser.in_waiting:
                line = self.ser.readline().decode('utf-8', errors='ignore').strip()
                if line:
                    startup_msgs.append(line)
            
            self.connected = True
            self.port = port
            return {
                'success': True, 
                'port': port, 
                'messages': startup_msgs
            }
            
        except serial.SerialException as e:
            return {'success': False, 'error': str(e)}
    
    def disconnect(self):
        """Disconnect from Arduino"""
        if self.ser and self.ser.is_open:
            self.ser.close()
        self.connected = False
        return {'success': True}
    
    def send(self, cmd):
        """Send command and get response"""
        if not self.ser or not self.ser.is_open:
            return {'success': False, 'error': 'Not connected'}
        
        cmd = cmd.strip()
        if not cmd:
            return {'success': True, 'response': ''}
        
        try:
            self.ser.write(f"{cmd}\n".encode())
            self.ser.flush()
            
            # Wait for response
            time.sleep(0.05)
            responses = []
            while self.ser.in_waiting:
                line = self.ser.readline().decode('utf-8', errors='ignore').strip()
                if line:
                    responses.append(line)
                    self._parse_response(line)
            
            # Notify callbacks
            for callback in self.callbacks:
                callback({'type': 'response', 'command': cmd, 'responses': responses})
            
            return {'success': True, 'command': cmd, 'responses': responses}
            
        except serial.SerialException as e:
            return {'success': False, 'error': str(e)}
    
    def _parse_response(self, line):
        """Parse Arduino response for position updates"""
        if line.startswith('POS:'):
            # Parse position: "POS: X=100 Y=200 Z=300 A=400"
            parts = line[4:].split()
            for part in parts:
                if '=' in part:
                    axis, val = part.split('=')
                    self.position[axis] = int(val)
    
    def run_file(self, filepath, progress_callback=None):
        """Run commands from a .cut file"""
        with open(filepath, 'r') as f:
            lines = f.readlines()
        
        # Filter out comments and empty lines
        commands = [l.strip() for l in lines if l.strip() and not l.strip().startswith('#') and not l.strip().startswith(';')]
        total = len(commands)
        
        results = []
        for i, cmd in enumerate(commands):
            result = self.send(cmd)
            results.append(result)
            
            if progress_callback:
                progress_callback({
                    'current': i + 1,
                    'total': total,
                    'command': cmd,
                    'progress': (i + 1) / total * 100
                })
            
            # Don't hammer the Arduino
            time.sleep(0.02)
        
        return {'success': True, 'total': total, 'results': results}
    
    def test_motors(self):
        """Test all motors with small movements"""
        results = []
        
        self.send('S10')  # Slow speed for testing
        results.append(self.send('T'))  # Built-in test command
        
        return {'success': True, 'results': results}
    
    def home(self):
        """Home all axes"""
        return self.send('H')
    
    def emergency_stop(self):
        """Emergency stop - just close the connection"""
        self.disconnect()
        return {'success': True, 'message': 'Emergency stop - disconnected'}
    
    def get_status(self):
        """Get current status"""
        return {
            'connected': self.connected,
            'port': self.port,
            'position': self.position,
            'stepDelay': self.step_delay
        }


class WebSocketServer:
    """WebSocket server for Electron editor communication"""
    
    def __init__(self, controller, host='localhost', port=8765):
        self.controller = controller
        self.host = host
        self.port = port
        self.clients = set()
        
    async def handler(self, websocket):
        """Handle WebSocket connection (websockets 10+ API - no path argument)"""
        self.clients.add(websocket)
        remote = getattr(websocket, 'remote_address', 'unknown')
        print(f"Client connected from {remote}")
        
        try:
            async for message in websocket:
                print(f"[WS] Received: {message[:100]}...")
                response = await self.handle_message(message)
                print(f"[WS] Sending: {json.dumps(response)[:100]}...")
                await websocket.send(json.dumps(response))
        except websockets.exceptions.ConnectionClosed as e:
            print(f"Connection closed: {e}")
        except Exception as e:
            print(f"Error in handler: {e}")
        finally:
            self.clients.discard(websocket)
            print(f"Client disconnected")
    
    async def handle_message(self, message):
        """Handle incoming WebSocket message"""
        try:
            data = json.loads(message)
            action = data.get('action')
            
            if action == 'list_ports':
                return {'action': 'ports', 'ports': self.controller.list_ports()}
            
            elif action == 'connect':
                port = data.get('port')
                return {'action': 'connected', **self.controller.connect(port)}
            
            elif action == 'disconnect':
                return {'action': 'disconnected', **self.controller.disconnect()}
            
            elif action == 'send':
                cmd = data.get('command', '')
                return {'action': 'response', **self.controller.send(cmd)}
            
            elif action == 'test':
                return {'action': 'test_result', **self.controller.test_motors()}
            
            elif action == 'home':
                return {'action': 'home_result', **self.controller.home()}
            
            elif action == 'estop':
                return {'action': 'estop_result', **self.controller.emergency_stop()}
            
            elif action == 'status':
                return {'action': 'status', **self.controller.get_status()}
            
            elif action == 'run_file':
                filepath = data.get('filepath')
                result = await asyncio.to_thread(
                    self.controller.run_file, 
                    filepath,
                    lambda p: asyncio.create_task(self.broadcast({'action': 'progress', **p}))
                )
                return {'action': 'file_complete', **result}
            
            else:
                return {'action': 'error', 'error': f'Unknown action: {action}'}
                
        except json.JSONDecodeError:
            # Treat as raw command
            return {'action': 'response', **self.controller.send(message)}
        except Exception as e:
            return {'action': 'error', 'error': str(e)}
    
    async def broadcast(self, message):
        """Broadcast message to all connected clients"""
        if self.clients:
            await asyncio.gather(*[
                client.send(json.dumps(message)) 
                for client in self.clients
            ])
    
    async def start(self):
        """Start the WebSocket server"""
        print(f"Starting WebSocket server on ws://{self.host}:{self.port}")
        async with websockets.serve(self.handler, self.host, self.port):
            await asyncio.Future()  # Run forever


def interactive_mode(controller):
    """Run in interactive CLI mode"""
    print("Connecting...")
    result = controller.connect()
    
    if not result['success']:
        print(f"Connection failed: {result.get('error')}")
        print("\nAvailable ports:")
        for p in controller.list_ports():
            print(f"  {p['device']}: {p['description']}")
        return
    
    print(f"Connected to {result['port']}")
    for msg in result.get('messages', []):
        print(f"[Arduino] {msg}")
    
    print("\nInteractive mode - type commands (or 'quit' to exit)")
    print("Commands: X Y Z A M (steps), S (delay), H (home), P (pos), T (test)")
    print()
    
    while True:
        try:
            cmd = input("> ").strip()
            
            if cmd.lower() in ['quit', 'exit', 'q']:
                break
            
            if not cmd:
                continue
            
            result = controller.send(cmd)
            if result['success']:
                for resp in result.get('responses', []):
                    print(f"[Arduino] {resp}")
            else:
                print(f"Error: {result.get('error')}")
                
        except KeyboardInterrupt:
            print("\nExiting...")
            break
    
    controller.disconnect()
    print("Disconnected.")


def main():
    parser = argparse.ArgumentParser(description='Foam Cutter Controller')
    parser.add_argument('-p', '--port', help='Serial port (auto-detect if not specified)')
    parser.add_argument('-b', '--baud', type=int, default=9600, help='Baud rate (default: 9600)')
    parser.add_argument('-f', '--file', help='Run commands from file')
    parser.add_argument('-c', '--command', help='Run single command')
    parser.add_argument('-s', '--server', action='store_true', help='Run as WebSocket server for Electron')
    parser.add_argument('--host', default='localhost', help='WebSocket host (default: localhost)')
    parser.add_argument('--ws-port', type=int, default=8765, help='WebSocket port (default: 8765)')
    args = parser.parse_args()
    
    controller = FoamCutterController(port=args.port, baud=args.baud)
    
    # Server mode
    if args.server:
        if not HAS_WEBSOCKETS:
            print("WebSocket support requires 'websockets' package.")
            print("Install with: pip install websockets")
            sys.exit(1)
        
        server = WebSocketServer(controller, host=args.host, port=args.ws_port)
        asyncio.run(server.start())
        return
    
    # Single command
    if args.command:
        result = controller.connect()
        if result['success']:
            result = controller.send(args.command)
            for resp in result.get('responses', []):
                print(f"[Arduino] {resp}")
            controller.disconnect()
        else:
            print(f"Connection failed: {result.get('error')}")
        return
    
    # Run file
    if args.file:
        result = controller.connect()
        if result['success']:
            print(f"Running {args.file}...")
            
            def progress(p):
                print(f"[{p['current']}/{p['total']}] {p['command']}")
            
            controller.run_file(args.file, progress)
            controller.disconnect()
        else:
            print(f"Connection failed: {result.get('error')}")
        return
    
    # Interactive mode
    interactive_mode(controller)


if __name__ == '__main__':
    main()
