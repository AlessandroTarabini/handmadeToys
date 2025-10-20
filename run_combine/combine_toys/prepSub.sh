# sh generate_slurm_task_noDiscrete_noSyst.sh 1 4999
# sbatch slurm_combine_task_1.slurm
# sh generate_slurm_task_noDiscrete_noSyst.sh 5001 5000
# sbatch slurm_combine_task_5001.slurm
# sh generate_slurm_task_noDiscrete_noSyst.sh 10001 5000
# sbatch slurm_combine_task_10001.slurm
# sh generate_slurm_task_noDiscrete_noSyst.sh 15001 5000
# sbatch slurm_combine_task_15001.slurm
# sh generate_slurm_task_noDiscrete_noSyst.sh 20001 5000
# sbatch slurm_combine_task_20001.slurm
# sh generate_slurm_task_noDiscrete_noSyst.sh 25001 5000
# sbatch slurm_combine_task_25001.slurm
# sh generate_slurm_task_noDiscrete_noSyst.sh 30001 5000
# sbatch slurm_combine_task_30001.slurm
# sh generate_slurm_task_noDiscrete_noSyst.sh 35001 5000
# sbatch slurm_combine_task_35001.slurm


sh generate_slurm_task_testParaculo.sh 1 4999
sbatch slurm_combine_task_testParaculo_1.slurm
sh generate_slurm_task_testParaculo.sh 5001 5000
sbatch slurm_combine_task_testParaculo_5001.slurm
sh generate_slurm_task_testParaculo.sh 10001 5000
sbatch slurm_combine_task_testParaculo_10001.slurm
