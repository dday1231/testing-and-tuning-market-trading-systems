#!/usr/bin/env python3
"""
Simple nbins sweep analysis for entropy program - no external dependencies.

This script runs the entropy program with different nbins values and analyzes
the results to help identify optimal bin selection.
"""

import subprocess
import re
import os
import sys
import math
from pathlib import Path

def run_entropy_program(lookback, nbins, version, data_file):
    """
    Run the entropy program and extract the entropy values.
    
    Returns:
        dict: Dictionary with entropy values for each indicator, or None if failed
    """
    entropy_exe = "../ENTROPY/entropy"
    
    try:
        # Run the entropy program and send a newline to handle "Press Enter to exit"
        result = subprocess.run([
            entropy_exe, str(lookback), str(nbins), str(version), data_file
        ], input="\n", capture_output=True, text=True, timeout=10)
        
        if result.returncode != 0:
            print(f"Error running entropy with nbins={nbins}: {result.stderr}")
            return None
        
        # Parse the output to extract entropy values
        output = result.stdout
        
        # Extract entropy values using regex
        entropy_values = {}
        
        # Look for patterns like "relative entropy=0.754"
        patterns = {
            'trend': r'Trend.*?relative entropy=([\d.]+)',
            'volatility': r'Volatility.*?relative entropy=([\d.]+)', 
            'expansion': r'Expansion.*?relative entropy=([\d.]+)',
            'raw_jump': r'RawJump.*?relative entropy=([\d.]+)',
            'cleaned_jump': r'CleanedJump.*?relative entropy=([\d.]+)'
        }
        
        for indicator, pattern in patterns.items():
            match = re.search(pattern, output)
            if match:
                entropy_values[indicator] = float(match.group(1))
            else:
                print(f"Warning: Could not extract {indicator} entropy for nbins={nbins}")
                return None
        
        return entropy_values
        
    except subprocess.TimeoutExpired:
        print(f"Timeout running entropy with nbins={nbins}")
        return None
    except Exception as e:
        print(f"Error running entropy with nbins={nbins}: {e}")
        return None

def calculate_statistics(values):
    """Calculate basic statistics without numpy."""
    n = len(values)
    if n == 0:
        return {'mean': 0, 'std': 0, 'min': 0, 'max': 0}
    
    mean = sum(values) / n
    variance = sum((x - mean) ** 2 for x in values) / max(1, n - 1)
    std = math.sqrt(variance)
    
    return {
        'mean': mean,
        'std': std,
        'min': min(values),
        'max': max(values)
    }

def find_stable_region(values, window_size=5):
    """Find the most stable region in the values."""
    if len(values) < window_size:
        return 0, len(values), float('inf')
    
    min_std = float('inf')
    best_start = 0
    best_end = window_size
    
    for i in range(len(values) - window_size + 1):
        window = values[i:i + window_size]
        stats = calculate_statistics(window)
        
        if stats['std'] < min_std:
            min_std = stats['std']
            best_start = i
            best_end = i + window_size
    
    return best_start, best_end, min_std

def analyze_indicator(indicator_name, nbins_list, entropy_values):
    """Analyze entropy stability for a single indicator."""
    print(f"\n{indicator_name.replace('_', ' ').title()}:")
    print("-" * 40)
    
    if len(entropy_values) < 5:
        print(f"  Insufficient data points ({len(entropy_values)}) for analysis")
        return None
    
    # Basic statistics
    stats = calculate_statistics(entropy_values)
    print(f"  Overall statistics:")
    print(f"    Mean: {stats['mean']:.4f}")
    print(f"    Std Dev: {stats['std']:.4f}")
    print(f"    Range: {stats['min']:.4f} - {stats['max']:.4f}")
    
    # Find stable region
    stable_start, stable_end, stable_std = find_stable_region(entropy_values)
    
    stable_start_nbins = nbins_list[stable_start]
    stable_end_nbins = nbins_list[stable_end - 1]
    recommended_nbins = nbins_list[(stable_start + stable_end - 1) // 2]
    
    print(f"  Most stable region:")
    print(f"    Nbins range: {stable_start_nbins} - {stable_end_nbins}")
    print(f"    Stability std: {stable_std:.4f}")
    print(f"    Recommended nbins: {recommended_nbins}")
    
    # Show some sample values around the recommendation
    print(f"  Sample values around recommendation:")
    for i, (nbins, entropy) in enumerate(zip(nbins_list, entropy_values)):
        if abs(nbins - recommended_nbins) <= 5:
            marker = " <-- RECOMMENDED" if nbins == recommended_nbins else ""
            print(f"    nbins={nbins:2d}: entropy={entropy:.4f}{marker}")
    
    return recommended_nbins

def create_simple_plot(results, output_file='entropy_analysis.txt'):
    """Create a simple text-based analysis since we can't use matplotlib."""
    indicators = ['trend', 'volatility', 'expansion', 'raw_jump', 'cleaned_jump']
    
    with open(output_file, 'w') as f:
        f.write("ENTROPY NBINS ANALYSIS RESULTS\n")
        f.write("=" * 50 + "\n\n")
        
        # Write header
        f.write("nbins\t")
        for indicator in indicators:
            f.write(f"{indicator}\t")
        f.write("\n")
        
        # Write data
        for nbins in sorted(results.keys()):
            f.write(f"{nbins}\t")
            for indicator in indicators:
                if indicator in results[nbins]:
                    f.write(f"{results[nbins][indicator]:.4f}\t")
                else:
                    f.write("N/A\t")
            f.write("\n")
        
        f.write("\n" + "=" * 50 + "\n")
        f.write("ANALYSIS:\n\n")
        
        # Analyze each indicator
        for indicator in indicators:
            entropy_values = []
            valid_nbins = []
            
            for nbins in sorted(results.keys()):
                if indicator in results[nbins]:
                    entropy_values.append(results[nbins][indicator])
                    valid_nbins.append(nbins)
            
            if len(entropy_values) >= 5:
                stats = calculate_statistics(entropy_values)
                stable_start, stable_end, stable_std = find_stable_region(entropy_values)
                
                f.write(f"{indicator.replace('_', ' ').title()}:\n")
                f.write(f"  Mean: {stats['mean']:.4f}, Std: {stats['std']:.4f}\n")
                f.write(f"  Stable region: nbins {valid_nbins[stable_start]} - {valid_nbins[stable_end-1]} (std: {stable_std:.4f})\n")
                f.write(f"  Recommended: {valid_nbins[(stable_start + stable_end - 1) // 2]}\n\n")

def main():
    # Configuration
    script_dir = Path(__file__).parent
    data_file = script_dir / "nq_entropy_format.txt"
    
    # Check if data file exists
    if not data_file.exists():
        print(f"Error: Data file {data_file} not found.")
        print("Please run convert_to_entropy_format.py first.")
        sys.exit(1)
    
    # Check if entropy executable exists
    entropy_exe = script_dir.parent / "ENTROPY" / "entropy"
    if not entropy_exe.exists():
        print(f"Error: Entropy executable {entropy_exe} not found.")
        print("Please compile ENTROPY.CPP first.")
        sys.exit(1)
    
    # Parameters
    lookback = 20
    version = 0  # Use raw statistics for this analysis
    
    print("ENTROPY NBINS SWEEP ANALYSIS")
    print("=" * 40)
    print(f"Data file: {data_file}")
    print(f"Lookback: {lookback}")
    print(f"Version: {version}")
    
    # Define nbins range
    # Based on our data: ~2015 indicator values
    # Rule of thumb: aim for 5-10 samples per bin on average
    # So max nbins around 200-400, but we'll be conservative
    
    nbins_range = (
        list(range(5, 21)) +                    # 5-20: small bins
        list(range(25, 51, 5)) +                # 25-50: moderate bins  
        list(range(60, 101, 10))                # 60-100: larger bins
    )
    
    print(f"Testing nbins range: {min(nbins_range)} to {max(nbins_range)} ({len(nbins_range)} values)")
    
    # Run the sweep
    results = {}
    
    print("\nRunning entropy calculations...")
    print("Progress: ", end="")
    
    for i, nbins in enumerate(nbins_range):
        if i % 5 == 0:
            print(f"\n{i+1:2d}/{len(nbins_range):2d}: ", end="")
        
        print(f"{nbins} ", end="", flush=True)
        
        entropy_values = run_entropy_program(lookback, nbins, version, str(data_file))
        
        if entropy_values:
            results[nbins] = entropy_values
    
    print(f"\n\nSuccessfully collected data for {len(results)} nbins values")
    
    if not results:
        print("No successful runs. Check that the entropy program is compiled and working.")
        sys.exit(1)
    
    # Analyze results
    print("\n" + "=" * 60)
    print("DETAILED ANALYSIS")
    print("=" * 60)
    
    indicators = ['trend', 'volatility', 'expansion', 'raw_jump', 'cleaned_jump']
    recommendations = {}
    
    for indicator in indicators:
        # Extract data for this indicator
        entropy_values = []
        valid_nbins = []
        
        for nbins in sorted(results.keys()):
            if indicator in results[nbins]:
                entropy_values.append(results[nbins][indicator])
                valid_nbins.append(nbins)
        
        recommended = analyze_indicator(indicator, valid_nbins, entropy_values)
        if recommended:
            recommendations[indicator] = recommended
    
    # Overall recommendation
    print("\n" + "=" * 60)
    print("SUMMARY AND RECOMMENDATIONS")
    print("=" * 60)
    
    if recommendations:
        rec_values = list(recommendations.values())
        overall_rec = int(sum(rec_values) / len(rec_values))  # Mean of recommendations
        
        print(f"\nIndividual recommendations:")
        for indicator, rec in recommendations.items():
            print(f"  {indicator.replace('_', ' ').title()}: {rec} bins")
        
        print(f"\nOverall recommendation: {overall_rec} bins")
        print(f"(Average of individual recommendations)")
        
        # Show command to run
        print(f"\nTo use the recommended nbins:")
        print(f"cd ../ENTROPY && ./entropy {lookback} {overall_rec} {version} {data_file.absolute()}")
    
    # Save detailed results
    create_simple_plot(results)
    print(f"\nDetailed analysis saved to: entropy_analysis.txt")
    
    # Quick stability check
    print(f"\nQuick stability check (coefficient of variation):")
    for indicator in indicators:
        entropy_values = []
        for nbins in sorted(results.keys()):
            if indicator in results[nbins]:
                entropy_values.append(results[nbins][indicator])
        
        if len(entropy_values) >= 5:
            stats = calculate_statistics(entropy_values)
            cv = stats['std'] / stats['mean'] if stats['mean'] > 0 else float('inf')
            stability_rating = "Very Stable" if cv < 0.05 else "Stable" if cv < 0.1 else "Somewhat Unstable" if cv < 0.2 else "Unstable"
            print(f"  {indicator.replace('_', ' ').title()}: CV={cv:.3f} ({stability_rating})")

if __name__ == "__main__":
    main()
