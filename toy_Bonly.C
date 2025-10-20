std::map<std::string, int> list_cat = {
    {"RECO_PTH_0p0_15p0_cat0", 0}, {"RECO_PTH_0p0_15p0_cat1", 1}, {"RECO_PTH_0p0_15p0_cat2", 2},
    {"RECO_PTH_120p0_200p0_cat0", 3}, {"RECO_PTH_120p0_200p0_cat1", 4}, {"RECO_PTH_120p0_200p0_cat2", 5},
    {"RECO_PTH_15p0_30p0_cat0", 6}, {"RECO_PTH_15p0_30p0_cat1", 7}, {"RECO_PTH_15p0_30p0_cat2", 8},
    {"RECO_PTH_200p0_350p0_cat0", 9}, {"RECO_PTH_200p0_350p0_cat1", 10}, {"RECO_PTH_200p0_350p0_cat2", 11},
    {"RECO_PTH_30p0_45p0_cat0", 12}, {"RECO_PTH_30p0_45p0_cat1", 13}, {"RECO_PTH_30p0_45p0_cat2", 14},
    {"RECO_PTH_350p0_10000p0_cat0", 15}, {"RECO_PTH_350p0_10000p0_cat1", 16}, {"RECO_PTH_350p0_10000p0_cat2", 17},
    {"RECO_PTH_45p0_80p0_cat0", 18}, {"RECO_PTH_45p0_80p0_cat1", 19}, {"RECO_PTH_45p0_80p0_cat2", 20},
    {"RECO_PTH_80p0_120p0_cat0", 21}, {"RECO_PTH_80p0_120p0_cat1", 22}, {"RECO_PTH_80p0_120p0_cat2", 23}
};

// root -l -b -q 'toy_Bonly.C("/pnfs/psi.ch/cms/trivcat/store/user/niharrin/ntuples/midRun3/samples/2025_07_17_powheg/finalfits/PTJ0/Background/outdir_intermediateAnalysis_PTJ0/CMS-HGG_multipdf_RECO_PTJ0_0p0_30p0_cat0.root")'
std::string getDataHistName(const std::string& filename) {
    // Find "RECO_" in the filename
    size_t recoPos = filename.find("RECO_");
    if (recoPos == std::string::npos) return "";

    // Find the start of the category
    size_t catStart = recoPos + 5; // length of "RECO_"
    // Find the end (before ".root")
    size_t rootPos = filename.rfind(".root");
    if (rootPos == std::string::npos || rootPos <= catStart) return "";

    std::string cat = filename.substr(catStart, rootPos - catStart);
    return "roohist_data_mass_RECO_" + cat;
}

std::string getDataHistName_inclusive(const std::string& filename) {
    // Find "RECO_" in the filename
    size_t recoPos = filename.find("multipdf_");
    if (recoPos == std::string::npos) return "";

    // Find the start of the category
    size_t catStart = recoPos + 9; // length of "multipdf_"
    // Find the end (before ".root")
    size_t rootPos = filename.rfind(".root");
    if (rootPos == std::string::npos || rootPos <= catStart) return "";

    std::string cat = filename.substr(catStart, rootPos - catStart);
    return "roohist_data_mass_" + cat;
}


void toy_Bonly(const char* filename = "file.root", bool plot = false) {

    TFile* file = TFile::Open(filename);
    if (!file || file->IsZombie()) {
        std::cerr << "Cannot open file: " << filename << std::endl;
        return;
    }

    RooWorkspace* ws = (RooWorkspace*)file->Get("multipdf");
    if (!ws) {
        std::cerr << "Cannot find RooWorkspace 'multipdf' in file." << std::endl;
        file->Close();
        return;
    }

    RooRealVar* obs = ws->var("CMS_hgg_mass");
    // obs->setBins(80);
    if (!obs) {
        std::cerr << "Observable CMS_hgg_mass not found in workspace!" << std::endl;
        file->Close();
        return;
    }

    RooMultiPdf* multipdf = nullptr;
    const RooArgSet pdfs = ws->allPdfs();
    TIterator* pdfIt = pdfs.createIterator();
    TObject* pdfObj;
    while ((pdfObj = (TObject*)pdfIt->Next())) {
        if (pdfObj->InheritsFrom("RooMultiPdf")) {
            multipdf = (RooMultiPdf*)pdfObj;
            // std::cout << "Found RooMultiPdf: " << multipdf->GetName() << std::endl;
            break;
        }
    }
    delete pdfIt;
    if (!multipdf) {
        std::cout << "No RooMultiPdf found in workspace." << std::endl;
    }

    RooAbsPdf* pdf = multipdf->getCurrentPdf(); // getCurrentPdf() should be the best fit PDF
    std::cout << "PDF " << pdf->GetName() << std::endl;

    // Extract dataset to repeat the fit to extract the normalisation
    // TODO: fit only the sidebands (should not make a big difference)
    std::string filename_str = filename; 
    std::string dataHistName;
    if (filename_str.find("RECO") != std::string::npos) { // This is for differential observables that have a RECO_ in the filename
        dataHistName = getDataHistName(filename_str);
    } else { // This is for inclusive observables that does not have a RECO_ in the filename
        dataHistName = getDataHistName_inclusive(filename_str);
    }
    // std::cout << "Looking for dataset: " << dataHistName << std::endl;
    RooAbsData* data = ws->data(dataHistName.c_str());
    if (!data) {
        std::cerr << "Cannot find data '" << dataHistName << "' in workspace!" << std::endl;
        file->Close();
        return;
    }

    // Transform our best fit PDF into an extended PDF to extract the normalisation
    RooRealVar* n_yield = new RooRealVar("n_yield", "Fitted yield", 1000, 0, 1e6);
    RooExtendPdf* extPdf = new RooExtendPdf("extPdf", "extended pdf", *pdf, *n_yield);

    extPdf->fitTo(*data, RooFit::Extended(), RooFit::PrintLevel(-1));
    double fitted_yield = n_yield->getVal();
    // std::cout << "Fitted yield: " << fitted_yield << std::endl;

    // Poisson sampling for the overall normalisation
    TRandom3 *rng = new TRandom3();
    
    // Create output ROOT file for toy datasets
    // TFile* outputFile = new TFile(Form("/pnfs/psi.ch/cms/trivcat/store/user/atarabin/handmadeToys/toys_Bonly/toy_Bonly_%s.root", dataHistName.c_str()), "RECREATE");
    TFile* outputFile = new TFile(Form("TEST.root"), "RECREATE");

    RooCategory* categories = new RooCategory("CMS_channel", "CMS_channel", list_cat);

    // return;
    for (int i = 0; i < 1; i++) {
        int nToys = rng->Poisson(fitted_yield);
        // std::cout << "Number of toys: " << nToys << std::endl;

        // Generate toy dataset
        RooDataSet* toyData = pdf->generate(RooArgSet(*obs), nToys);

        // ////////////////////////////////////////////////////////
        // // Make conversion to "binned RooDataSet"
        // RooDataSet* binnedDataSet = new RooDataSet("toy", "toy", 
        //                                           RooArgSet(*obs, *categories), RooFit::WeightVar("_weight_"));
        // // First convert to RooDataHist to get binning
        // RooDataHist* tempHist = new RooDataHist("temp", "temp", RooArgSet(*obs, *categories), *toyData);
        // cout << "----------->" << dataHistName.c_str() << endl;
        
        // // Extract category name from dataHistName and find corresponding index
        // std::string categoryName = dataHistName.substr(dataHistName.find("RECO_"));
        // auto it = list_cat.find(categoryName);
        // int categoryIndex = (it != list_cat.end()) ? it->second : -1;
        // cout << "Category index: " << categoryIndex << endl;
        // if (categoryIndex == -1) {
        //     std::string errorMsg = "Category not found for " + categoryName;
        //     throw std::runtime_error(errorMsg);
        // }
        // categories->setIndex(categoryIndex);
        // // Loop through bins and add bin centers as events
        // for (int i = 0; i < tempHist->numEntries(); i++) {
        //     const RooArgSet* binCenter = tempHist->get(i);
        //     double weight = tempHist->weight();
        //     // Set the observable value to bin center
        //     obs->setVal(((RooRealVar*)binCenter->find(obs->GetName()))->getVal());
        //     // Add to binned dataset with weight
        //     binnedDataSet->add(RooArgSet(*obs, *categories), weight);
        // }
        // // Clean up temporary histogram
        // delete tempHist;
        // ////////////////////////////////////////////////////////

        if (toyData) {
            // std::cout << "Generated toy with " << toyData->numEntries() << " events." << std::endl;

            // Save toy dataset to ROOT file
            toyData->SetName(Form("toy_%d", i));
            toyData->Write();

            if (plot) {
                RooPlot* frame = obs->frame();
                pdf->plotOn(frame, RooFit::LineColor(kBlue), RooFit::Name("pdf"), RooFit::Normalization(toyData->numEntries(), RooAbsReal::NumEvent));
                toyData->plotOn(frame, RooFit::MarkerColor(kBlack), RooFit::Name("toy"));
                TCanvas* c = new TCanvas("c", "PDF and Toy", 800, 600);
                frame->Draw();
                c->SaveAs(Form("plot_toys_Bonly/plot_multipdf_%s_%d.pdf", dataHistName.c_str(), i));
                delete c;
                delete frame;    
            }
            delete toyData;

        } else {
            std::cerr << "Failed to generate toy dataset!" << std::endl;
        }
    }
    
    // Close the output file
    outputFile->Close();
    delete outputFile;
    file->Close();
}