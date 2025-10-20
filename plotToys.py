import ROOT

# file = ROOT.TFile.Open("combined_toys_Bonly.root")
file = ROOT.TFile.Open("combined_toys_Bonly.root")
# file = ROOT.TFile.Open("toy_Sonly.root")

# Create a canvas for plotting


for i in range(1):
    toy = file.Get(f"toys/toy_{i}")
    # toy = file.Get(f"toy_{i}")  

    
    mass = toy.get().find("CMS_hgg_mass")
    mass.setBins(320)
    frame = mass.frame()

    # toy = toy.reduce("CMS_channel == 0")
    toy.plotOn(frame)
    canvas = ROOT.TCanvas("canvas", "RooDataSet Plots", 800, 600)
    frame.Draw()
    canvas.Update()
    canvas.SaveAs(f"toys/toy_{i}.pdf")

    # Keep the canvas open
    canvas.Draw()
