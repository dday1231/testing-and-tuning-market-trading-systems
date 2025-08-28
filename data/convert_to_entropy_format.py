#!/usr/bin/env python3
"""
Convert CSV market data to the format expected by ENTROPY.CPP

Expected output format: YYYYMMDD open high low close
Input CSV format: ts_event,rtype,publisher_id,instrument_id,open,high,low,close,volume,symbol
"""

import csv
import sys
from datetime import datetime
import os

def convert_csv_to_entropy_format(input_file, output_file):
    """
    Convert CSV market data to entropy program format
    
    Args:
        input_file (str): Path to input CSV file
        output_file (str): Path to output text file
    """
    
    try:
        with open(input_file, 'r') as infile, open(output_file, 'w') as outfile:
            csv_reader = csv.DictReader(infile)
            
            row_count = 0
            for row in csv_reader:
                # Parse the timestamp to get the date
                timestamp_str = row['ts_event']
                # Remove the 'Z' at the end and parse
                timestamp_str = timestamp_str.rstrip('Z')
                dt = datetime.fromisoformat(timestamp_str.replace('T', ' '))
                
                # Format date as YYYYMMDD
                date_str = dt.strftime('%Y%m%d')
                
                # Get OHLC values
                open_price = float(row['open'])
                high_price = float(row['high'])
                low_price = float(row['low'])
                close_price = float(row['close'])
                
                # Write in entropy format: YYYYMMDD open high low close
                outfile.write(f"{date_str} {open_price:.6f} {high_price:.6f} {low_price:.6f} {close_price:.6f}\n")
                row_count += 1
            
        print(f"Successfully converted {row_count} rows from {input_file} to {output_file}")
        return True
        
    except FileNotFoundError:
        print(f"Error: Could not find input file {input_file}")
        return False
    except Exception as e:
        print(f"Error converting file: {e}")
        return False

def main():
    # Default file paths
    script_dir = os.path.dirname(os.path.abspath(__file__))
    default_input = os.path.join(script_dir, "nq-20170521-20231203-ohlcv-1d.csv")
    default_output = os.path.join(script_dir, "nq_entropy_format.txt")
    
    # Allow command line arguments
    if len(sys.argv) == 1:
        # Use defaults
        input_file = default_input
        output_file = default_output
    elif len(sys.argv) == 3:
        # Use provided arguments
        input_file = sys.argv[1]
        output_file = sys.argv[2]
    else:
        print("Usage:")
        print(f"  {sys.argv[0]}                           # Use default files")
        print(f"  {sys.argv[0]} <input.csv> <output.txt>  # Specify files")
        print()
        print("Default input file: nq-20170521-20231203-ohlcv-1d.csv")
        print("Default output file: nq_entropy_format.txt")
        sys.exit(1)
    
    # Check if input file exists
    if not os.path.exists(input_file):
        print(f"Error: Input file {input_file} does not exist")
        sys.exit(1)
    
    print(f"Converting {input_file} to {output_file}...")
    
    if convert_csv_to_entropy_format(input_file, output_file):
        print(f"\nTo test with the entropy program, use:")
        print(f"cd ../ENTROPY && ./entropy 20 20 0 {os.path.abspath(output_file)}")
    else:
        sys.exit(1)

if __name__ == "__main__":
    main()
