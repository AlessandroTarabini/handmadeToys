#!/bin/bash

# Script to generate slurm_combine_task.sh with specified number of toys and batch size
# Usage: ./generate_slurm_task.sh <number_of_toys> [batch_size]

# Check if number of toys is provided
if [ $# -lt 1 ]; then
    echo "Usage: $0 <number_of_toys> [batch_size]"
    echo "Example: $0 100 10  (100 toys with batch size of 10)"
    echo "Example: $0 100      (100 toys with default batch size of 1)"
    exit 1
fi

NUM_TOYS=$1
BATCH_SIZE=${2:-1}  # Default batch size is 1 if not provided

echo "Number of toys to fit: $NUM_TOYS"
echo "Batch size: $BATCH_SIZE"

# Validate that NUM_TOYS is a positive integer
if ! [[ "$NUM_TOYS" =~ ^[0-9]+$ ]] || [ "$NUM_TOYS" -lt 1 ]; then
    echo "Error: Number of toys must be a positive integer"
    exit 1
fi

# Validate that BATCH_SIZE is a positive integer
if ! [[ "$BATCH_SIZE" =~ ^[0-9]+$ ]] || [ "$BATCH_SIZE" -lt 1 ]; then
    echo "Error: Batch size must be a positive integer"
    exit 1
fi

# Calculate number of batches
NUM_BATCHES=$(( (NUM_TOYS + BATCH_SIZE - 1) / BATCH_SIZE ))
echo "Number of batches: $NUM_BATCHES"

# Remove existing file if it exists to ensure clean overwrite
rm -f "slurm_combineToys_task.sh"
rm -f "slurm_combineToys_task.slurm"

# Create the slurm task script
cat > "slurm_combineToys_task.sh" << EOF
#!/bin/bash
ulimit -s unlimited
set -e
cd /work/atarabin/combine_v10/CMSSW_14_1_0_pre4/src
export SCRAM_ARCH=el9_amd64_gcc12
source /cvmfs/cms.cern.ch/cmsset_default.sh
eval \`scramv1 runtime -sh\`

mkdir -p /scratch/\$USER/\${SLURM_JOB_ID}
export TMPDIR=/scratch/\$USER/\${SLURM_JOB_ID}
cd /scratch/\$USER/\${SLURM_JOB_ID}

    
EOF


# Add combine commands for each batch
for batch in $(seq 0 $((NUM_BATCHES-1))); do
    START_TOY=$((batch * BATCH_SIZE))
    END_TOY=$((START_TOY + BATCH_SIZE - 1))
    # Ensure we don't exceed the total number of toys
    if [ $END_TOY -ge $NUM_TOYS ]; then
        END_TOY=$((NUM_TOYS - 1))
    fi
    
    cat >> "slurm_combineToys_task.sh" << EOL    
if [ \${SLURM_ARRAY_TASK_ID} -eq $batch ]; then
    python3 /work/atarabin/handmadeToys/combineToys_slurm.py --start_toy $START_TOY --end_toy $END_TOY
    xrdcp -r combinedToys_${START_TOY}_${END_TOY}.root root://t3dcachedb03.psi.ch//pnfs/psi.ch/cms/trivcat/store/user/atarabin/handmadeToys/combinedToys_smaller/
    # cleaning of temporary working dir after job is completed:
    rm  -rf /scratch/\$USER/\${SLURM_JOB_ID}

fi
EOL
done

# ## Make folders for logs
# for i in $(seq 1 $NUM_TOYS); do
#     INDEX=$((i-1))
#     mkdir -p logs/toy_${INDEX}
# done


cat > "slurm_combineToys_task.slurm" << EOL
#!/bin/bash
#SBATCH -p short
#SBATCH --job-name=handmade_toys
#SBATCH --account=t3
#SBATCH --output=combinedToys_logs/toy_%A_%a/combine_task.%A_%a.out
#SBATCH --error=combinedToys_logs/toy_%A_%a/combine_task.%A_%a.err
#SBATCH --array=0-$((NUM_BATCHES-1))


# Run the task script
sh slurm_combineToys_task.sh
EOL

echo "SLURM files generated successfully!"
echo "Generated files:"
echo "  - slurm_combineToys_task.sh (executable script)"
echo "  - slurm_combineToys_task.slurm (SLURM batch script)"
echo "  - logs/ directory with subdirectories for each task"
echo ""
echo "To submit the job array, run:"
echo "  sbatch slurm_combineToys_task.slurm"
echo ""
echo "To check job status:"
echo "  squeue -u \$USER"
echo ""
echo "To cancel all jobs:"
echo "  scancel -u \$USER"
