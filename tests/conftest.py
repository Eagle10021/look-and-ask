"""Tests run against the single-device layout regardless of this laptop's config/config.yaml."""
import os
from pathlib import Path

os.environ["LOOKASK_CONFIG"] = str(Path(__file__).parent / "test-config.yaml")
