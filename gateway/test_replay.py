"""Exercise MQTT ingestion and SQLite without starting any network services."""
import asyncio
import json
import time
import unittest
from types import SimpleNamespace
from unittest.mock import AsyncMock, Mock, patch

from app import main
from app.bus import Bus
from app.forwarder import Forwarder


class ReplayTest(unittest.IsolatedAsyncioTestCase):
    def test_forwarder_aggregates_complete_windows(self):
        class Cfg:
            CLOUD_BATCH = 50
            CLOUD_POLL_S = 0.01
            CLOUD_AGGREGATE_S = 10
            CLOUD_QOS = 0
            CLOUD_ACK_TIMEOUT = 1
            CLOUD_TOPIC = "cloud/property"
            CLOUD_ALARM_TOPIC = "cloud/alarm"
        rows = [
            {"rowid": 1, "ts": 100.0, "seq": 1, "temp": 1, "humi": 2, "lux": 3,
             "press": 4, "temp_ext": None, "humi_ext": None, "source": "mqtt"},
            {"rowid": 2, "ts": 105.0, "seq": 2, "temp": 2, "humi": 3, "lux": 4,
             "press": 5, "temp_ext": None, "humi_ext": None, "source": "mqtt"},
        ]
        class Info:
            rc = 0
            def wait_for_publish(self, timeout): pass
            def is_published(self): return True
        class Client:
            def __init__(self): self.payloads = []
            def publish(self, topic, body, qos): self.payloads.append(json.loads(body)); return Info()
        class Store:
            def pending_count(self): return len(rows)
            def fetch_pending(self, limit): return rows
            def mark_forwarded(self, ids): self.ids = ids
        f = Forwarder(Cfg, Store())
        f.client = Client()
        f.connected = True
        batches = f._select_batches(rows, now=130)
        self.assertEqual(len(batches), 1)
        self.assertEqual(batches[0][0][-1]["seq"], 2)
        self.assertEqual(batches[0][1]["aggregate"]["count"], 2)
    def test_diag_is_separate_and_expires(self):
        link = main.MqttLink(main.config)
        link.on_diag = main._receive_diag
        link.on_sample = Mock()
        bus = Bus(10, 30)
        data = dict(fw="v0.9", reset="software", uptime_s=45, interval=60,
                    heap_total=32768, heap_free=14752, heap_min=13520,
                    lv_total=65536, lv_free=23824, cache=0, capacity=16384,
                    dropped=0, reconnects=0, sync_ok=1, sync_age_s=10,
                    aht20=0, bmp280=1, bh1750=1,
                    stack_words=dict(key=362, sensor=322, gui=1538, cloud=786, wdg=233))

        def send(body, retain=False):
            link._on_message(None, None, SimpleNamespace(topic=link.topic_diag,
                payload=json.dumps(body).encode(), retain=retain))

        with patch.multiple(main, bus=bus, device_diag=None, state={}, store=Mock(),
                            forwarder=Mock()), patch("time.monotonic", return_value=100) as clock:
            send(data, True)
            send(dict(data, heap_free=65536))
            self.assertIsNone(main.api_health()["device"]["data"])
            send(data)
            self.assertTrue(main.api_status()["device"]["fresh"])
            self.assertEqual(main.api_health()["device"]["data"]["aht20"], 0)
            bus.set_report_interval(5)
            self.assertEqual(bus.offline_timeout(), 160)
            self.assertEqual(bus.last_rx, 0)
            link.on_sample.assert_not_called()
            clock.return_value = 135
            send({"params": {}})
            self.assertFalse(main.api_health()["device"]["fresh"])

    def test_observed_interval_expands_offline_timeout(self):
        bus = Bus(10, 30)
        self.assertEqual(bus.offline_timeout(), 30)
        bus.set_report_interval(60)
        self.assertEqual(bus.offline_timeout(), 160)
        bus.last_rx = time.time() - 100
        self.assertTrue(bus.online())
        bus.last_rx = time.time() - 161
        self.assertFalse(bus.online())
        self.assertEqual(bus.link_diagnostics()["interval_source"], "observed")

    async def test_command_publish_has_id_and_ack_topic_routes(self):
        link = main.MqttLink(main.config)
        client = Mock()
        client.publish.return_value = SimpleNamespace(rc=0)
        link.client, link.connected = client, True
        self.assertTrue(link.publish_cmd(123, "led", 1))
        sent = json.loads(client.publish.call_args.args[1])
        self.assertEqual(sent, {"cmd_id":123,"cmd":"led","val":1})
        received = []
        link.on_ack = received.append
        body = {"cmd_id":123,"status":"executed","state":{"led":1}}
        link._on_message(None, None, SimpleNamespace(
            topic=link.topic_ack, payload=json.dumps(body).encode()))
        self.assertEqual(received, [body])

    async def test_command_ack_updates_confirmed_state(self):
        store = main.Store(':memory:')
        link = main.MqttLink(main.config)
        link.start = link.stop = Mock()
        with patch.multiple(main, store=store, mqtt_link=link, bus=main.Bus(10, 30),
                            forwarder=Mock(), start_sources=AsyncMock(return_value=[])), \
             patch.multiple(main.config, ALARM_ENABLED=False, MQTT_FORWARD=False):
            async with main.lifespan(main.app):
                with main.command_lock:
                    main.pending_commands[991] = {"cmd":"led","val":1,
                        "created":time.monotonic(),"status":"waiting_ack"}
                link.on_ack({"cmd_id":991,"status":"executed","cmd":"led",
                             "state":{"led":1,"interval":5}})
                self.assertEqual(main.state["led"], 1)
                self.assertEqual(main.state["interval"], 5)
                self.assertEqual(main.bus.report_interval, 5)
                self.assertFalse(main.pending_commands)
                self.assertEqual(main.command_results[-1]["status"], "executed")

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
            msg = SimpleNamespace(payload=json.dumps(body).encode(), topic=link.topic_up)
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
