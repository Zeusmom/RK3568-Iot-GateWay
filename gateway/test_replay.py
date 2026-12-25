"""Exercise MQTT ingestion and SQLite without starting any network services."""
import asyncio
import json
import time
import unittest
from types import SimpleNamespace
from unittest.mock import AsyncMock, Mock, patch

from app import main


class ReplayTest(unittest.IsolatedAsyncioTestCase):
    async def test_replay_only_enters_history(self):
        store = main.Store(':memory:')
        bus = main.Bus(10, 30)
        alarm = Mock()
        link = main.MqttLink(main.config)
        link.start = link.stop = Mock()
        now = int(time.time())

        async def receive(seq, ts, replay=False):
            body = dict(id=str(seq), ts=ts, ms=459, replay=replay,
                        params=dict(temp='null', humi='null', lux='24', press='1030.9'))
            msg = SimpleNamespace(payload=json.dumps(body).encode())
            await asyncio.to_thread(link._on_message, None, None, msg)
            await asyncio.sleep(0)

        with patch.multiple(main, store=store, bus=bus, mqtt_link=link, alarm=alarm,
                            forwarder=Mock(), start_sources=AsyncMock(return_value=[])), \
             patch.multiple(main.config, ALARM_ENABLED=True, MQTT_FORWARD=False):
            async with main.lifespan(main.app):
                await receive(9, now)
                received = bus.last_rx
                await receive(1, now - 172800, True)
                await receive(1, now - 172800, True)
                self.assertEqual(store.pending_count(), 2)
                self.assertEqual(store.history(259200)[0]['ts'], now - 172800 + .459)
                self.assertEqual(bus.latest()['seq'], 9)
                self.assertIsNone(bus.latest()['temp'])
                self.assertEqual(bus.latest()['lux'], 24)
                self.assertEqual(bus.last_rx, received)
                alarm.evaluate.assert_called_once()
