"""
Base Agent
Every agent inherits from this class, so all agents share:
  - a name and a role
  - an activity log (shown live on the dashboard later)
"""

from datetime import datetime


class BaseAgent:
    name = "Base Agent"
    role = "Generic agent"

    def __init__(self):
        self.activity_log = []

    def log(self, message):
        """Record what the agent is doing, with a timestamp."""
        entry = f"[{datetime.now():%H:%M:%S}] {self.name}: {message}"
        self.activity_log.append(entry)
        print(entry)

    def run(self, *args, **kwargs):
        raise NotImplementedError("Each agent must implement run()")