## python3 compareToys.py
import ROOT
import uproot
import numpy as np
from scipy.stats import poisson
import pandas as pd
import mplhep as hep
import glob
import os
import pyarrow.parquet as pq
import matplotlib.pyplot as plt
import argparse
import re
plt.style.use(hep.style.CMS)
ROOT.gROOT.SetBatch(True)

parser = argparse.ArgumentParser()
parser.add_argument("--year", type=str, required=True, help="Year for the analysis")
parser.add_argument("--cat", type=str, required=True, help="Category for the analysis")
args = parser.parse_args()

year = args.year
cat = args.cat

def extract_processes(datacard_file, category):
    """
    Extract PDF names from the datacard file for a specific category.
    Returns a list of PDF names that correspond to the given category.
    """
    with open(datacard_file, 'r') as f:
        lines = f.readlines()
    
    # Find the bin line to get the column indices for our category
    processes = []
    for line in lines:
        if line.strip().startswith('shapes') and category in line and 'bkg_mass' not in line and 'data_obs' not in line:
            processes.append(line.split()[1][:-4]) ## [:-4] is to remove the _hgg suffix that is not contained in the name of the pdf

    if not processes:
        print(f"Could not find bin line with category {category} in {datacard_file}")
        return []

    return processes

# Open the ROOT file
file = ROOT.TFile.Open(f"datacards_powheg/Models_PTH/signal/CMS-HGG_sigfit_packaged_{cat}.root")

# Get the workspace
workspace = file.Get("wsig_13TeV")

# List all objects in the workspace
# print("Objects in workspace:")
# workspace.Print()

# Fix the mass to 125 GeV and the lumi
workspace.var("MH").setVal(125.)
lumiScaleFactor = 1000. # Converting from pb to fb
lumiMap = {
    '2016':36.33, 
    '2017':41.48, 
    '2018':59.83, 
    'combined':137.65, 
    'merged':137.65,
    '2022preEE':8.00,
    '2022postEE':26.70,
    '2023preBPix':17.79,
    '2023postBPix':9.45,
    'test':1000
}
workspace.var("IntLumi").setVal(lumiScaleFactor*lumiMap[year])

# Get the variable 
obs = workspace.var("CMS_hgg_mass")
obs.setMin(115.0)  # Set minimum value
obs.setMax(135.0)  # Set maximum value
n_bins = 50  # You can adjust this
obs.setBins(n_bins)


# Extract PDF names from datacard file
datacard_file = "datacards_powheg/Datacard_PTH_2023.txt"
process_names = extract_processes(datacard_file, cat)

if not process_names:
    print("No processes found. Exiting.")
    exit(1)

# Get the PDFs dynamically
pdfs = []
pdf_list = ROOT.RooArgList()
total_norm = 0.0

for i, proc in enumerate(process_names):
    # Construct the PDF name in the workspace
    pdf_workspace_name = f"extendhggpdfsmrel_{proc}_{cat}_13TeVThisLumi"
    pdf = workspace.pdf(pdf_workspace_name)
    
    if pdf:
        pdfs.append(pdf)
        pdf_list.add(pdf)
        print(f"PDF {i+1}: {pdf_workspace_name} -> {pdf}")
        
        # Get the normalization for this PDF
        norm_name = f"hggpdfsmrel_{proc}_{cat}_13TeV_normThisLumi"
        norm_func = workspace.function(norm_name)
        if norm_func:
            norm_val = norm_func.getVal()
            total_norm += norm_val
            print(f"  Normalization: {norm_val}")
        else:
            print(f"  Error: Could not find normalization function {norm_name}")
            exit(1)
    else:
        print(f"Error: Could not find PDF {pdf_workspace_name}")
        exit(1)


# Create a sum of all RooExtendPdf objects
pdf_sum = ROOT.RooAddPdf("pdf_sum", f"pdf_sum", pdf_list)
print(f"pdf_sum: {pdf_sum}")

# Create a RooExtendPdf from the sum
pdf_sum_extended = ROOT.RooExtendPdf("pdf_sum_extended", f"pdf_sum_extended", pdf_sum, total_norm)
print(f"pdf_sum_extended: {pdf_sum_extended}")
print(f"Total normalization: {total_norm}")

# Use the dynamically calculated total normalization
norm = total_norm
print("From the workspace:")
print('norm = ', norm)

# print('epsilon times A:', workspace.function("fea_ggh_PTH_0p0_15p0_in_2023postBPix_RECO_PTH_0p0_15p0_cat0_13TeV").getVal())
# print('xs:', workspace.function("fxs_ggh_PTH_0p0_15p0_in_13TeV").getVal())
# print('branching ratio:', workspace.function("fbr_13TeV").getVal())
# print('rate:', workspace.function("rate_ggh_PTH_0p0_15p0_in_2023postBPix_RECO_PTH_0p0_15p0_cat0_13TeV").getVal())
# print('luminosity:', workspace.var("IntLumi").getVal())
# print(workspace.Print())
########################################################
########################################################
########################################################

## Read parquet files and convert the content in a pandas dataframe
parquet_dir = "/pnfs/psi.ch/cms/trivcat/store/user/niharrin/ntuples/midRun3/samples/2025_09_06_powheg/signal/GluGluHtoGG_M-125_2023postBPix/nominal/"
parquet_files = glob.glob(os.path.join(parquet_dir, "*.parquet"))
columns_to_load = ["mass", "weight", "genWeight", "lead_mvaID", "sublead_mvaID", "sigma_m_over_m_corr_smeared_decorr", "pt", "rapidity", "GenPTH", "fiducialGeometricFlag"]
df = pd.concat((pd.read_parquet(f, columns=columns_to_load) for f in parquet_files), ignore_index=True)
df = df[df.weight>0] ## There are two events with negative weight [TO BE UNDERSTOOD]


## Read the sum of the weights from metadata without any systematic variation
sum_genw_presel = 0.0
for f in parquet_files:
    sum_genw_presel += float(pq.read_table(f).schema.metadata[b'sum_genw_presel'])



## Compute the expected number of events
## This is scaled to the ggH production XS
norm_factor = 51.96 * 0.2270/100 * 1000 * lumiMap[year]
exp = sum(df["weight"]/sum_genw_presel) * norm_factor
print('expected number of events = ', exp) 

n_replicas = 5000
## Extract from a Poisson distribution the number of events for each replica
exp_replicas = poisson.rvs(mu=exp, size=(len(df)))

df["weight_norm"] = df["weight"] / sum_genw_presel
## Probability should be normalised to one
df["prob"] = df["weight_norm"] / sum(df["weight_norm"])

## Indeces corresponding to the events to pick up in each replica
## NB! "replace" MUST be True, otherwise the sampling is not independent anymore and it is no longer a Poisson process
idx_replicas = [np.random.choice(np.array(df.index), replace=True, size=(exp_replicas[i]), p=df["prob"]) for i in range(n_replicas)]

## Extract the events for each replica
replicas = [df.loc[idx_replicas[i]][columns_to_load+["weight_norm"]] for i in range(n_replicas)]

########################################################
##### Check distribution of the normalisations #########
########################################################

# Define selection criteria as a function
def apply_selection(df, _cat):
    # test = df[(df["lead_mvaID"]>0.19) & (df["sublead_mvaID"]>0.19) & (df["GenPTH"]<15) & (df["GenPTH"]>0) & (df["fiducialGeometricFlag"])]
    sel = (df["lead_mvaID"]>0.19) & (df["sublead_mvaID"]>0.19) 
    low_kin_bin = float(_cat.split('_')[2].split('p')[0])
    up_kin_bin = float(_cat.split('_')[3].split('p')[0])
    sel &= (df["pt"]>low_kin_bin) & (df["pt"]<up_kin_bin)
    if 'cat0' in _cat:
        sel &= (df["sigma_m_over_m_corr_smeared_decorr"]<0.0110)
    elif 'cat1' in _cat:
        sel &= (df["sigma_m_over_m_corr_smeared_decorr"]>0.0110) & (df["sigma_m_over_m_corr_smeared_decorr"]<0.0140)
    elif 'cat2' in _cat:
        sel &= (df["sigma_m_over_m_corr_smeared_decorr"]>0.0140) & (df["sigma_m_over_m_corr_smeared_decorr"]<0.0315)
    else:
        print("Error: cat not found")
        print(_cat)
        exit(1)
    ## [FIXME] Per il momento non guardo il lato gen per replicare come facciamo i toys adesso, poi faccio il confronot mettendo anche il fronte gen loopando sui processi    
    ## Qua sotto gia' fatto per in e out, ma da modificare che il check non bisogna farlo su _cat ma loopando sui processi
    # if '_in_' in _cat:
    #     sel &= (df["fiducialGeometricFlag"])
    # elif '_out_' in _cat:
    #     sel &= (df["fiducialGeometricFlag"]==False)
    # else:
    #     print("Error: cat not found")
    #     print(_cat)
    #     exit(1)

    return sel

# Apply the selection to each replica
replicas_norm = [len(replicas[i][apply_selection(replicas[i], cat)]) for i in range(n_replicas)]

rangea = [np.quantile(replicas_norm, 0.000001), np.quantile(replicas_norm, 0.999999)]
plt.figure(figsize=(10,8))
plt.hist(replicas_norm, bins=60, range=rangea, label='Replicas (norm: {})'.format(np.mean(replicas_norm)))
plt.axvline(x=norm, color='red', ls='--', lw=2)
plt.hist(np.random.poisson(norm, n_replicas), bins=60, histtype='step', lw=2, range=rangea, label='Expected (norm: {})'.format(norm))
plt.legend()
plt.savefig("plot_replicas_norm_{}.pdf".format(cat))

exit()
########################################################
########################################################
########################################################

# Create a histogram from your data
# Get the mass range from the observable
mass_min = obs.getMin()
mass_max = obs.getMax()

# Create ROOT histogram from your data
hist_data = ROOT.TH1F("hist_data", "Data", n_bins, mass_min, mass_max)

replica = replicas[0][(replicas[0]["lead_mvaID"]>0.19)&(replicas[0]["sublead_mvaID"]>0.19)&(replicas[0]["sigma_m_over_m_corr_smeared_decorr"]<0.0110)&(replicas[0]["pt"]<15)] # Select replica to plot
print('Number of events in the replica = ', len(replica["mass"]))
hist_data.FillN(len(replica["mass"]), np.array(replica["mass"]), np.ones(len(replica["mass"])))

# Create a simple canvas and plot both PDF and histogram
canvas = ROOT.TCanvas("canvas", "PDF vs Data", 800, 600)

# Plot the PDF first
frame = obs.frame(ROOT.RooFit.Title("PDF vs Data Comparison"))

# For RooExtendedPdf, we need to scale by the expected number of events
# The PDF gives us the shape, but we need to scale it to match the data
normalisation = len(replica["mass"])  # This is the expected number of events from the extended PDF
pdf_sum_extended.plotOn(frame, ROOT.RooFit.LineColor(ROOT.kBlue), ROOT.RooFit.LineWidth(2), ROOT.RooFit.Name("PDF"), ROOT.RooFit.Normalization(normalisation, ROOT.RooAbsReal.NumEvent))

frame.GetXaxis().SetTitle("m_{#gamma#gamma} [GeV]")
frame.GetYaxis().SetTitle("Events / GeV")

# Draw the frame first
frame.Draw()

# Now draw the histogram on the same canvas
hist_data.SetMarkerStyle(20)
hist_data.SetMarkerSize(0.8)
hist_data.SetMarkerColor(ROOT.kBlack)
hist_data.SetLineColor(ROOT.kBlack)
hist_data.Draw("E SAME")  # "E" for error bars, "SAME" to overlay

# Add legend
legend = ROOT.TLegend(0.7, 0.7, 0.9, 0.9)
legend.AddEntry(frame.findObject("PDF"), "PDF", "L")
legend.AddEntry(hist_data, "Data", "PE")
legend.Draw()

canvas.SaveAs("TEST.pdf")

# Close the file when done
file.Close()
