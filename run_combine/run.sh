## At the moment just generating toys to check the format 
combine -M GenerateOnly /work/atarabin/handmadeToys/datacards_powheg/Datacard_PTH_2023.root --freezeParameters MH -m 125 \
  --cminDefaultMinimizerStrategy=0 --saveWorkspace \
  --X-rtd MINIMIZER_freezeDisassociatedParams --X-rtd MINIMIZER_multiMin_hideConstants \
  --X-rtd MINIMIZER_multiMin_maskConstraints --X-rtd MINIMIZER_multiMin_maskChannels=2 \
  --setParameters MH=125,r_PTH_0p0_15p0=1,r_PTH_15p0_30p0=1,r_PTH_30p0_45p0=1,r_PTH_45p0_80p0=1,r_PTH_80p0_120p0=1,r_PTH_120p0_200p0=1,r_PTH_200p0_350p0=1,r_PTH_350p0_10000p0=1 \
  -t 2000 --saveToys


# combine -M MultiDimFit ../datacards_powheg/Datacard_PTH_2023.root --freezeParameters MH -m 125 -n .TEST \
#   --cminDefaultMinimizerStrategy=0 --saveWorkspace \
#   --X-rtd MINIMIZER_freezeDisassociatedParams --X-rtd MINIMIZER_multiMin_hideConstants \
#   --X-rtd MINIMIZER_multiMin_maskConstraints --X-rtd MINIMIZER_multiMin_maskChannels=2 \
#   --setParameters r_PTH_0p0_15p0=1,r_PTH_15p0_30p0=1,r_PTH_30p0_45p0=1,r_PTH_45p0_80p0=1,r_PTH_80p0_120p0=1,r_PTH_120p0_200p0=1,r_PTH_200p0_350p0=1,r_PTH_350p0_10000p0=1 \
#   --saveFitResult --floatOtherPOIs 1 -t 5000 --toysFile=../combined_toys_Bonly.root


# combineTool.py -M MultiDimFit ../datacards_powheg/Datacard_PTH_2023.root --freezeParameters MH -m 125 -n .TEST \
#   --cminDefaultMinimizerStrategy=0 --saveWorkspace \
#   --X-rtd MINIMIZER_freezeDisassociatedParams --X-rtd MINIMIZER_multiMin_hideConstants \
#   --X-rtd MINIMIZER_multiMin_maskConstraints --X-rtd MINIMIZER_multiMin_maskChannels=2 \
#   --setParameters r_PTH_0p0_15p0=1,r_PTH_15p0_30p0=1,r_PTH_30p0_45p0=1,r_PTH_45p0_80p0=1,r_PTH_80p0_120p0=1,r_PTH_120p0_200p0=1,r_PTH_200p0_350p0=1,r_PTH_350p0_10000p0=1 \
#   --saveFitResult --floatOtherPOIs 1 -t 5000 --toysFile=../combined_toys_Bonly.root --job-mode condor --sub-opts='+JobFlavour="tomorrow"' --dry-run



pdfindex="pdfindex_RECO_PTH_0p0_15p0_cat0_2023_13TeV,pdfindex_RECO_PTH_0p0_15p0_cat1_2023_13TeV,pdfindex_RECO_PTH_0p0_15p0_cat2_2023_13TeV,\
pdfindex_RECO_PTH_120p0_200p0_cat0_2023_13TeV,pdfindex_RECO_PTH_120p0_200p0_cat1_2023_13TeV,pdfindex_RECO_PTH_120p0_200p0_cat2_2023_13TeV,\
pdfindex_RECO_PTH_15p0_30p0_cat0_2023_13TeV,pdfindex_RECO_PTH_15p0_30p0_cat1_2023_13TeV,pdfindex_RECO_PTH_15p0_30p0_cat2_2023_13TeV,\
pdfindex_RECO_PTH_200p0_350p0_cat0_2023_13TeV,pdfindex_RECO_PTH_200p0_350p0_cat1_2023_13TeV,pdfindex_RECO_PTH_200p0_350p0_cat2_2023_13TeV,\
pdfindex_RECO_PTH_30p0_45p0_cat0_2023_13TeV,pdfindex_RECO_PTH_30p0_45p0_cat1_2023_13TeV,pdfindex_RECO_PTH_30p0_45p0_cat2_2023_13TeV,\
pdfindex_RECO_PTH_350p0_10000p0_cat0_2023_13TeV,pdfindex_RECO_PTH_350p0_10000p0_cat1_2023_13TeV,pdfindex_RECO_PTH_350p0_10000p0_cat2_2023_13TeV,\
pdfindex_RECO_PTH_45p0_80p0_cat0_2023_13TeV,pdfindex_RECO_PTH_45p0_80p0_cat1_2023_13TeV,pdfindex_RECO_PTH_45p0_80p0_cat2_2023_13TeV,pdfindex_RECO_PTH_80p0_120p0_cat0_2023_13TeV,\
pdfindex_RECO_PTH_80p0_120p0_cat1_2023_13TeV,pdfindex_RECO_PTH_80p0_120p0_cat2_2023_13TeV"

combineTool.py -M MultiDimFit ../datacards_powheg/Datacard_PTH_2023.root --freezeParameters MH -m 125 -n .firstStep \
  --cminDefaultMinimizerStrategy=0 --saveWorkspace \
  --X-rtd MINIMIZER_freezeDisassociatedParams --X-rtd MINIMIZER_multiMin_hideConstants \
  --X-rtd MINIMIZER_multiMin_maskConstraints --X-rtd MINIMIZER_multiMin_maskChannels=2 \
  --setParameters r_PTH_0p0_15p0=1,r_PTH_15p0_30p0=1,r_PTH_30p0_45p0=1,r_PTH_45p0_80p0=1,r_PTH_80p0_120p0=1,r_PTH_120p0_200p0=1,r_PTH_200p0_350p0=1,r_PTH_350p0_10000p0=1 \
  --saveFitResult --floatOtherPOIs 1 --saveSpecifiedIndex=${pdfindex} -D ../combined_toys_Bonly.root:toys/toy_1 \
  --job-mode slurm --sub-opts='+JobFlavour="tomorrow"' --dry-run

pdfIdx=$(root -l -q 'checkPdfIdx.C("higgsCombine.firstStep.MultiDimFit.mH125.root")')
# Remove "Processing checkPdfIdx.C... " from the beginning
pdfIdx=$(echo "$pdfIdx" | awk -F'X' '{print $2}')
# Remove the last comma
pdfIdx="${pdfIdx%,}"
echo ${pdfIdx}



combine ../datacards_powheg/Datacard_PTH_2023.root --freezeParameters MH --cminDefaultMinimizerStrategy=0 --saveWorkspace --X-rtd MINIMIZER_freezeDisassociatedParams --X-rtd MINIMIZER_multiMin_hideConstants \
  --X-rtd MINIMIZER_multiMin_maskConstraints --X-rtd MINIMIZER_multiMin_maskChannels=2 \
  --setParameters MH=125,r_PTH_0p0_15p0=1,r_PTH_15p0_30p0=1,r_PTH_30p0_45p0=1,r_PTH_45p0_80p0=1,r_PTH_80p0_120p0=1,r_PTH_120p0_200p0=1,r_PTH_200p0_350p0=1,r_PTH_350p0_10000p0=1 \
  --saveFitResult --floatOtherPOIs 1 --toysFile=/work/atarabin/handmadeToys/combinedToys/combined_toys_Bonly_1000_1999.root -M MultiDimFit -m 125 -n .firstStep
