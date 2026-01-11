"""Configuration loader for YAML-based settings."""

import yaml
from pathlib import Path


class Config:
    """Simple YAML configuration loader."""

    def __init__(self, config_path: str, credentials_path: str = None):
        """
        Load configuration from YAML files.

        Args:
            config_path: Path to main config.yaml
            credentials_path: Optional path to hue_credentials.yaml
        """
        self.config_path = Path(config_path)
        self.credentials_path = Path(credentials_path) if credentials_path else None

        # Load main config
        with open(self.config_path) as f:
            self._config = yaml.safe_load(f)

        # Load credentials if provided
        if self.credentials_path and self.credentials_path.exists():
            with open(self.credentials_path) as f:
                creds = yaml.safe_load(f)
                # Merge credentials into config
                self._config['hue'].update(creds)

    def get(self, key: str, default=None):
        """
        Get config value using dot notation.

        Example:
            config.get('tracking.hand.active_hand')  # Returns 'primary'
            config.get('camera')  # Returns entire camera dict
        """
        keys = key.split('.')
        value = self._config

        for k in keys:
            if isinstance(value, dict) and k in value:
                value = value[k]
            else:
                return default

        return value

    def __getitem__(self, key: str):
        """Allow dict-style access: config['camera']"""
        return self.get(key)
