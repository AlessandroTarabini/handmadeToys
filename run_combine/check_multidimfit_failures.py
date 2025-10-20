#!/usr/bin/env python3
"""
Fast script to check for MultiDimFit failures by looking for missing root files
in output_YYYY folders. MultiDimFit has failed if either multidimfit.firstStep.root
or multidimfit.secondStep.root is missing.
"""

import os
import re
import argparse
from tqdm import tqdm

def extract_folder_number(folder_name):
    """
    Extract the YYY number from folder name pattern 'output_YYYY'
    Returns the YYY number as string, or None if pattern doesn't match
    """
    pattern = r'output_(\d+)$'
    match = re.match(pattern, folder_name)
    if match:
        return match.group(1)
    return None

def check_multidimfit_success(output_folder_path):
    """
    Check if MultiDimFit succeeded by looking for both required root files:
    - multidimfit.firstStep.root
    - multidimfit.secondStep.root
    
    Returns True if both files exist, False otherwise
    """
    first_step_file = os.path.join(output_folder_path, "multidimfit.firstStep.root")
    second_step_file = os.path.join(output_folder_path, "multidimfit.secondStep.root")
    toy_file = os.path.join(output_folder_path, "multidimfit.fitToy.root") # This is needed for testJon
    
    first_exists = os.path.isfile(first_step_file)
    second_exists = os.path.isfile(second_step_file)
    toy_exists = os.path.isfile(toy_file)
    
    return first_exists or second_exists or toy_exists

def main():
    parser = argparse.ArgumentParser(description='Check for MultiDimFit failures by looking for missing root files')
    parser.add_argument('--output-dir', 
                       default="/pnfs/psi.ch/cms/trivcat/store/user/atarabin/handmadeToys/combine_toys/output/",
                       help='Output directory to scan for MultiDimFit results (default: %(default)s)')
    parser.add_argument('--output-file', 
                       default="multidimfit_failed_folders.txt",
                       help='Output file to save failed folder numbers (default: %(default)s)')
    
    args = parser.parse_args()
    
    output_dir = args.output_dir
    output_file = args.output_file
    
    failed_folder_numbers = []
    
    print(f"Scanning output directory: {output_dir}")
    
    # Check if output directory exists
    if not os.path.exists(output_dir):
        print(f"Error: Output directory {output_dir} does not exist!")
        return
    
    # Get all subdirectories
    subdirs = [d for d in os.listdir(output_dir) 
               if os.path.isdir(os.path.join(output_dir, d))]
    
    print(f"Found {len(subdirs)} folders to check")
    
    for folder_name in tqdm(sorted(subdirs), desc="Processing folders"):
        folder_path = os.path.join(output_dir, folder_name)
        
        # Extract folder number (YYY)
        folder_number = extract_folder_number(folder_name)
        if folder_number is None:
            print(f"Warning: Folder {folder_name} doesn't match expected pattern 'output_YYYY'")
            continue
        
        # Check if MultiDimFit succeeded
        if not check_multidimfit_success(folder_path):
            failed_folder_numbers.append(folder_number)
            # print(f"MultiDimFit failed in {folder_name} (missing root files)")
    
    # Save results to text file
    with open(output_file, 'w') as f:
        for number in sorted(failed_folder_numbers, key=int):
            f.write(f"{number}\n")
    
    print(f"\nResults:")
    print(f"Found {len(failed_folder_numbers)} folders with MultiDimFit failed")
    print(f"Total folders checked: {len(subdirs)}")
    
    if len(subdirs) > 0:
        fraction = len(failed_folder_numbers) / len(subdirs)
        percentage = fraction * 100
        print(f"Fraction of folders with MultiDimFit failed: {fraction:.4f} ({percentage:.2f}%)")
    
    print(f"Folder numbers saved to: {output_file}")
    

if __name__ == "__main__":
    main()
