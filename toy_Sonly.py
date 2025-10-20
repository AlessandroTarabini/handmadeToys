import uproot
import numpy as np
from scipy.stats import poisson
import pandas as pd
import mplhep as hep
import glob
import os
import pyarrow.parquet as pq
from scipy.interpolate import CubicSpline
import matplotlib.pyplot as plt
import ROOT
from tqdm import tqdm
plt.style.use(hep.style.CMS)

# Function to evaluate the error bars on data (68% of confidence interval of Poisson distribution)
def poisson_interval(k, alpha=0.317): 
    """
    uses chisquared info to get the poisson interval. Uses scipy.stats 
    (imports in function). 
    """
    from scipy.stats import chi2
    a = alpha
    low, high = (chi2.ppf(a/2, 2*k) / 2, chi2.ppf(1-a/2, 2*k + 2) / 2)
#     if k == 0: 
#         low = 0.0
    return k-low, high-k

def plotter(nreplica):
    nbins=41
    fig = plt.figure(figsize=(10,8))
    frame1 = fig.add_axes((.1, .35, .8, .6))
    hep.cms.label('', data=False, lumi=27.2, com=13.6)
    hist_exp, _, _ = plt.hist(
        df["mass"], 
        bins=nbins, 
        range=[110,140], 
        weights=df["weight_norm"] * norm_factor, 
        label="Expected MC",
        alpha=0.5
    )
    hist, bins= np.histogram(replicas[nreplica]["mass"], range=[110,140], bins=nbins)
    bin_centers = (bins[:-1] + bins[1:]) / 2
    errors = poisson_interval(hist)
    plt.errorbar(
        bin_centers,
        hist,
        yerr=errors,
        fmt="o",
        color="black",
        markersize=4,
        capsize=2,
        label="replica"
    )
    plt.ylabel("Events")
    plt.legend()
    frame1.set_xticklabels([])
    frame2 = fig.add_axes((.1,.1,.8,.2))
    ratio = hist / hist_exp
    err_ratio = errors / hist_exp
    plt.errorbar(
        bin_centers,
        ratio,
        yerr=err_ratio,
        fmt="o",
        color="black",
        markersize=4,
        capsize=2,
        label="replica"
    )
    plt.axhline(y=1, color='grey', ls = '--')
    plt.ylim([0.5,1.5])
    plt.xlabel(r"$m_{\gamma\gamma}~[GeV]$")
    plt.savefig(f"plot_toys_Sonly/plot_{nreplica}.pdf")
    plt.close()


def plotter_binned(nreplica):
    nbins=41
    fig = plt.figure(figsize=(18,8))
    
    # Define three different selections
    selections = [
        {"name": "Cat 0", "condition": (df["lead_mvaID"] > 0.25) & (df["sublead_mvaID"] > 0.25) & (df["sigma_m_over_m_corr_smeared_decorr"] < 0.0105)},
        {"name": "Cat 1", "condition": (df["lead_mvaID"] > 0.25) & (df["sublead_mvaID"] > 0.25) & (df["sigma_m_over_m_corr_smeared_decorr"] > 0.0105) & (df["sigma_m_over_m_corr_smeared_decorr"] < 0.0130)},
        {"name": "Cat 2", "condition": (df["lead_mvaID"] > 0.25) & (df["sublead_mvaID"] > 0.25) & (df["sigma_m_over_m_corr_smeared_decorr"] < 0.0130)}
    ]
    
    for i, selection in enumerate(selections):
        # Calculate horizontal position for each plot
        left_pos = 0.05 + i * 0.3  # 0.05, 0.35, 0.65
        width = 0.25  # Width of each subplot
        
        # Main histogram subplot (top)
        ax_main = fig.add_axes((left_pos, 0.45, width, 0.45))
                
        # Apply selection if condition exists
        if selection["condition"] is not None:
            df_selected = df[selection["condition"]]
            replica_selected = replicas[nreplica][replicas[nreplica].index.isin(df_selected.index)]
        else:
            df_selected = df
            replica_selected = replicas[nreplica]
        
        # Plot expected MC
        hist_exp, _, _ = plt.hist(
            df_selected["mass"], 
            bins=nbins, 
            range=[110,140], 
            weights=df_selected["weight_norm"] * norm_factor, 
            label="Expected MC",
            alpha=0.5
        )
        
        # Plot replica data
        hist, bins = np.histogram(replica_selected["mass"], range=[110,140], bins=nbins)
        bin_centers = (bins[:-1] + bins[1:]) / 2
        errors = poisson_interval(hist)
        plt.errorbar(
            bin_centers,
            hist,
            yerr=errors,
            fmt="o",
            color="black",
            markersize=3,
            capsize=2,
            label="replica"
        )
        
        plt.ylabel("Events")
        plt.title(f"{selection['name']} (N={len(replica_selected)})")
        ax_main.set_xticklabels([])  # Remove x-axis labels from main plots
        
        # Ratio subplot (bottom)
        ax_ratio = fig.add_axes((left_pos, 0.1, width, 0.25))
        ratio = hist / hist_exp
        err_ratio = errors / hist_exp
        plt.errorbar(
            bin_centers,
            ratio,
            yerr=err_ratio,
            fmt="o",
            color="black",
            markersize=3,
            capsize=2,
            label="replica"
        )
        plt.axhline(y=1, color='grey', ls='--')
        plt.ylim([0.5, 1.5])
        plt.xlabel(r"$m_{\gamma\gamma}~[GeV]$")
        plt.ylabel("Ratio")
    
    plt.savefig(f"plot_toys_Sonly/plot_binned_{nreplica}.pdf", bbox_inches='tight')
    plt.close()


def categorize_events_vectorized(df):
    """
    Vectorized categorization function that processes the entire dataframe at once.
    This is much faster than the row-by-row apply() approach.
    """
    # Create boolean masks for different categories
    cat0 = df['sigma_m_over_m_corr_smeared_decorr'] < 0.0110
    cat1 = (df['sigma_m_over_m_corr_smeared_decorr'] > 0.0110) & (df['sigma_m_over_m_corr_smeared_decorr'] < 0.0140)
    cat2 = (df['sigma_m_over_m_corr_smeared_decorr'] > 0.0140) & (df['sigma_m_over_m_corr_smeared_decorr'] < 0.0315)
    phoid = (df['lead_mvaID'] > 0.19) & (df['sublead_mvaID'] > 0.19)
    
    # Create pt range masks
    pt_0_15 = df['pt'] < 15
    pt_15_30 = (df['pt'] > 15) & (df['pt'] < 30)
    pt_30_45 = (df['pt'] > 30) & (df['pt'] < 45)
    pt_45_80 = (df['pt'] > 45) & (df['pt'] < 80)
    pt_80_120 = (df['pt'] > 80) & (df['pt'] < 120)
    pt_120_200 = (df['pt'] > 120) & (df['pt'] < 200)
    pt_200_350 = (df['pt'] > 200) & (df['pt'] < 350)
    pt_350_10000 = (df['pt'] > 350) & (df['pt'] < 10000)
    
    # Initialize category array with NaN (will be filtered out later)
    categories = np.full(len(df), np.nan)
    
    # Apply categorization logic using vectorized operations
    # Category 0-2: pt < 15
    mask = phoid & cat0 & pt_0_15
    categories[mask] = 0
    mask = phoid & cat1 & pt_0_15
    categories[mask] = 1
    mask = phoid & cat2 & pt_0_15
    categories[mask] = 2
    
    # Category 3-5: 120 < pt < 200
    mask = phoid & cat0 & pt_120_200
    categories[mask] = 3
    mask = phoid & cat1 & pt_120_200
    categories[mask] = 4
    mask = phoid & cat2 & pt_120_200
    categories[mask] = 5
    
    # Category 6-8: 15 < pt < 30
    mask = phoid & cat0 & pt_15_30
    categories[mask] = 6
    mask = phoid & cat1 & pt_15_30
    categories[mask] = 7
    mask = phoid & cat2 & pt_15_30
    categories[mask] = 8
    
    # Category 9-11: 200 < pt < 350
    mask = phoid & cat0 & pt_200_350
    categories[mask] = 9
    mask = phoid & cat1 & pt_200_350
    categories[mask] = 10
    mask = phoid & cat2 & pt_200_350
    categories[mask] = 11
    
    # Category 12-14: 30 < pt < 45
    mask = phoid & cat0 & pt_30_45
    categories[mask] = 12
    mask = phoid & cat1 & pt_30_45
    categories[mask] = 13
    mask = phoid & cat2 & pt_30_45
    categories[mask] = 14
    
    # Category 15-17: 350 < pt < 10000
    mask = phoid & cat0 & pt_350_10000
    categories[mask] = 15
    mask = phoid & cat1 & pt_350_10000
    categories[mask] = 16
    mask = phoid & cat2 & pt_350_10000
    categories[mask] = 17
    
    # Category 18-20: 45 < pt < 80
    mask = phoid & cat0 & pt_45_80
    categories[mask] = 18
    mask = phoid & cat1 & pt_45_80
    categories[mask] = 19
    mask = phoid & cat2 & pt_45_80
    categories[mask] = 20
    
    # Category 21-23: 80 < pt < 120
    mask = phoid & cat0 & pt_80_120
    categories[mask] = 21
    mask = phoid & cat1 & pt_80_120
    categories[mask] = 22
    mask = phoid & cat2 & pt_80_120
    categories[mask] = 23
    
    return categories

################################################################################################################
################################################################################################################
################################################################################################################

## Read parquet files and convert the content in a pandas dataframe
parquet_dir = "/pnfs/psi.ch/cms/trivcat/store/user/niharrin/ntuples/midRun3/samples/2025_09_06_powheg/signal/GluGluHtoGG_M-125_2023postBPix/nominal/"
parquet_files = glob.glob(os.path.join(parquet_dir, "*.parquet"))
columns_to_load = ["mass", "weight", "genWeight", "lead_mvaID", "sublead_mvaID", "sigma_m_over_m_corr_smeared_decorr", "pt", "rapidity"]
df = pd.concat((pd.read_parquet(f, columns=columns_to_load) for f in parquet_files), ignore_index=True)
df = df[df.weight>0] ## There are two events with negative weight [TO BE UNDERSTOOD]

## Read the sum of the weights from metadata without any systematic variation
sum_weight_central = 0.0
for f in parquet_files:
    sum_weight_central += float(pq.read_table(f).schema.metadata[b'sum_genw_presel'])

## Compute the expected number of events
## This is scaled to the ggH production XS
norm_factor = 51.96 * 0.2270/100 * 1000 * 9.5
exp = sum(df["weight"]/sum_weight_central) * norm_factor
print('expected number of events = ', exp) 

n_replicas = 50000
## Extract from a Poisson distribution the number of events for each replica
exp_replicas = poisson.rvs(mu=exp, size=(len(df)))
print(exp_replicas)

df["weight_norm"] = df["weight"] / sum_weight_central
## Probability should be normalised to one
df["prob"] = df["weight_norm"] / sum(df["weight_norm"])

## Indeces corresponding to the events to pick up in each replica
## NB! "replace" MUST be True, otherwise the sampling is not independent anymore and it is no longer a Poisson process
idx_replicas = [np.random.choice(np.array(df.index), replace=True, size=(exp_replicas[i]), p=df["prob"]) for i in range(n_replicas)]

## Precompute categories for the original dataframe once
print("Precomputing categories for original dataframe...")
df['category'] = categorize_events_vectorized(df)

## Extract the events for each replica
replicas = [df.loc[idx_replicas[i]][columns_to_load + ['category']] for i in range(n_replicas)]

output_file = ROOT.TFile("/pnfs/psi.ch/cms/trivcat/store/user/atarabin/handmadeToys/toy_Sonly.root", "RECREATE")

CMS_hgg_mass = ROOT.RooRealVar("CMS_hgg_mass", "CMS_hgg_mass", 320, 100, 180)
# weight = ROOT.RooRealVar("_weight_", "_weight_", 0, 10000)

list_cat={"RECO_PTH_0p0_15p0_cat0": 0, "RECO_PTH_0p0_15p0_cat1": 1, "RECO_PTH_0p0_15p0_cat2": 2, \
        "RECO_PTH_120p0_200p0_cat0": 3, "RECO_PTH_120p0_200p0_cat1": 4, "RECO_PTH_120p0_200p0_cat2": 5, \
        "RECO_PTH_15p0_30p0_cat0": 6, "RECO_PTH_15p0_30p0_cat1": 7, "RECO_PTH_15p0_30p0_cat2": 8, \
        "RECO_PTH_200p0_350p0_cat0": 9, "RECO_PTH_200p0_350p0_cat1": 10, "RECO_PTH_200p0_350p0_cat2": 11, \
        "RECO_PTH_30p0_45p0_cat0": 12, "RECO_PTH_30p0_45p0_cat1": 13, "RECO_PTH_30p0_45p0_cat2": 14, \
        "RECO_PTH_350p0_10000p0_cat0": 15, "RECO_PTH_350p0_10000p0_cat1": 16, "RECO_PTH_350p0_10000p0_cat2": 17, \
        "RECO_PTH_45p0_80p0_cat0": 18, "RECO_PTH_45p0_80p0_cat1": 19, "RECO_PTH_45p0_80p0_cat2": 20, \
        "RECO_PTH_80p0_120p0_cat0": 21, "RECO_PTH_80p0_120p0_cat1": 22, "RECO_PTH_80p0_120p0_cat2": 23}
cat = ROOT.RooCategory("CMS_channel", "CMS_channel", list_cat);

for i in tqdm(range(n_replicas)):
    replica = replicas[i]

    # Filter out events with NaN categories (events that don't match any category)
    replica = replica.dropna(subset=['category'])
    replica = replica[['mass', 'category']]

    # hist = [np.histogram(replica["mass"][replica["category"]==i], bins=320, range=[100,180])[0] for i in range(24)]
    # hist = np.array(hist).flatten()

    # bin_edges = np.linspace(100, 180, 321)
    # bin_centers = (bin_edges[:-1] + bin_edges[1:]) / 2

    # centers = [bin_centers for i in range(24)]
    # centers = np.array(centers).flatten()
    # cats = np.array([i for i in range(24) for j in range(len(bin_centers))])
    
    # data = ROOT.RooDataSet.from_numpy({"CMS_hgg_mass": centers, "CMS_channel": cats, "_weight_": hist}, [CMS_hgg_mass, cat, weight], weight_name="_weight_")
    data = ROOT.RooDataSet.from_numpy({"CMS_hgg_mass": replica["mass"], "CMS_channel": replica["category"]}, [CMS_hgg_mass, cat])

    # Save the RooDataSet to a ROOT file
    data.Write(f"toy_{i}")
output_file.Close()

# for i in range(n_replicas):
#     plotter(i)
#     break

# for i in range(n_replicas):
#     plotter_binned(i)
#     break