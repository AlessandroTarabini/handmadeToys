#!/usr/bin/env python3
"""
Script to plot fitted model with data overlay from combine output files.
"""

import ROOT
import numpy as np
import matplotlib.pyplot as plt
import mplhep as hep
import argparse
import os
from pathlib import Path

# Set ROOT to batch mode
ROOT.gROOT.SetBatch(True)

# Set matplotlib style
plt.style.use(hep.style.CMS)

def extract_data_from_workspace(workspace, category, mass_range=(115, 135), n_bins=50):
    """
    Extract data and background model from the workspace for a specific category.
    
    Args:
        workspace: ROOT workspace object
        category: Category name (e.g., 'RECO_PTH_0p0_15p0_cat0')
        mass_range: Tuple of (min_mass, max_mass) in GeV
        n_bins: Number of bins for the histogram
    
    Returns:
        tuple: (data_hist, bkg_pdf, mass_var)
    """
    # Get the mass variable
    mass_var = workspace.var("CMS_hgg_mass")
    if not mass_var:
        print(f"Error: Could not find CMS_hgg_mass variable in workspace")
        return None, None, None
    
    # Set mass range and bins
    mass_var.setMin(mass_range[0])
    mass_var.setMax(mass_range[1])
    mass_var.setBins(n_bins)
    
    # Get data histogram
    data_hist_name = f"roohist_data_mass_{category}"
    data_hist = workspace.data(data_hist_name)
    if not data_hist:
        print(f"Error: Could not find data histogram {data_hist_name}")
        return None, None, None
    
    # Get background PDF
    bkg_pdf_name = f"CMS_hgg_{category}_2023_13TeV_bkgshape"
    bkg_pdf = workspace.pdf(bkg_pdf_name)
    if not bkg_pdf:
        print(f"Error: Could not find background PDF {bkg_pdf_name}")
        return None, None, None
    
    return data_hist, bkg_pdf, mass_var

def plot_category(workspace, category, output_dir="plots", mass_range=(115, 135), n_bins=50):
    """
    Plot data and fitted model for a specific category.
    
    Args:
        workspace: ROOT workspace object
        category: Category name
        output_dir: Output directory for plots
        mass_range: Mass range for plotting
        n_bins: Number of bins
    """
    print(f"Plotting category: {category}")
    
    # Extract data and model
    data_hist, bkg_pdf, mass_var = extract_data_from_workspace(workspace, category, mass_range, n_bins)
    
    if data_hist is None or bkg_pdf is None:
        print(f"Failed to extract data/model for category {category}")
        return
    
    # Create ROOT frame for plotting
    frame = mass_var.frame(ROOT.RooFit.Title(f"Data vs Fitted Model - {category}"))
    
    # Plot the background PDF
    bkg_pdf.plotOn(frame, 
                   ROOT.RooFit.LineColor(ROOT.kRed), 
                   ROOT.RooFit.LineWidth(2),
                   ROOT.RooFit.Name("Background"))
    
    # Plot the data
    data_hist.plotOn(frame,
                    ROOT.RooFit.MarkerStyle(20),
                    ROOT.RooFit.MarkerSize(0.8),
                    ROOT.RooFit.MarkerColor(ROOT.kBlack),
                    ROOT.RooFit.LineColor(ROOT.kBlack),
                    ROOT.RooFit.Name("Data"))
    
    # Set axis labels
    frame.GetXaxis().SetTitle("m_{#gamma#gamma} [GeV]")
    frame.GetYaxis().SetTitle("Events / GeV")
    
    # Create canvas and draw
    canvas = ROOT.TCanvas(f"canvas_{category}", f"Data vs Model - {category}", 800, 600)
    frame.Draw()
    
    # Add legend
    legend = ROOT.TLegend(0.7, 0.7, 0.9, 0.9)
    legend.AddEntry(frame.findObject("Background"), "Fitted Background", "L")
    legend.AddEntry(frame.findObject("Data"), "Data", "PE")
    legend.Draw()
    
    # Save plot
    os.makedirs(output_dir, exist_ok=True)
    output_file = os.path.join(output_dir, f"data_vs_model_{category}.pdf")
    canvas.SaveAs(output_file)
    print(f"Saved plot: {output_file}")
    
    return canvas, frame

def plot_multidimfit_results(fit_file, output_dir="plots"):
    """
    Plot results from MultiDimFit output.
    
    Args:
        fit_file: Path to MultiDimFit ROOT file
        output_dir: Output directory for plots
    """
    print(f"Analyzing MultiDimFit results from: {fit_file}")
    
    # Open the fit file
    fit_file_obj = ROOT.TFile.Open(fit_file)
    if not fit_file_obj or fit_file_obj.IsZombie():
        print(f"Error: Could not open file {fit_file}")
        return
    
    # List contents
    print("Contents of MultiDimFit file:")
    fit_file_obj.ls()
    
    # Try to get the fit result
    fit_result = fit_file_obj.Get("fit_mdf")
    if fit_result:
        print("Found fit result: fit_mdf")
        print("Fit status:", fit_result.status())
        print("Covariance matrix quality:", fit_result.covQual())
        
        # Print parameter values
        print("\nFitted parameters:")
        params = fit_result.floatParsFinal()
        for i in range(params.getSize()):
            param = params.at(i)
            print(f"  {param.GetName()}: {param.getVal()} ± {param.getError()}")
    
    fit_file_obj.Close()

def main():
    parser = argparse.ArgumentParser(description="Plot fitted model with data overlay from combine output")
    parser.add_argument("--datacard", type=str, required=True, help="Path to datacard file")
    parser.add_argument("--output-dir", type=str, default="plots", help="Output directory for plots")
    parser.add_argument("--categories", nargs="+", help="Specific categories to plot (optional)")
    parser.add_argument("--mass-range", nargs=2, type=float, default=[115, 135], help="Mass range for plotting")
    parser.add_argument("--n-bins", type=int, default=50, help="Number of bins")
    parser.add_argument("--fit-file", type=str, help="Path to MultiDimFit output file")
    
    args = parser.parse_args()
    
    # Create output directory
    os.makedirs(args.output_dir, exist_ok=True)
    
    # Extract categories from datacard if not specified
    if not args.categories:
        categories = extract_categories_from_datacard(args.datacard)
    else:
        categories = args.categories
    
    print(f"Categories to plot: {categories}")
    
    # Plot each category
    for category in categories:
        # Find the corresponding model file
        model_file = find_model_file(args.datacard, category)
        if not model_file or not os.path.exists(model_file):
            print(f"Warning: Could not find model file for category {category}")
            continue
        
        print(f"Using model file: {model_file}")
        
        # Open the model file and get workspace
        model_file_obj = ROOT.TFile.Open(model_file)
        if not model_file_obj or model_file_obj.IsZombie():
            print(f"Error: Could not open model file {model_file}")
            continue
        
        workspace = model_file_obj.Get("wsig_13TeV")
        if not workspace:
            print(f"Error: Could not find workspace in {model_file}")
            model_file_obj.Close()
            continue
        
        # Plot the category
        try:
            plot_category(workspace, category, args.output_dir, 
                         mass_range=tuple(args.mass_range), n_bins=args.n_bins)
        except Exception as e:
            print(f"Error plotting category {category}: {e}")
        
        model_file_obj.Close()
    
    # Plot MultiDimFit results if provided
    if args.fit_file and os.path.exists(args.fit_file):
        plot_multidimfit_results(args.fit_file, args.output_dir)
    
    print(f"Plots saved in: {args.output_dir}")

def extract_categories_from_datacard(datacard_file):
    """Extract unique categories from datacard file."""
    categories = set()
    
    with open(datacard_file, 'r') as f:
        for line in f:
            if line.strip().startswith('shapes') and 'data_obs' in line:
                # Extract category from line like: shapes data_obs RECO_PTH_0p0_15p0_cat0 ...
                parts = line.split()
                if len(parts) >= 3:
                    categories.add(parts[2])
    
    return sorted(list(categories))

def find_model_file(datacard_file, category):
    """Find the model file for a given category from the datacard."""
    with open(datacard_file, 'r') as f:
        for line in f:
            if line.strip().startswith('shapes') and category in line and 'bkg_mass' in line:
                # Extract file path from line like: shapes bkg_mass RECO_PTH_0p0_15p0_cat0 ./Models_PTH/background/...
                parts = line.split()
                if len(parts) >= 4:
                    return parts[3]
    return None

if __name__ == "__main__":
    main()
