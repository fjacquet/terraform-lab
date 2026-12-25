#!/bin/bash
#SBATCH --job-name=hello
#SBATCH --nodes=5
#SBATCH --ntasks-per-node=2
#SBATCH --output=hello-%j.out

# /shared is NFS-shared, so the binary compiled on the login is visible on every node.
# Submit from /shared too: the job output file is written on the first node, in the submission directory.
mpirun /shared/hello
