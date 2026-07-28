from pathlib import Path
from typing import Annotated

import typer

from .config import OpenCodeConfig
from .models import ModelFetcher, ModelFetchError


app = typer.Typer(
    no_args_is_help=True,
    help="Sync OpenCode provider models from OpenAI-compatible endpoints.",
)


@app.callback()
def main() -> None:
    """OpenCode model synchronization tool."""


@app.command()
def sync(
    provider: Annotated[
        str,
        typer.Option("--provider", "-p", help="Provider name to update (interactive if omitted)"),
    ] = "",
    endpoint: Annotated[
        str,
        typer.Option("--endpoint", "-e", help="Full URL to models endpoint"),
    ] = "",
    api_key: Annotated[
        str,
        typer.Option("--api-key", "-k", help="API key (prompted if omitted)"),
    ] = "",
    config_path: Annotated[
        Path,
        typer.Option("--config", "-c", help="Path to opencode.json"),
    ] = None,
    dry_run: Annotated[
        bool,
        typer.Option("--dry-run", help="Show changes without writing"),
    ] = False,
    yes: Annotated[
        bool,
        typer.Option("--yes", "-y", help="Skip confirmation prompt"),
    ] = False,
    no_backup: Annotated[
        bool,
        typer.Option("--no-backup", help="Skip creating backup file"),
    ] = False,
) -> None:
    """Sync models for a provider from an OpenAI-compatible endpoint."""
    try:
        config = OpenCodeConfig(config_path)
        config.load()
        
        providers = config.get_providers()
        if not providers:
            typer.echo("Error: No providers found in config", err=True)
            raise typer.Exit(1)
        
        if not provider:
            typer.echo("Available providers:")
            for i, p in enumerate(providers, 1):
                typer.echo(f"  {i}. {p}")
            
            choice = typer.prompt("Select provider number", type=int)
            if choice < 1 or choice > len(providers):
                typer.echo("Error: Invalid selection", err=True)
                raise typer.Exit(1)
            provider = providers[choice - 1]
        elif provider not in providers:
            typer.echo(f"Error: Provider '{provider}' not found", err=True)
            raise typer.Exit(1)
        
        if not endpoint:
            endpoint = typer.prompt("Enter models endpoint URL")
        
        if not api_key:
            api_key = typer.prompt("Enter API key", hide_input=False)
        
        typer.echo(f"\nFetching models from {endpoint}...")
        fetcher = ModelFetcher(endpoint, api_key)
        
        try:
            raw_models = fetcher.fetch_models()
        except ModelFetchError as e:
            typer.echo(f"Error fetching models: {e}", err=True)
            raise typer.Exit(1)
        
        if not raw_models:
            typer.echo("Error: No models returned from endpoint", err=True)
            raise typer.Exit(1)
        
        new_models = fetcher.transform_to_opencode_format(raw_models)
        
        typer.echo(f"Fetched {len(new_models)} models\n")
        
        diff = config.get_diff(provider, new_models)
        typer.echo(diff)
        typer.echo()
        
        if dry_run:
            typer.echo("Dry run: no changes written")
            return
        
        if not yes:
            if not typer.confirm("Apply these changes?"):
                typer.echo("Aborted")
                raise typer.Exit(0)
        
        backup_path = config.update_provider_models(
            provider,
            new_models,
            backup=not no_backup,
        )
        
        typer.echo(f"✓ Updated {len(new_models)} models for provider '{provider}'")
        if backup_path:
            typer.echo(f"✓ Backup created: {backup_path}")
        
    except FileNotFoundError as e:
        typer.echo(f"Error: {e}", err=True)
        raise typer.Exit(1)
    except KeyError as e:
        typer.echo(f"Error: {e}", err=True)
        raise typer.Exit(1)
    except Exception as e:
        typer.echo(f"Unexpected error: {e}", err=True)
        raise typer.Exit(1)


@app.command()
def list_providers(
    config_path: Annotated[
        Path,
        typer.Option("--config", "-c", help="Path to opencode.json"),
    ] = None,
) -> None:
    """List all providers in the OpenCode config."""
    try:
        config = OpenCodeConfig(config_path)
        config.load()
        
        providers = config.get_providers()
        if not providers:
            typer.echo("No providers found")
            return
        
        typer.echo("Providers:")
        for provider in providers:
            models = config.get_provider_models(provider)
            typer.echo(f"  {provider} ({len(models)} models)")
        
    except FileNotFoundError as e:
        typer.echo(f"Error: {e}", err=True)
        raise typer.Exit(1)


if __name__ == "__main__":
    app()
