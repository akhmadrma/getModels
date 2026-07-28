"""OpenCode configuration management with safe read/write operations."""

import json
import shutil
from datetime import datetime
from pathlib import Path
from typing import Any


class OpenCodeConfig:
    """Manages OpenCode configuration file with backup and safety features."""

    def __init__(self, config_path: Path | None = None):
        """Initialize with optional custom config path.
        
        Args:
            config_path: Path to opencode.json. Defaults to ~/.config/opencode/opencode.json
        """
        self.config_path = config_path or Path.home() / ".config" / "opencode" / "opencode.json"
        self._original_data: dict[str, Any] | None = None

    def load(self) -> dict[str, Any]:
        """Load the OpenCode configuration file.
        
        Returns:
            Parsed JSON configuration as a dictionary.
            
        Raises:
            FileNotFoundError: If config file doesn't exist.
            json.JSONDecodeError: If config file is invalid JSON.
        """
        if not self.config_path.exists():
            raise FileNotFoundError(f"OpenCode config not found at {self.config_path}")
        
        with open(self.config_path, "r", encoding="utf-8") as f:
            self._original_data = json.load(f)
        
        return self._original_data

    def get_providers(self) -> list[str]:
        """Get list of provider names from config.
        
        Returns:
            List of provider names.
        """
        if self._original_data is None:
            self.load()
        
        providers = self._original_data.get("provider", {})
        return list(providers.keys())

    def get_provider_models(self, provider_name: str) -> dict[str, Any]:
        """Get models for a specific provider.
        
        Args:
            provider_name: Name of the provider.
            
        Returns:
            Dictionary of model_id -> model_config.
            
        Raises:
            KeyError: If provider doesn't exist.
        """
        if self._original_data is None:
            self.load()
        
        providers = self._original_data.get("provider", {})
        if provider_name not in providers:
            raise KeyError(f"Provider '{provider_name}' not found in config")
        
        return providers[provider_name].get("models", {})

    def update_provider_models(
        self,
        provider_name: str,
        models: dict[str, Any],
        backup: bool = True,
        dry_run: bool = False,
    ) -> Path | None:
        """Update models for a specific provider.
        
        Args:
            provider_name: Name of the provider to update.
            models: New models dictionary (model_id -> model_config).
            backup: Whether to create a backup before writing.
            dry_run: If True, don't actually write changes.
            
        Returns:
            Path to backup file if created, None otherwise.
            
        Raises:
            KeyError: If provider doesn't exist.
        """
        if self._original_data is None:
            self.load()
        
        providers = self._original_data.get("provider", {})
        if provider_name not in providers:
            raise KeyError(f"Provider '{provider_name}' not found in config")
        
        # Update only the models section
        providers[provider_name]["models"] = models
        
        if dry_run:
            return None
        
        backup_path = None
        if backup:
            backup_path = self._create_backup()
        
        self._write_config()
        
        return backup_path

    def _create_backup(self) -> Path:
        """Create a timestamped backup of the config file.
        
        Returns:
            Path to the backup file.
        """
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        backup_path = self.config_path.with_suffix(f".backup_{timestamp}.json")
        shutil.copy2(self.config_path, backup_path)
        return backup_path

    def _write_config(self) -> None:
        """Write the current config data to disk."""
        with open(self.config_path, "w", encoding="utf-8") as f:
            json.dump(self._original_data, f, indent=2, ensure_ascii=False)
            f.write("\n")

    def get_diff(self, provider_name: str, new_models: dict[str, Any]) -> str:
        """Generate a human-readable diff of model changes.
        
        Args:
            provider_name: Name of the provider.
            new_models: New models to compare against.
            
        Returns:
            Formatted diff string.
        """
        if self._original_data is None:
            self.load()
        
        old_models = self.get_provider_models(provider_name)
        
        old_ids = set(old_models.keys())
        new_ids = set(new_models.keys())
        
        added = new_ids - old_ids
        removed = old_ids - new_ids
        unchanged = old_ids & new_ids
        
        lines = [
            f"Provider: {provider_name}",
            f"Old model count: {len(old_models)}",
            f"New model count: {len(new_models)}",
            "",
        ]
        
        if added:
            lines.append(f"Added ({len(added)}):")
            for model_id in sorted(added):
                lines.append(f"  + {model_id}")
            lines.append("")
        
        if removed:
            lines.append(f"Removed ({len(removed)}):")
            for model_id in sorted(removed):
                lines.append(f"  - {model_id}")
            lines.append("")
        
        if unchanged:
            lines.append(f"Unchanged ({len(unchanged)}):")
            for model_id in sorted(unchanged):
                lines.append(f"  = {model_id}")
        
        return "\n".join(lines)
