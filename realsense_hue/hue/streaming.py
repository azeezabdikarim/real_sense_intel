"""Hue Entertainment API streaming via UDP."""

import threading
import queue
import time
from hue_entertainment_pykit import create_bridge, Entertainment, Streaming
from ..types import HueCommand


class HueStreamer:
    """Stream color commands to Hue bridge via Entertainment API."""

    def __init__(self, command_queue: queue.Queue, bridge_config: dict):
        """
        Initialize Hue streamer.

        Args:
            command_queue: Queue to read HueCommands from
            bridge_config: Bridge configuration dict
        """
        self.command_queue = command_queue
        self._stop_event = threading.Event()
        self._thread = None

        # Setup bridge
        self.bridge = create_bridge(
            identification=bridge_config['identification'],
            rid=bridge_config.get('rid'),
            ip_address=bridge_config['ip_address'],
            swversion=bridge_config.get('swversion', 1962097030),
            username=bridge_config['username'],
            hue_app_id=bridge_config.get('hue_application_id', 'hue-entertainment-pykit'),
            clientkey=bridge_config['clientkey'],
            name=bridge_config.get('name', 'Main Bridge')
        )

        # Setup entertainment
        ent_service = Entertainment(self.bridge)
        ent_configs = ent_service.get_entertainment_configs()

        # Get entertainment config by ID or use first one
        ent_config_id = bridge_config.get('entertainment_config_id', 0)
        ent_config_list = list(ent_configs.values())
        self.ent_config = ent_config_list[ent_config_id]

        self.streaming = Streaming(
            self.bridge,
            self.ent_config,
            ent_service.get_ent_conf_repo()
        )

    def start(self):
        """Start streaming thread."""
        self.streaming.start_stream()
        self.streaming.set_color_space("xyb")
        self._thread = threading.Thread(target=self._streaming_loop, daemon=True)
        self._thread.start()

    def stop(self):
        """Stop streaming thread."""
        self._stop_event.set()
        if self._thread:
            self._thread.join(timeout=2.0)
        self.streaming.stop_stream()

    def _streaming_loop(self):
        """Main streaming loop running in thread."""
        while not self._stop_event.is_set():
            try:
                # Block with timeout
                command = self.command_queue.get(timeout=0.1)

                # Send to Hue (x, y, brightness, light_id)
                self.streaming.set_input((
                    command.x,
                    command.y,
                    command.brightness,
                    command.light_id
                ))

            except queue.Empty:
                continue
