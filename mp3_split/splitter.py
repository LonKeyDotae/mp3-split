"""Memory-efficient MP3 splitting functionality using FFmpeg."""

import os
import pathlib
import subprocess
import time
from typing import List, Generator, Optional
from tqdm import tqdm


def get_mp3_duration(mp3_path: pathlib.Path) -> float:
    """
    Get the duration of an MP3 file in seconds using FFmpeg.
    
    Args:
        mp3_path: Path to the MP3 file
        
    Returns:
        Duration in seconds
    """
    try:
        cmd = [
            'ffprobe', '-v', 'quiet', '-show_entries', 'format=duration',
            '-of', 'default=noprint_wrappers=1:nokey=1', str(mp3_path)
        ]
        result = subprocess.run(cmd, capture_output=True, text=True, timeout=30)
        if result.returncode == 0:
            return float(result.stdout.strip())
        else:
            print(f"Warning: Could not get duration for {mp3_path.name}")
            return 0.0
    except (subprocess.TimeoutExpired, ValueError, FileNotFoundError) as e:
        print(f"Warning: Error getting duration for {mp3_path.name}: {e}")
        return 0.0


def find_mp3_files(directory: str) -> Generator[pathlib.Path, None, None]:
    """
    Recursively find all MP3 files in the given directory and subdirectories.
    
    Args:
        directory: The root directory to search for MP3 files
        
    Yields:
        pathlib.Path objects for each MP3 file found
    """
    dir_path = pathlib.Path(directory)
    if not dir_path.exists():
        raise FileNotFoundError(f"Directory not found: {directory}")
    
    if not dir_path.is_dir():
        raise NotADirectoryError(f"Path is not a directory: {directory}")
    
    for mp3_file in dir_path.rglob("*.mp3"):
        yield mp3_file


def split_mp3_file_ffmpeg(
    mp3_path: pathlib.Path, 
    chunk_duration_minutes: int = 5,
    output_dir: pathlib.Path | None = None
) -> List[pathlib.Path]:
    """
    Split an MP3 file into chunks using FFmpeg (FAST version).
    
    Args:
        mp3_path: Path to the MP3 file to split
        chunk_duration_minutes: Duration of each chunk in minutes
        output_dir: Directory to save split files (defaults to same as input)
        
    Returns:
        List of paths to the created chunk files
    """
    if output_dir is None:
        output_dir = mp3_path.parent
    
    # Ensure output directory exists
    output_dir.mkdir(parents=True, exist_ok=True)
    
    try:
        chunk_duration_seconds = chunk_duration_minutes * 60
        base_name = mp3_path.stem
        
        # Fast duration check - skip if file is too small
        file_size_mb = mp3_path.stat().st_size / (1024 * 1024)
        if file_size_mb < 2:  # Skip files smaller than 2MB
            print(f"Skipping {mp3_path.name} - too small ({file_size_mb:.1f}MB)")
            return []
        
        print(f"Splitting {mp3_path.name} ({file_size_mb:.1f}MB)...")
        
        chunk_files = []
        chunk_num = 0
        
        # Use a single FFmpeg command to split all chunks at once - MUCH FASTER
        output_pattern = str(output_dir / f"{base_name}_part%03d.mp3")
        
        cmd = [
            'ffmpeg', '-y',  # Overwrite output files
            '-i', str(mp3_path),  # Input file
            '-f', 'segment',  # Use segment muxer
            '-segment_time', str(chunk_duration_seconds),  # Segment duration
            '-c', 'copy',  # Copy codec (no re-encoding)
            '-map', '0',  # Map all streams
            output_pattern
        ]
        
        try:
            print(f"  Running FFmpeg...")
            start_time = time.time()
            
            result = subprocess.run(
                cmd, 
                capture_output=True, 
                text=True, 
                timeout=600  # 10 minute timeout total
            )
            
            elapsed = time.time() - start_time
            print(f"  FFmpeg completed in {elapsed:.1f}s")
            
            if result.returncode == 0:
                # Count the created files
                for i in range(1, 1000):  # Reasonable upper limit
                    chunk_file = output_dir / f"{base_name}_part{i:03d}.mp3"
                    if chunk_file.exists():
                        chunk_files.append(chunk_file)
                        chunk_num = i
                    else:
                        break
                
                print(f"  ✓ Created {len(chunk_files)} chunk(s)")
            else:
                print(f"  ✗ FFmpeg error: {result.stderr}")
                
        except subprocess.TimeoutExpired:
            print(f"  ✗ Timeout processing {mp3_path.name}")
        except Exception as e:
            print(f"  ✗ Unexpected error: {e}")
        
        return chunk_files
        
    except Exception as e:
        print(f"Error processing {mp3_path.name}: {str(e)}")
        return []


def split_all_mp3s(
    directory: str, 
    chunk_duration_minutes: int = 5,
    output_subdir: str = "split"
) -> None:
    """
    Find and split all MP3 files in the given directory and subdirectories.
    
    Args:
        directory: Root directory to search for MP3 files
        chunk_duration_minutes: Duration of each chunk in minutes
        output_subdir: Name of subdirectory to save split files
    """
    print(f"Searching for MP3 files in: {directory}")
    print(f"Chunk duration: {chunk_duration_minutes} minutes")
    print("-" * 50)
    
    # Check if FFmpeg is available
    try:
        subprocess.run(['ffmpeg', '-version'], capture_output=True, check=True)
    except (subprocess.CalledProcessError, FileNotFoundError):
        print("ERROR: FFmpeg is not installed or not in PATH!")
        print("Please install FFmpeg:")
        print("  macOS: brew install ffmpeg")
        print("  Ubuntu/Debian: sudo apt install ffmpeg")
        print("  Windows: Download from https://ffmpeg.org/download.html")
        return
    
    mp3_files = list(find_mp3_files(directory))
    
    if not mp3_files:
        print("No MP3 files found.")
        return
    
    print(f"Found {len(mp3_files)} MP3 file(s)")
    print()
    
    start_time = time.time()
    total_chunks_created = 0
    failed_files = []
    
    # Create overall progress bar
    with tqdm(total=len(mp3_files), desc="Processing files", unit="file") as file_pbar:
        for mp3_path in mp3_files:
            print(f"\nProcessing: {mp3_path.relative_to(directory)}")
            
            # Create output directory in the same folder as the input file
            output_dir = mp3_path.parent / output_subdir
            
            chunks = split_mp3_file_ffmpeg(mp3_path, chunk_duration_minutes, output_dir)
            
            if chunks:
                total_chunks_created += len(chunks)
                print(f"  ✓ Split into {len(chunks)} chunk(s)")
            else:
                failed_files.append(mp3_path.name)
                print(f"  ✗ Failed to split")
            
            file_pbar.update(1)
    
    end_time = time.time()
    total_time = end_time - start_time
    
    print("\n" + "=" * 50)
    print("PROCESSING COMPLETE")
    print("=" * 50)
    print(f"Total time: {total_time:.1f} seconds")
    print(f"Files processed: {len(mp3_files) - len(failed_files)}/{len(mp3_files)}")
    print(f"Chunks created: {total_chunks_created}")
    
    if failed_files:
        print(f"Failed files: {len(failed_files)}")
        for filename in failed_files:
            print(f"  - {filename}")
    
    if total_chunks_created > 0:
        avg_time_per_chunk = total_time / total_chunks_created if total_chunks_created > 0 else 0
        print(f"Average time per chunk: {avg_time_per_chunk:.1f} seconds")
