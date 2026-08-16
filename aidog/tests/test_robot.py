#!/usr/bin/env python3
# -*- coding: utf-8 -*-
import json
import os
import sys
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from robot import COMMANDS, WaveGo, encode_command, resolve_command  # noqa: E402


class EncodeTests(unittest.TestCase):
    def test_official_json_shape(self):
        raw = encode_command("move", 1)
        self.assertEqual(json.loads(raw.decode("utf-8")), {"var": "move", "val": 1})

    def test_move_values_match_wiki(self):
        self.assertEqual(resolve_command("forward"), ("move", 1))
        self.assertEqual(resolve_command("left"), ("move", 2))
        self.assertEqual(resolve_command("stop_fb"), ("move", 3))
        self.assertEqual(resolve_command("right"), ("move", 4))
        self.assertEqual(resolve_command("backward"), ("move", 5))
        self.assertEqual(resolve_command("stop_lr"), ("move", 6))

    def test_func_modes(self):
        self.assertEqual(resolve_command("steady"), ("funcMode", 1))
        self.assertEqual(resolve_command("stay_low"), ("funcMode", 2))
        self.assertEqual(resolve_command("handshake"), ("funcMode", 3))
        self.assertEqual(resolve_command("jump"), ("funcMode", 4))
        self.assertEqual(resolve_command("action_a"), ("funcMode", 5))
        self.assertEqual(resolve_command("init_pos"), ("funcMode", 8))

    def test_all_commands_have_pairs(self):
        for name, pair in COMMANDS.items():
            if name == "stop":
                continue
            self.assertEqual(len(pair), 2, name)


class MockRobotTests(unittest.TestCase):
    def setUp(self):
        self.dog = WaveGo(mock=True)

    def tearDown(self):
        self.dog.close()

    def test_forward_and_stop(self):
        result = self.dog.command("forward")
        self.assertTrue(result["ok"])
        self.assertEqual(result["sent"], {"var": "move", "val": 1})
        stopped = self.dog.command("stop")
        self.assertTrue(stopped["ok"])
        self.assertEqual(stopped["sent"][0], {"var": "move", "val": 3})
        self.assertEqual(stopped["sent"][1], {"var": "move", "val": 6})

    def test_unknown_command(self):
        result = self.dog.command("fly")
        self.assertFalse(result["ok"])

    def test_light_and_buzzer(self):
        self.assertTrue(self.dog.light("cyber")["ok"])
        self.assertEqual(self.dog.last_command, {"var": "light", "val": 7})
        self.assertTrue(self.dog.buzzer(True)["ok"])
        self.assertEqual(self.dog.last_command, {"var": "buzzer", "val": 1})

    def test_walk(self):
        result = self.dog.walk(0.2)
        self.assertTrue(result["ok"])
        self.assertEqual(result["seconds"], 0.2)

    def test_status_mock(self):
        status = self.dog.status()
        self.assertTrue(status["mock"])
        self.assertFalse(status["connected"])


if __name__ == "__main__":
    unittest.main()
