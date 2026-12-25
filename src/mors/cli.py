from __future__ import annotations

import click


@click.group()
def cli():
    pass

@click.group()
def download():
    """Download data"""
    pass

@click.command()
def spada():
    """Download Spada evolution tracks."""
    from .data import DownloadEvolutionTracks
    DownloadEvolutionTracks("Spada")

@click.command()
def baraffe():
    """Download Baraffe evolution tracks."""
    from .data import DownloadEvolutionTracks
    DownloadEvolutionTracks("Baraffe")

@click.command()
@click.option('--feh', default=0.0, show_default=True, help='[Fe/H] of the star, -4 to 1.')
@click.option('--alpha', default=0.0, show_default=True, help='[alpha/M], -0.2 to 1.2.')
@click.option('--force', is_flag=True, help='Fetch the spectra again.')
def phoenix(feh, alpha, force):
    """Download the PHOENIX spectra nearest to a composition."""
    from .data import DownloadPhoenix
    from .phoenix import phoenix_to_grid
    click.echo(DownloadPhoenix(*phoenix_to_grid(feh, alpha), force=force))

@click.command()
def all():
    """Download all evolution tracks."""
    from .data import DownloadEvolutionTracks
    DownloadEvolutionTracks()

@click.command()
def env():
    """Show environment variables and locations"""
    from mors.data import FWL_DATA_DIR

    click.echo(f'FWL_DATA location: {FWL_DATA_DIR}')

cli.add_command(download)
download.add_command(spada)
download.add_command(baraffe)
download.add_command(phoenix)
download.add_command(all)
cli.add_command(env)

if __name__ == '__main__':
    cli()
