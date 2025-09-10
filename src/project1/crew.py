"""
SECCrew - Orchestrates the Form 4 data retrieval process for the last 7 days excluding today.
"""
import os
import yaml
import logging
from .tools.custom_tool import fetch_form4_last_7_days

logger = logging.getLogger(__name__)

HERE = os.path.dirname(__file__)
CONFIG_DIR = os.path.join(HERE, "config")

class SECCrew:
    def __init__(self, config_dir: str = None):
        self.config_dir = config_dir or CONFIG_DIR
        agents_path = os.path.join(self.config_dir, "agents.yaml")
        tasks_path = os.path.join(self.config_dir, "tasks.yaml")
        self.agents = {}
        self.tasks = {}
        if os.path.exists(agents_path):
            with open(agents_path, "r", encoding="utf-8") as f:
                self.agents = yaml.safe_load(f) or {}
        if os.path.exists(tasks_path):
            with open(tasks_path, "r", encoding="utf-8") as f:
                self.tasks = yaml.safe_load(f) or {}

    def run(self):
        logger.info("Starting retrieval of Form 4 filings for last 7 days (excluding today)...")
        return fetch_form4_last_7_days()