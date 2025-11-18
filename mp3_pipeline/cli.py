"""Command-line interface for MP3 splitting."""

import click
from .splitter import split_all_mp3s


@click.command()
@click.argument(
    "directory", 
    type=click.Path(exists=True, file_okay=False, dir_okay=True, path_type=str)
)
@click.option(
    "--duration", "-d",
    default=5,
    type=int,
    help="Duration of each chunk in minutes (default: 5)"
)
@click.option(
    "--output", "-o",
    default="split",
    type=str,
    help="Name of subdirectory to save split files (default: 'split')"
)
@click.option(
    "--verbose", "-v",
    is_flag=True,
    help="Enable verbose output"
)
def main(directory: str, duration: int, output: str, verbose: bool) -> None:
    """
    Split all MP3 files in DIRECTORY and its subdirectories into chunks.
    
    This tool recursively searches for MP3 files and splits them into
    smaller chunks of the specified duration. Split files are saved
    in subdirectories named after the original file's location.
    
    Examples:
    
        mp3-split /path/to/music
        
        mp3-split /path/to/music --duration 10 --output chunks
        
        mp3-split . -d 3 -o split_files -v
    """
    try:
        if verbose:
            click.echo(f"Starting MP3 split process...")
            click.echo(f"Directory: {directory}")
            click.echo(f"Chunk duration: {duration} minutes")
            click.echo(f"Output subdirectory: {output}")
            click.echo()
        
        split_all_mp3s(directory, duration, output)
        
        if verbose:
            click.echo("Process completed successfully!")
            
    except FileNotFoundError as e:
        click.echo(f"Error: {e}", err=True)
        raise click.Abort()
    except NotADirectoryError as e:
        click.echo(f"Error: {e}", err=True)
        raise click.Abort()
    except Exception as e:
        click.echo(f"Unexpected error: {e}", err=True)
        raise click.Abort()


if __name__ == "__main__":
    main()
