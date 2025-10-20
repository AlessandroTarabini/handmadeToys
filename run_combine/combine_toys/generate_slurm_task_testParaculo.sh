#!/bin/bash
# First step: Perform an asimov best-fit with r=1 and save the workspace (using —saveWorkspace).
# Second step: Throw the toys with the GenerateOnly command from this postfit workspace i.e. using the best-fit background model parameters with signal injected (--snapshotName MultiDimFit -d higgsCombine.(output_name).root).
# Third step: Fit these, again using the postfit workspace.

# Script to generate slurm_combine_task.sh with batched processing of toys
# Usage: ./generate_slurm_task_batched.sh <toys_directory>
# Example: ./generate_slurm_task_batched.sh /work/atarabin/handmadeToys/combinedToys
# Usage: ./generate_slurm_task.sh <number_of_toys>

# Check if toys directory is provided
if [ $# -lt 1 ]; then
    echo "Usage: $0 <start_seed> <num_toys>"
    echo "Example: $0 0 1000"
    exit 1
fi

START_SEED=$1
echo "Start seed: $START_SEED"
NUM_TOYS=$2
echo "Number of toys: $NUM_TOYS"
END_SEED=$((START_SEED + NUM_TOYS))
echo "End seed: $END_SEED"


# Create the slurm task script
cat > "slurm_combine_task_testParaculo_$START_SEED.sh" << EOF
#!/bin/bash
ulimit -s unlimited
set -e
cd /work/atarabin/combine_v10/CMSSW_14_1_0_pre4/src
export SCRAM_ARCH=el9_amd64_gcc12
source /cvmfs/cms.cern.ch/cmsset_default.sh
eval \`scramv1 runtime -sh\`

EOF

i=0
for seed in $(seq $START_SEED $END_SEED); do

    cat >> "slurm_combine_task_testParaculo_$START_SEED.sh" << EOL    
if [ \${SLURM_ARRAY_TASK_ID} -eq $i ]; then

    mkdir -p /scratch/\$USER/\${SLURM_JOB_ID}_\${SLURM_ARRAY_TASK_ID}
    export TMPDIR=/scratch/\$USER/\${SLURM_JOB_ID}_\${SLURM_ARRAY_TASK_ID}
    cd /scratch/\$USER/\${SLURM_JOB_ID}_\${SLURM_ARRAY_TASK_ID}

    mkdir output_${seed}
    cd output_${seed}

    combine /work/atarabin/handmadeToys/datacards_powheg/Datacard_PTH_2023.root \\
        -M MultiDimFit \\
        --cminDefaultMinimizerStrategy=0 \\
        --saveWorkspace \\
        --X-rtd MINIMIZER_freezeDisassociatedParams --X-rtd MINIMIZER_multiMin_hideConstants --X-rtd MINIMIZER_multiMin_maskConstraints --X-rtd MINIMIZER_multiMin_maskChannels=2 \\
        --setParameters MH=125,r_PTH_0p0_15p0=1,r_PTH_15p0_30p0=1,r_PTH_30p0_45p0=1,r_PTH_45p0_80p0=1,r_PTH_80p0_120p0=1,r_PTH_120p0_200p0=1,r_PTH_200p0_350p0=1,r_PTH_350p0_10000p0=1 \\
        --floatOtherPOIs 1 \\
        --freezeParameters MH \\
        -m 125 \\
        --algo singles \\
        --robustFit 1 \\
        -n .firstFit \\
        -t 1 --seed 10000000

    combine higgsCombine.firstFit.MultiDimFit.mH125.10000000.root \\
        --snapshotName MultiDimFit \\
        --saveToys \\
        -M MultiDimFit \
        --cminDefaultMinimizerStrategy=0 \\
        --saveWorkspace \\
        --X-rtd MINIMIZER_freezeDisassociatedParams --X-rtd MINIMIZER_multiMin_hideConstants --X-rtd MINIMIZER_multiMin_maskConstraints --X-rtd MINIMIZER_multiMin_maskChannels=2 \\
        --setParameters MH=125,r_PTH_0p0_15p0=1,r_PTH_15p0_30p0=1,r_PTH_30p0_45p0=1,r_PTH_45p0_80p0=1,r_PTH_80p0_120p0=1,r_PTH_120p0_200p0=1,r_PTH_200p0_350p0=1,r_PTH_350p0_10000p0=1 \\
        --setParameterRanges r_PTH_350p0_10000p0=-30,30 \\
        --saveFitResult \\
        --floatOtherPOIs 1 \\
        --freezeParameters MH \\
        -m 125 \\
        --algo singles \\
        --robustFit 1 \\
        --seed $seed -t 1 \\
        -n .fitToy 

    cd ..
    xrdcp -r output_${seed} root://t3dcachedb03.psi.ch//pnfs/psi.ch/cms/trivcat/store/user/atarabin/handmadeToys/combine_toys_testParaculo/
    rm -r output_${seed}

    # cleaning of temporary working dir after job is completed:
    rm  -rf /scratch/\$USER/\${SLURM_JOB_ID}_\${SLURM_ARRAY_TASK_ID}
fi

EOL
    i=$((i+1))
done


cat > "slurm_combine_task_testParaculo_$START_SEED.slurm" << EOL
#!/bin/bash
#SBATCH -p standard
#SBATCH --job-name=combine_toys
#SBATCH --account=t3
#SBATCH --output=/dev/null
#SBATCH --error=logs/toy_%A_%a/combine_task.%A_%a.err
#SBATCH --array=0-$((NUM_TOYS-1))
#SBATCH --mem=5G


# Run the task script
sh slurm_combine_task_$START_SEED.sh
EOL

echo "SLURM files generated successfully!"
echo "Generated files:"
echo "  - slurm_combine_task_$START_SEED.sh (executable script)"
echo "  - slurm_combine_task_$START_SEED.slurm (SLURM batch script)"
echo "  - logs/ directory with subdirectories for each task"
echo ""
echo "To submit the job array, run:"
echo "  sbatch slurm_combine_task_$START_SEED.slurm"
echo ""
echo "To check job status:"
echo "  squeue -u \$USER"
echo ""
echo "To cancel all jobs:"
echo "  scancel -u \$USER"
