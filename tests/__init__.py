"""Tests for the kit. No bytecode is written, so nothing with local paths lands in the plugin."""
import sys

sys.dont_write_bytecode = True
