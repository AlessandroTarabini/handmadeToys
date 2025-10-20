import ROOT
from collections import OrderedDict
import tqdm
import argparse

parser = argparse.ArgumentParser(description='Combine toys')
parser.add_argument('--num_toy', type=int, default=None, help='Single toy to process')
parser.add_argument('--start_toy', type=int, default=0, help='Start toy index')
parser.add_argument('--end_toy', type=int, default=0, help='End toy index')
args = parser.parse_args()

# Handle backward compatibility
if args.num_toy is not None:
    start_toy = args.num_toy
    end_toy = args.num_toy
else:
    start_toy = args.start_toy
    end_toy = args.end_toy

print(f"Processing toys from {start_toy} to {end_toy}")

# Define the category mapping
list_cat = {
    "RECO_PTH_0p0_15p0_cat0": 0, "RECO_PTH_0p0_15p0_cat1": 1, "RECO_PTH_0p0_15p0_cat2": 2,
    "RECO_PTH_120p0_200p0_cat0": 3, "RECO_PTH_120p0_200p0_cat1": 4, "RECO_PTH_120p0_200p0_cat2": 5,
    "RECO_PTH_15p0_30p0_cat0": 6, "RECO_PTH_15p0_30p0_cat1": 7, "RECO_PTH_15p0_30p0_cat2": 8,
    "RECO_PTH_200p0_350p0_cat0": 9, "RECO_PTH_200p0_350p0_cat1": 10, "RECO_PTH_200p0_350p0_cat2": 11,
    "RECO_PTH_30p0_45p0_cat0": 12, "RECO_PTH_30p0_45p0_cat1": 13, "RECO_PTH_30p0_45p0_cat2": 14,
    "RECO_PTH_350p0_10000p0_cat0": 15, "RECO_PTH_350p0_10000p0_cat1": 16, "RECO_PTH_350p0_10000p0_cat2": 17,
    "RECO_PTH_45p0_80p0_cat0": 18, "RECO_PTH_45p0_80p0_cat1": 19, "RECO_PTH_45p0_80p0_cat2": 20,
    "RECO_PTH_80p0_120p0_cat0": 21, "RECO_PTH_80p0_120p0_cat1": 22, "RECO_PTH_80p0_120p0_cat2": 23
}


# List to store open ROOT files
openFiles = {}

# Loop over the strings (keys) in list_cat
for category_name, cat_value in list_cat.items():
    # Process each category
    print(f"Processing category: {category_name}")
    
    # Construct filename for this category
    root_filename = f"/pnfs/psi.ch/cms/trivcat/store/user/atarabin/handmadeToys/toys_Bonly/toy_Bonly_roohist_data_mass_{category_name}.root"
    
    # Open the ROOT file
    file = ROOT.TFile.Open(root_filename, "READ")
    if not file or file.IsZombie():
        print(f"Error: Could not open file {root_filename}")
        continue
    
    # Store the file pointer to keep it open
    openFiles[category_name] = file
    
    print(f"Successfully opened: {root_filename}")

file_Sonly = ROOT.TFile.Open("/pnfs/psi.ch/cms/trivcat/store/user/atarabin/handmadeToys/toy_Sonly.root", "READ")

# Open a single ROOT file for all toys
output_filename = "combinedToys_"+str(start_toy)+"_"+str(end_toy)+".root"
output_file = ROOT.TFile(output_filename, "RECREATE")
toys_dir = output_file.mkdir("toys")
toys_dir.cd()

category = ROOT.RooCategory("CMS_channel", "CMS_channel", list_cat);

# Process each toy in the range
for num_toy in range(start_toy, end_toy + 1):
    print(f"Processing toy {num_toy}...")
    
    combined = None
    for category_name, file in openFiles.items(): # Combine all B-only toys
        # Get the RooDataSet from the file
        dataset = file.Get(f"toy_{num_toy}")
        
        # Get the category name and value for this file
        category_value = list_cat[category_name]
        category.setIndex(category_value)
        
        dataset.addColumn(category)
        
        # Merge with the combined dataset
        if combined is None:
            combined = dataset
        else:
            combined.append(dataset)

    combined_Sonly = file_Sonly.Get(f"toy_{num_toy}")
    combined.append(combined_Sonly)

    # Get the mass variable from your dataset (assuming it's called "mass")
    # You'll need to replace "mass" with your actual variable name
    mass_var = combined.get().find("CMS_hgg_mass")  # or whatever your variable is called

    # Create a binned version using RooDataHist
    binned_hist = ROOT.RooDataHist(
        f"binned_toy_{num_toy}",
        f"Binned version of toy {num_toy}",
        ROOT.RooArgSet(mass_var, category),  # Include both mass and category
        combined
    )

    # Convert the binned histogram back to a RooDataSet
    # This will create one event per bin with weight = bin content
    binned_dataset = ROOT.RooDataSet(
        f"binned_toy_{num_toy}",
        f"Binned dataset for toy {num_toy}",
        ROOT.RooArgSet(mass_var, category),
        ROOT.RooFit.Import(binned_hist),
        ROOT.RooFit.WeightVar("_weight_")
    )
    # Write the binned dataset
    binned_dataset.Write(f"toy_{num_toy}")

output_file.Close()

# Close all files when done
for file in openFiles.values():
    file.Close()
