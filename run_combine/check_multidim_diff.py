#!/usr/bin/env python3
"""
Script to compare parameter values from higgsCombine.firstStep.MultiDimFit.mH125.root files
in two different folders. Checks for multidimfit.firstStep.root files and compares
parameter values from the limit TTree.
"""

import os
import re
import argparse
from tqdm import tqdm
import ROOT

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

def check_multidimfit_firststep_exists(output_folder_path):
    """
    Check if multidimfit.firstStep.root file exists in the output folder.
    Returns True if file exists, False otherwise
    """
    first_step_file = os.path.join(output_folder_path, "multidimfit.firstStep.root")
    return os.path.isfile(first_step_file)

def read_parameter_from_root_file(root_file_path, parameter_name="r"):
    """
    Read parameter value from higgsCombine.firstStep.MultiDimFit.mH125.root file.
    Extracts the parameter from the 'limit' TTree.
    
    Args:
        root_file_path: Path to the ROOT file
        parameter_name: Name of the parameter to extract (default: "r")
    
    Returns:
        Parameter value as float, or None if file doesn't exist or parameter not found
    """
    if not os.path.isfile(root_file_path):
        return None
    
    try:
        # Open the ROOT file
        root_file = ROOT.TFile.Open(root_file_path, "READ")
        if not root_file or root_file.IsZombie():
            return None
        
        # Get the limit tree
        limit_tree = root_file.Get("limit")
        if not limit_tree:
            root_file.Close()
            return None
        
        # Get the parameter value from the first entry
        limit_tree.GetEntry(0)
        parameter_value = getattr(limit_tree, parameter_name)
        
        root_file.Close()
        return parameter_value
        
    except Exception as e:
        print(f"Error reading ROOT file {root_file_path}: {e}")
        return None

def main():
    parser = argparse.ArgumentParser(description='Compare parameter values from MultiDimFit results in two folders')
    parser.add_argument('--folder1', 
                       default="/pnfs/psi.ch/cms/trivcat/store/user/atarabin/handmadeToys/combine_toys_noDiscrete_noSyst",
                       help='First folder path containing output_XXX subdirectories')
    parser.add_argument('--folder2', 
                       default="/pnfs/psi.ch/cms/trivcat/store/user/atarabin/handmadeToys/combine_toys_noDiscrete_noSyst_freezeParamBkg",
                       help='Second folder path containing output_XXX subdirectories')
    parser.add_argument('--parameter', 
                       default="r_PTH_0p0_15p0",
                       help='Parameter name to extract from ROOT files (default: %(default)s)')
    parser.add_argument('--output-file', 
                       default="multidimfit_diff.txt",
                       help='Output file to save matching folder')
    
    args = parser.parse_args()
    
    folder1_path = args.folder1
    folder2_path = args.folder2
    parameter_name = args.parameter
    output_file = args.output_file
    
    matching_folder_numbers = []
    
    print(f"Comparing folders:")
    print(f"  Folder 1: {folder1_path}")
    print(f"  Folder 2: {folder2_path}")
    print(f"  Parameter: {parameter_name}")
    
    # Check if both directories exist
    if not os.path.exists(folder1_path):
        print(f"Error: Folder 1 {folder1_path} does not exist!")
        return
    
    if not os.path.exists(folder2_path):
        print(f"Error: Folder 2 {folder2_path} does not exist!")
        return
    
    # Get all subdirectories from both folders
    subdirs1 = [d for d in os.listdir(folder1_path) 
                if os.path.isdir(os.path.join(folder1_path, d))]
    subdirs2 = [d for d in os.listdir(folder2_path) 
                if os.path.isdir(os.path.join(folder2_path, d))]
    
    # Find common folder numbers
    folder_numbers1 = set()
    folder_numbers2 = set()
    
    for folder_name in subdirs1:
        folder_number = extract_folder_number(folder_name)
        if folder_number is not None:
            folder_numbers1.add(folder_number)
    
    for folder_name in subdirs2:
        folder_number = extract_folder_number(folder_name)
        if folder_number is not None:
            folder_numbers2.add(folder_number)
    
    common_folders = folder_numbers1.intersection(folder_numbers2)
    print(f"Found {len(common_folders)} common output folders to compare")
    
    for folder_number in tqdm(sorted(common_folders, key=int), desc="Processing folders"):
        folder1_full_path = os.path.join(folder1_path, f"output_{folder_number}")
        folder2_full_path = os.path.join(folder2_path, f"output_{folder_number}")
        
        # Check if multidimfit.firstStep.root exists in both folders
        if not check_multidimfit_firststep_exists(folder1_full_path):
            continue
        if not check_multidimfit_firststep_exists(folder2_full_path):
            continue
        
        # Read parameter values from both ROOT files
        root_file1 = os.path.join(folder1_full_path, "higgsCombine.firstStep.MultiDimFit.mH125.root")
        root_file2 = os.path.join(folder2_full_path, "higgsCombine.firstStep.MultiDimFit.mH125.root")
        
        param1 = read_parameter_from_root_file(root_file1, parameter_name)
        param2 = read_parameter_from_root_file(root_file2, parameter_name)
        
        if param1 is None or param2 is None:
            print(f"Warning: Could not read parameter {parameter_name} from folder {folder_number}")
            continue
        
        # Calculate difference
        difference = param2 - param1
        
        # Check if difference satisfies condition
        if difference > 0 and param2 > 0.98 and param2 < 1.02 and param1 > 0.91 and param1 < 0.95:
            matching_folder_numbers.append(folder_number)
            print(f"Folder {folder_number}: param1={param1:.6f}, param2={param2:.6f}, diff={difference:.6f}")
    
    # Save results to text file
    with open(output_file, 'w') as f:
        for number in sorted(matching_folder_numbers, key=int):
            f.write(f"{number}\n")
    
    print(f"\nResults:")
    print(f"Found {len(matching_folder_numbers)} folders")
    print(f"Total common folders checked: {len(common_folders)}")
    
    if len(common_folders) > 0:
        fraction = len(matching_folder_numbers) / len(common_folders)
        percentage = fraction * 100
        print(f"Fraction of folders: {fraction:.4f} ({percentage:.2f}%)")
    
    print(f"Matching folder numbers saved to: {output_file}")
    

if __name__ == "__main__":
    main()
