"""Tests for package setup behavior."""
import os
import runpy
import subprocess
import sys
import tempfile
import types
import unittest
from unittest.mock import patch

import setuptools


class SetupTests(unittest.TestCase):
    def test_setup_does_not_sync_scripts_or_compile(self):
        calls = []
        shell_commands = []
        retriever = types.ModuleType("retriever")
        retriever.__path__ = []
        retriever_lib = types.ModuleType("retriever.lib")
        retriever_lib.__path__ = []
        compile_module = types.ModuleType("retriever.compile")
        compile_module.compile = lambda: calls.append("compile")
        repository_module = types.ModuleType("retriever.lib.repository")
        repository_module.check_for_updates = lambda: calls.append("update")
        defaults_module = types.ModuleType("retriever.lib.defaults")

        modules = {
            "retriever": retriever,
            "retriever.lib": retriever_lib,
            "retriever.compile": compile_module,
            "retriever.lib.repository": repository_module,
            "retriever.lib.defaults": defaults_module,
        }
        setup_path = os.path.join(os.path.dirname(__file__), "..", "setup.py")
        real_exists = os.path.exists

        with tempfile.TemporaryDirectory() as home:
            defaults_module.HOME_DIR = home

            def path_exists(path):
                if path in (".git/hooks", "~/.retriever/scripts"):
                    return True
                return real_exists(path)

            with patch.dict(sys.modules, modules), \
                    patch.object(setuptools, "setup", lambda **kwargs: None), \
                    patch.object(subprocess, "call", lambda *args, **kwargs: 0), \
                    patch.object(os, "system",
                                 lambda command, *args, **kwargs:
                                 shell_commands.append(command) or 0), \
                    patch.object(os.path, "exists", path_exists), \
                    patch.object(sys, "argv", ["setup.py"]), \
                    patch.dict(os.environ, {"HOME": home}):
                runpy.run_path(setup_path, run_name="__main__")

        self.assertEqual(calls, [])
        self.assertFalse(any(command.startswith("rm -r ") for command in shell_commands))
