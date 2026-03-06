"""
normalize_transcript.py

Strips all the junk out of raw transcripts - timestamps, speaker labels, weird formatting.
Makes the text actually usable for parsing.
"""

import re
import sys


def normalize_transcript(text: str) -> str:
    """
    Clean up a messy transcript. Removes:
    - Timestamps like [00:01:23], 1:23 PM, etc.
    - Speaker labels like "John:", "Agent:", "Speaker 1:"
    - Random transcript artifacts like [laughter], (background noise)
    - Collapses multiple spaces/newlines into single spaces
    """
    # Kill timestamps in various formats
    # [00:01:23], 00:01:23, 1:23 PM, etc.
    text = re.sub(r'\[?\d{1,2}:\d{2}:\d{2}\]?', '', text)
    text = re.sub(r'\[?\d{1,2}:\d{2}\]?', '', text)
    text = re.sub(r'\d{1,2}:\d{2}\s*(?:AM|PM|am|pm)', '', text)
    
    # Remove speaker labels - "Agent:", "Customer:", "Speaker 1:", etc.
    text = re.sub(r'^\s*(?:Speaker\s+\d+|Agent|Customer|Client|Rep|Sales|Clara|John|Jane|[A-Z][a-z]+)\s*:\s*', 
                  '', text, flags=re.MULTILINE)
    
    # Clean up transcript markers like [laughter], (pause), etc.
    text = re.sub(r'\[.*?\]', '', text)
    text = re.sub(r'\(.*?\)', '', text)
    
    # Squash multiple spaces/newlines down to single spaces
    text = re.sub(r'\s+', ' ', text)
    
    # Trim leading/trailing whitespace
    text = text.strip()
    
    return text


def normalize_transcript_file(input_path: str, output_path: str = None) -> str:
    """
    Read a transcript file, clean it up, optionally save to output file.
    Returns the cleaned text.
    """
    with open(input_path, 'r', encoding='utf-8') as f:
        text = f.read()
    
    normalized = normalize_transcript(text)
    
    if output_path:
        with open(output_path, 'w', encoding='utf-8') as f:
            f.write(normalized)
    
    return normalized


if __name__ == '__main__':
    if len(sys.argv) < 2:
        print("Usage: python normalize_transcript.py <input_file> [output_file]")
        sys.exit(1)
    
    input_file = sys.argv[1]
    output_file = sys.argv[2] if len(sys.argv) > 2 else None
    
    result = normalize_transcript_file(input_file, output_file)
    
    if not output_file:
        print(result)
    else:
        print(f"Done. Clean transcript saved to: {output_file}")
