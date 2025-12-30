#!/usr/bin/env python3
"""
Jeeves Audio Client
Streams microphone audio to GB10 over WebSocket
Includes system tray icon and GUI status window
"""

import asyncio
import pyaudio
import websockets
import argparse
import sys
import threading
import time
import numpy as np
import math
from enum import Enum
from typing import Optional, Callable


class ClientStatus(Enum):
    """Enum representing the current status of the client"""
    DISCONNECTED = "disconnected"
    CONNECTING = "connecting"
    CONNECTED = "connected"
    STREAMING = "streaming"
    LISTENING = "listening"  # Wake word detected, waiting for input
    TRANSCRIBING = "transcribing"


try:
    import pystray
    from PIL import Image, ImageDraw
    PYSTRAY_AVAILABLE = True

    def create_status_image(status: ClientStatus) -> Image.Image:
        """
        Create a tray icon image with status indicator light.
        
        Status colors:
        - DISCONNECTED: Red
        - CONNECTING: Yellow (pulsing effect in animation)
        - CONNECTED: Blue
        - STREAMING: Green (primary status)
        - LISTENING: Orange
        - TRANSCRIBING: Purple
        """
        # Color mapping
        colors = {
            ClientStatus.DISCONNECTED: (200, 50, 50),    # Red
            ClientStatus.CONNECTING: (255, 200, 0),      # Yellow
            ClientStatus.CONNECTED: (50, 100, 255),      # Blue
            ClientStatus.STREAMING: (50, 200, 50),       # Green
            ClientStatus.LISTENING: (255, 150, 0),       # Orange
            ClientStatus.TRANSCRIBING: (150, 50, 200),   # Purple
        }
        
        # Create base image (dark background)
        width, height = 64, 64
        image = Image.new('RGBA', (width, height), (30, 30, 35, 255))
        draw = ImageDraw.Draw(image)
        
        # Draw butler icon silhouette (simplified)
        # Head
        draw.ellipse([20, 8, 44, 32], fill=(200, 200, 180, 255))
        # Body
        draw.rectangle([16, 32, 48, 56], fill=(60, 60, 70, 255))
        # Bow tie
        draw.polygon([28, 40, 32, 36, 32, 44, 28, 40], fill=(255, 255, 255, 255))
        draw.polygon([36, 40, 32, 36, 32, 44, 36, 40], fill=(255, 255, 255, 255))
        
        # Draw status indicator light (bottom right)
        indicator_x, indicator_y = 50, 50
        indicator_radius = 8
        color = colors.get(status, (128, 128, 128))
        
        # Outer glow
        for i in range(3, 0, -1):
            glow_color = (color[0], color[1], color[2], int(100 / i))
            draw.ellipse(
                [indicator_x - indicator_radius - i, indicator_y - indicator_radius - i,
                 indicator_x + indicator_radius + i, indicator_y + indicator_radius + i],
                outline=glow_color, width=i
            )
        
        # Main indicator
        draw.ellipse(
            [indicator_x - indicator_radius, indicator_y - indicator_radius,
             indicator_x + indicator_radius, indicator_y + indicator_radius],
            fill=color
        )
        
        # Highlight
        draw.ellipse(
            [indicator_x - 4, indicator_y - 4, indicator_x, indicator_y],
            fill=(255, 255, 255, 128)
        )
        
        return image

except ImportError:
    PYSTRAY_AVAILABLE = False

    def create_status_image(status: ClientStatus):
        """Fallback when PIL is not available"""
        return None

try:
    import tkinter as tk
    from tkinter import ttk
    TKINTER_AVAILABLE = True
except ImportError:
    TKINTER_AVAILABLE = False

# Audio settings optimized for STT
SAMPLE_RATE = 16000
CHANNELS = 1
CHUNK_SIZE = 1600  # 100ms chunks at 16kHz
FORMAT = pyaudio.paInt16

# Ding sound settings
DING_FREQ = 880  # Hz (A5 note)
DING_DURATION = 0.15  # seconds
DING_VOLUME = 0.3


def generate_ding():
    """Generate a pleasant ding sound"""
    samples = int(SAMPLE_RATE * DING_DURATION)
    t = np.linspace(0, DING_DURATION, samples, False)
    
    # Main tone with harmonics for a richer sound
    tone = (
        np.sin(2 * np.pi * DING_FREQ * t) * 1.0 +
        np.sin(2 * np.pi * DING_FREQ * 2 * t) * 0.3 +
        np.sin(2 * np.pi * DING_FREQ * 3 * t) * 0.1
    )
    
    # Apply envelope (quick attack, gentle decay)
    attack = int(samples * 0.05)
    decay = samples - attack
    envelope = np.concatenate([
        np.linspace(0, 1, attack),
        np.exp(-np.linspace(0, 5, decay))
    ])
    
    tone = tone * envelope * DING_VOLUME
    
    # Convert to int16
    audio = (tone * 32767).astype(np.int16)
    return audio.tobytes()


class StatusManager:
    """Manages the connection between AudioStreamer and UI components"""
    def __init__(self):
        self._status = ClientStatus.DISCONNECTED
        self._callbacks: list[Callable[[ClientStatus], None]] = []
        self._transcript = ""
        self._wake_word = ""
    
    @property
    def status(self) -> ClientStatus:
        return self._status
    
    @status.setter
    def status(self, value: ClientStatus):
        if self._status != value:
            self._status = value
            for callback in self._callbacks:
                try:
                    callback(value)
                except Exception:
                    pass
    
    def add_callback(self, callback: Callable[[ClientStatus], None]):
        """Register a callback to be called when status changes"""
        self._callbacks.append(callback)
    
    def remove_callback(self, callback: Callable[[ClientStatus], None]):
        """Remove a registered callback"""
        if callback in self._callbacks:
            self._callbacks.remove(callback)
    
    def set_disconnected(self):
        """Set status to disconnected"""
        self.status = ClientStatus.DISCONNECTED
    
    def set_connecting(self):
        """Set status to connecting"""
        self.status = ClientStatus.CONNECTING
    
    def set_connected(self):
        """Set status to connected (ready but not streaming)"""
        self.status = ClientStatus.CONNECTED
    
    def set_streaming(self):
        """Set status to streaming (audio being sent to server)"""
        self.status = ClientStatus.STREAMING
    
    def set_listening(self, wake_word: str = ""):
        """Set status to listening (wake word detected)"""
        self._wake_word = wake_word
        self.status = ClientStatus.LISTENING
    
    def set_transcribing(self):
        """Set status to transcribing (processing speech)"""
        self.status = ClientStatus.TRANSCRIBING
    
    def update_transcript(self, text: str):
        """Update current transcript"""
        self._transcript = text
    
    @property
    def transcript(self) -> str:
        return self._transcript
    
    @property
    def wake_word(self) -> str:
        return self._wake_word


# Global status manager instance
status_manager = StatusManager()


class JeevesUI:
    """Main UI window showing connection and streaming status"""
    
    def __init__(self):
        if not TKINTER_AVAILABLE:
            print("tkinter not available, UI will not be shown")
            self.root = None
            return
        
        self.root = tk.Tk()
        self.root.title("Jeeves - Audio Assistant")
        self.root.geometry("400x350")
        self.root.resizable(True, True)
        self.root.minsize(350, 300)
        
        # Style configuration
        style = ttk.Style()
        style.theme_use('clam')
        
        # Configure colors
        self.colors = {
            'disconnected': '#e74c3c',
            'connecting': '#f39c12',
            'connected': '#3498db',
            'streaming': '#27ae60',
            'listening': '#e67e22',
            'transcribing': '#9b59b6',
            'bg': '#2c3e50',
            'fg': '#ecf0f1',
        }
        
        self._setup_ui()
        self._setup_status_indicators()
        self._setup_transcript_area()
        self._setup_controls()
        
        # Register for status updates
        status_manager.add_callback(self._on_status_change)
        
        # Protocol for window close
        self.root.protocol("WM_DELETE_WINDOW", self._on_close)
    
    def _setup_ui(self):
        """Set up the main UI layout"""
        # Main frame with padding
        main_frame = ttk.Frame(self.root, padding="20")
        main_frame.pack(fill=tk.BOTH, expand=True)
        
        # Title
        title_label = ttk.Label(
            main_frame,
            text="🎩 Jeeves Audio Assistant",
            font=("Helvetica", 16, "bold")
        )
        title_label.pack(pady=(0, 20))
    
    def _setup_status_indicators(self):
        """Set up status indicators section"""
        # Status frame
        status_frame = ttk.LabelFrame(
            self.root,
            text="Status",
            padding="15"
        )
        status_frame.pack(fill=tk.X, padx=20, pady=(0, 15))
        
        # Grid layout for indicators
        self.status_labels = {}
        indicators = [
            ("Connection", "disconnected"),
            ("Microphone", "disconnected"),
            ("Wake Word", "disconnected"),
            ("Transcription", "disconnected"),
        ]
        
        for i, (label_text, color_key) in enumerate(indicators):
            # Label
            label = ttk.Label(
                status_frame,
                text=label_text,
                font=("Helvetica", 10)
            )
            label.grid(row=i, column=0, sticky=tk.W, pady=5)
            
            # Status indicator (colored square)
            indicator = tk.Canvas(
                status_frame,
                width=20,
                height=20,
                bg=self.colors['disconnected'],
                highlightthickness=0
            )
            indicator.grid(row=i, column=1, sticky=tk.W, padx=(15, 5), pady=5)
            self.status_labels[color_key] = indicator
            
            # Status text
            status_text = ttk.Label(
                status_frame,
                text="Disconnected",
                font=("Helvetica", 9),
                foreground=self.colors['disconnected']
            )
            status_text.grid(row=i, column=2, sticky=tk.W, pady=5)
            self.status_labels[f"{color_key}_text"] = status_text
        
        # Main status display (large)
        self.main_status_label = ttk.Label(
            status_frame,
            text="Not Connected",
            font=("Helvetica", 12, "bold"),
            foreground=self.colors['disconnected']
        )
        self.main_status_label.grid(row=4, column=0, columnspan=3, pady=(15, 5))
    
    def _setup_transcript_area(self):
        """Set up the transcription display area"""
        transcript_frame = ttk.LabelFrame(
            self.root,
            text="Live Transcription",
            padding="10"
        )
        transcript_frame.pack(fill=tk.BOTH, expand=True, padx=20, pady=(0, 15))
        
        # Text widget with scrollbar
        self.transcript_text = tk.Text(
            transcript_frame,
            height=6,
            font=("Consolas", 10),
            bg='#1a1a1a',
            fg='#00ff00',
            wrap=tk.WORD,
            state=tk.DISABLED
        )
        self.transcript_text.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        
        scrollbar = ttk.Scrollbar(
            transcript_frame,
            command=self.transcript_text.yview
        )
        scrollbar.pack(side=tk.RIGHT, fill=tk.Y)
        self.transcript_text.config(yscrollcommand=scrollbar.set)
    
    def _setup_controls(self):
        """Set up control buttons"""
        control_frame = ttk.Frame(self.root, padding="10")
        control_frame.pack(fill=tk.X)
        
        # Status indicator legend
        legend_frame = ttk.Frame(control_frame)
        legend_frame.pack(side=tk.LEFT)
        
        legend_items = [
            ("● Disconnected", 'disconnected'),
            ("● Connecting", 'connecting'),
            ("● Connected", 'connected'),
            ("● Streaming", 'streaming'),
            ("● Listening", 'listening'),
            ("● Transcribing", 'transcribing'),
        ]
        
        for text, color_key in legend_items:
            label = ttk.Label(
                legend_frame,
                text=text,
                foreground=self.colors[color_key]
            )
            label.pack(side=tk.LEFT, padx=(0, 10))
        
        # Quit button
        quit_btn = ttk.Button(
            control_frame,
            text="Quit",
            command=self._on_quit
        )
        quit_btn.pack(side=tk.RIGHT)
    
    def _on_status_change(self, status: ClientStatus):
        """Handle status changes from the status manager"""
        if not self.root or not self.root.winfo_exists():
            return
        
        # Schedule update in main thread
        self.root.after(0, lambda: self._update_status_display(status))
    
    def _update_status_display(self, status: ClientStatus):
        """Update the UI to reflect current status"""
        status_info = {
            ClientStatus.DISCONNECTED: ("Not Connected", "disconnected"),
            ClientStatus.CONNECTING: ("Connecting...", "connecting"),
            ClientStatus.CONNECTED: ("Connected", "connected"),
            ClientStatus.STREAMING: ("Streaming Audio", "streaming"),
            ClientStatus.LISTENING: (f"Listening for '{status_manager.wake_word}'", "listening"),
            ClientStatus.TRANSCRIBING: ("Transcribing...", "transcribing"),
        }
        
        text, color_key = status_info[status]
        color = self.colors[color_key]
        
        # Update main status
        self.main_status_label.config(text=text, foreground=color)
        
        # Update individual indicators based on status
        self._update_indicator("Connection", status)
        self._update_indicator("Microphone",
                              ClientStatus.STREAMING if status in (ClientStatus.STREAMING, ClientStatus.LISTENING, ClientStatus.TRANSCRIBING)
                              else ClientStatus.CONNECTED if status == ClientStatus.CONNECTED
                              else ClientStatus.DISCONNECTED)
        self._update_indicator("Wake Word",
                              ClientStatus.LISTENING if status == ClientStatus.LISTENING
                              else ClientStatus.CONNECTED if status in (ClientStatus.CONNECTED, ClientStatus.STREAMING)
                              else ClientStatus.DISCONNECTED)
        self._update_indicator("Transcription",
                              ClientStatus.TRANSCRIBING if status == ClientStatus.TRANSCRIBING
                              else ClientStatus.CONNECTED if status in (ClientStatus.CONNECTED, ClientStatus.STREAMING, ClientStatus.LISTENING)
                              else ClientStatus.DISCONNECTED)
    
    def _update_indicator(self, label: str, status: ClientStatus):
        """Update a specific status indicator"""
        color_map = {
            ClientStatus.DISCONNECTED: 'disconnected',
            ClientStatus.CONNECTING: 'connecting',
            ClientStatus.CONNECTED: 'connected',
            ClientStatus.STREAMING: 'streaming',
            ClientStatus.LISTENING: 'listening',
            ClientStatus.TRANSCRIBING: 'transcribing',
        }
        
        color_key = color_map.get(status, 'disconnected')
        color = self.colors[color_key]
        
        # Update indicator color
        canvas = self.status_labels.get(label.lower().replace(" ", "_"))
        if canvas:
            canvas.config(bg=color)
        
        # Update status text
        text_label = self.status_labels.get(f"{label.lower().replace(' ', '_')}_text")
        if text_label:
            status_text = {
                ClientStatus.DISCONNECTED: "Disconnected",
                ClientStatus.CONNECTING: "Connecting...",
                ClientStatus.CONNECTED: "Ready",
                ClientStatus.STREAMING: "Streaming",
                ClientStatus.LISTENING: "Listening",
                ClientStatus.TRANSCRIBING: "Processing",
            }.get(status, "Unknown")
            text_label.config(text=status_text, foreground=color)
    
    def update_transcript(self, text: str):
        """Update the transcript display"""
        if not self.root or not self.root.winfo_exists():
            return
        
        self.root.after(0, lambda: self._update_transcript_text(text))
    
    def _update_transcript_text(self, text: str):
        """Update the transcript text widget"""
        self.transcript_text.config(state=tk.NORMAL)
        self.transcript_text.insert(tk.END, text + "\n")
        self.transcript_text.see(tk.END)
        self.transcript_text.config(state=tk.DISABLED)
    
    def run(self):
        """Start the UI event loop"""
        if self.root:
            self.root.mainloop()
    
    def destroy(self):
        """Destroy the UI"""
        if self.root:
            self.root.destroy()
    
    def _on_close(self):
        """Handle window close event"""
        # Hide window instead of quitting
        self.root.withdraw()
    
    def _on_quit(self):
        """Handle quit button click"""
        status_manager.set_disconnected()
        self.destroy()
        # Signal main application to quit
        self.root.quit()


class TrayIconManager:
    """Manages the system tray icon with status indicator"""
    
    def __init__(self):
        if not PYSTRAY_AVAILABLE:
            print("pystray not available, tray icon will not be shown")
            self.icon = None
            return
        
        self.icon = None
        self._running = False
        
        # Create initial icon
        self._update_icon(ClientStatus.DISCONNECTED)
        
        # Register for status updates
        status_manager.add_callback(self._on_status_change)
    
    def _update_icon(self, status: ClientStatus):
        """Update the tray icon image based on status"""
        image = create_status_image(status)
        tooltip = f"Jeeves - {self._get_status_text(status)}"
        
        if self.icon:
            self.icon.icon = image
            self.icon.title = tooltip
    
    def _get_status_text(self, status: ClientStatus) -> str:
        """Get human-readable status text"""
        texts = {
            ClientStatus.DISCONNECTED: "Disconnected",
            ClientStatus.CONNECTING: "Connecting...",
            ClientStatus.CONNECTED: "Ready",
            ClientStatus.STREAMING: "Streaming Audio",
            ClientStatus.LISTENING: "Listening",
            ClientStatus.TRANSCRIBING: "Transcribing",
        }
        return texts.get(status, "Unknown")
    
    def _on_status_change(self, status: ClientStatus):
        """Handle status changes"""
        self._update_icon(status)
    
    def _create_menu(self):
        """Create the tray icon menu"""
        def on_open_ui():
            """Show the main UI window"""
            if hasattr(JeevesUI, '_instance'):
                ui = getattr(JeevesUI, '_instance', None)
                if ui and ui.root:
                    ui.root.deiconify()
                    ui.root.lift()
        
        def on_quit():
            """Quit the application"""
            status_manager.set_disconnected()
            if self.icon:
                self.icon.stop()
        
        menu = pystray.Menu(
            pystray.MenuItem("Open UI", on_open_ui),
            pystray.MenuItem("Status", lambda: self._get_status_text(status_manager.status), enabled=False),
            pystray.MenuItem("Quit", on_quit),
        )
        return menu
    
    def run(self):
        """Start the tray icon"""
        if not PYSTRAY_AVAILABLE or not pystray:
            return
        
        image = create_status_image(status_manager.status)
        menu = self._create_menu()
        
        self.icon = pystray.Icon(
            "jeeves",
            image,
            "Jeeves - Audio Assistant",
            menu
        )
        self._running = True
        
        # Run in a separate thread to not block
        def run_icon():
            try:
                self.icon.run()
            except Exception as e:
                print(f"Tray icon error: {e}")
        
        icon_thread = threading.Thread(target=run_icon, daemon=True)
        icon_thread.start()
    
    def stop(self):
        """Stop the tray icon"""
        if self.icon and self._running:
            self.icon.stop()
            self._running = False


class AudioStreamer:
    def __init__(self, server_url: str):
        self.server_url = server_url
        self.audio = pyaudio.PyAudio()
        self.stream = None
        self.output_stream = None
        self.running = False
        self.ding_sound = generate_ding()

    def list_devices(self):
        """List available input devices"""
        print("\nAvailable input devices:")
        for i in range(self.audio.get_device_count()):
            info = self.audio.get_device_info_by_index(i)
            if info['maxInputChannels'] > 0:
                print(f"  [{i}] {info['name']}")
        print()

    def play_ding(self):
        """Play the ding sound"""
        try:
            if self.output_stream is None:
                self.output_stream = self.audio.open(
                    format=FORMAT,
                    channels=CHANNELS,
                    rate=SAMPLE_RATE,
                    output=True
                )
            self.output_stream.write(self.ding_sound)
        except Exception as e:
            print(f"Could not play ding: {e}")

    async def stream_audio(self, device_index: int = None):
        """Main streaming loop with UI status updates"""
        self.running = True
        
        # Update status to connecting
        status_manager.set_connecting()
        
        try:
            self.stream = self.audio.open(
                format=FORMAT,
                channels=CHANNELS,
                rate=SAMPLE_RATE,
                input=True,
                input_device_index=device_index,
                frames_per_buffer=CHUNK_SIZE
            )
        except Exception as e:
            print(f"Failed to open audio device: {e}")
            self.list_devices()
            status_manager.set_disconnected()
            return

        print(f"Connecting to {self.server_url}...")
        
        try:
            async with websockets.connect(self.server_url) as ws:
                # Update status to connected
                status_manager.set_connected()
                
                print("Connected! Streaming audio (Ctrl+C to stop)...")
                print("Press ENTER to manually trigger recording\n")
                
                await ws.send(f"CONFIG:rate={SAMPLE_RATE},channels={CHANNELS},format=int16")
                
                # Update to streaming status
                status_manager.set_streaming()
                
                send_task = asyncio.create_task(self._send_audio(ws))
                recv_task = asyncio.create_task(self._receive_responses(ws))
                input_task = asyncio.create_task(self._handle_input(ws))
                
                await asyncio.gather(send_task, recv_task, input_task)
                
        except websockets.exceptions.ConnectionRefused:
            print(f"Connection refused. Is the server running at {self.server_url}?")
            status_manager.set_disconnected()
        except KeyboardInterrupt:
            print("\nStopping...")
        finally:
            self.running = False
            status_manager.set_disconnected()
            if self.stream:
                self.stream.stop_stream()
                self.stream.close()
            if self.output_stream:
                self.output_stream.stop_stream()
                self.output_stream.close()

    async def _handle_input(self, ws):
        """Handle keyboard input for manual trigger"""
        loop = asyncio.get_event_loop()
        while self.running:
            try:
                await loop.run_in_executor(None, sys.stdin.readline)
                if self.running:
                    print(">>> Manual trigger sent!")
                    await ws.send("TRIGGER:manual")
            except Exception:
                break

    async def _send_audio(self, ws):
        """Send audio chunks to server"""
        loop = asyncio.get_event_loop()
        
        while self.running:
            try:
                audio_data = await loop.run_in_executor(
                    None, 
                    lambda: self.stream.read(CHUNK_SIZE, exception_on_overflow=False)
                )
                await ws.send(audio_data)
                
            except Exception as e:
                if self.running:
                    print(f"Send error: {e}")
                break

    async def _receive_responses(self, ws):
        """Receive and display transcriptions from server with UI updates"""
        loop = asyncio.get_event_loop()
        
        while self.running:
            try:
                response = await ws.recv()
                if response.startswith("TRANSCRIPT:"):
                    text = response[11:]
                    print(f"\r\033[K💬 {text}")
                    # Update UI with transcript
                    status_manager.update_transcript(text)
                elif response.startswith("WAKE:"):
                    wake_word = response[5:]
                    print(f"\r\033[K🎤 Listening... ('{wake_word}' detected)")
                    # Update status to listening
                    status_manager.set_listening(wake_word)
                    # Play ding in background
                    await loop.run_in_executor(None, self.play_ding)
                elif response.startswith("STATUS:"):
                    status_msg = response[7:]
                    print(f"\r\033[K📡 {status_msg}")
                    # Update status based on server message
                    if "transcribing" in status_msg.lower():
                        status_manager.set_transcribing()
                    elif "streaming" in status_msg.lower():
                        status_manager.set_streaming()
                else:
                    print(f"\r\033[K[Server] {response}")
                    
            except websockets.exceptions.ConnectionClosed:
                if self.running:
                    print("Connection closed by server")
                    status_manager.set_disconnected()
                break
            except Exception as e:
                if self.running:
                    print(f"Receive error: {e}")
                break

    def cleanup(self):
        self.audio.terminate()


def main():
    """Main entry point with UI and tray icon support"""
    parser = argparse.ArgumentParser(description='Jeeves Audio Client')
    parser.add_argument('--server', '-s', default='ws://localhost:8765',
                        help='WebSocket server URL (default: ws://localhost:8765)')
    parser.add_argument('--device', '-d', type=int, default=None,
                        help='Input device index (list with --list-devices)')
    parser.add_argument('--list-devices', '-l', action='store_true',
                        help='List available input devices and exit')
    parser.add_argument('--no-tray', action='store_true',
                        help='Disable system tray icon')
    parser.add_argument('--no-ui', action='store_true',
                        help='Disable main UI window')
    
    args = parser.parse_args()
    
    # Initialize UI components
    ui = None
    tray = None
    
    if not args.no_ui and TKINTER_AVAILABLE:
        ui = JeevesUI()
    
    if not args.no_tray and PYSTRAY_AVAILABLE:
        tray = TrayIconManager()
        tray.run()
    
    streamer = AudioStreamer(args.server)
    
    if args.list_devices:
        streamer.list_devices()
        streamer.cleanup()
        return
    
    try:
        asyncio.run(streamer.stream_audio(args.device))
    finally:
        streamer.cleanup()
        status_manager.set_disconnected()
        
        # Clean up UI
        if ui:
            ui.destroy()
        if tray:
            tray.stop()


if __name__ == '__main__':
    main()