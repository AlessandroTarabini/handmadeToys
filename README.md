# Handmade toys for Higgs to Gamma Gamma
These are a series of scripts to produce and fit handmade toys.

## Datacards
The datacard is in the corresponding folder ```datacards_powheg```. These are all 2023postBPix datacards
* ```Datacard_PTH_2023.root``` and ```Datacard_PTH_2023.txt```: Baseline; this is the datacard made by Nico with POWHEG and only ggH.
* ```Datacard_PTH_2023_LargerLumi.root``` and  ```Datacard_PTH_2023_LargerLumi.txt```: in this set the lumi of the signal process is scaled to 40 fb-1, it was used for a test. 
* ```Datacard_PTH_2023_mask.root```: this is the workspace with the masking flags activated, it is obtined running ```t2w_mask.sh```.  
* ```t2w.sh```: general command to run t2w.

## Make toys
We generate the B-only and S-only toys indipendently.
```
sh run_Bonly.sh
python3 toy_Sonly.py
```
After having the S-only and B-toys, they should be merged together. It is more efficient to submit the code on slurm:
```
sh generate_slurm_task_combineToys.sh <number_of_toys> [batch_size]
```
For instance: ```generate_slurm_task_combineToys.sh 50000 1000```. The first number is the number of toys generated in the two previous steps, the second number is the batch size. Try to keep the number of jobs to submit ```number_of_toys/batch_size``` limited. 

[TODO] Having the entire chain of generation for the toys on slurm

## Fit
All the scripts for the fitting part are in the folder ```run_combine```. The fit is done with combine and it should be submitted on slurm:
```
sh generate_slurm_task.sh <path_to_the_toys>
```
For instance: ```sh generate_slurm_task.sh /work/atarabin/handmadeToys/combinedToys```. The S+B toys are stored in different files, here we submit one job per file, and in each job we loop over all the toys contained in the corresponding file.

Once the fits are done, we should check the ones that failed:
```
python check_multidimfit_failures.py
```
After this, the notebook ```toys.ipynb``` can be run to inspect the outputs.


## Fit with combine toys



## Miscellanea
```compareToys.py``` is a script to compare the normalisation contained in the workspace and the one from our customised toys.

```plotToys.py``` is a simple script to plot the toys, it should be manually changed to plot what is desired.

```run_combine/check_multidimfit_failures.py``` is a script to script to compare parameter values from two different setups (=two different folders). It checks for multidimfit.firstStep.root files and compares parameter values from the limit TTree.