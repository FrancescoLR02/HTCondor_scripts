import os
import argparse
import stat

parser = argparse.ArgumentParser()
parser.add_argument("--input_d", required=True)
parser.add_argument("--output_d", required=True)
parser.add_argument("--process", required=True)
args = parser.parse_args()

# Setup directories
submit_dir = "submit_GENSIMRAW_" + args.process
log_dir = "log_GENSIMRAW_" + args.process
os.makedirs(submit_dir, exist_ok=True)
os.makedirs(log_dir, exist_ok=True)

# Get list of root files
list_f = [f for f in os.listdir(args.input_d) if f.endswith('.root')]

if not list_f:
    print(f"Error: No .root files found in {args.input_d}")
    exit(1)

# ---------------------------------------------------------
# 1. Create the input text file list
# ---------------------------------------------------------
list_file_path = os.path.join(submit_dir, "input_list.txt")
with open(list_file_path, "w") as f:
    for item in list_f:
        f.write(item + "\n")

# ---------------------------------------------------------
# 2. Create ONE Executable Shell Script
# ---------------------------------------------------------
sh_script_path = os.path.join(submit_dir, "hello_world.sh")
with open(sh_script_path, "w") as exe_file:
    exe_file.write('#!/bin/bash \n')
    exe_file.write('INPUT_FILENAME=$1 \n')
    exe_file.write('PROC_ID=$2 \n\n')
    
    exe_file.write('source /cvmfs/cms.cern.ch/cmsset_default.sh \n')
    exe_file.write('cd /eos/user/f/flarover/HSCP_2025/Simulation/HSCP/CMSSW_14_0_18/src/condor \n')
    exe_file.write('eval `scramv1 runtime -sh` \n')
    
    # Go to the local worker node storage
    exe_file.write('cd $_CONDOR_SCRATCH_DIR \n\n')
    
    exe_file.write('export CONDOR_INPUT_FILE="' + args.input_d + '/${INPUT_FILENAME}" \n')
    exe_file.write('export TMP_OUTPUT="$_CONDOR_SCRATCH_DIR/my_output.root" \n')
    exe_file.write('export CONDOR_OUTPUT_FILE="$TMP_OUTPUT" \n\n')
    
    # ---> THE MAGIC STEP: Download the 70MB config from EOS directly
    exe_file.write('echo "Downloading 70MB config from EOS..." \n')
    exe_file.write('xrdcp -f root://eosuser.cern.ch//eos/user/f/flarover/config/run_GENSIMRAW.py . \n\n')
    
    # Run the config locally and silently
    exe_file.write('echo "Running cmsRun..." \n')
    exe_file.write('cmsRun run_GENSIMRAW.py \n\n')
    
    # Copy output back to EOS
    exe_file.write('echo "Copying root file back to EOS..." \n')
    exe_file.write('xrdcp -f $TMP_OUTPUT root://eosuser.cern.ch/' + args.output_d + '/GENSIMRAW_${PROC_ID}.root \n')
    
    # Clean up the giant config file to save node space
    exe_file.write('rm run_GENSIMRAW.py \n')


# Make the bash script executable
os.chmod(sh_script_path, os.stat(sh_script_path).st_mode | stat.S_IEXEC)

# ---------------------------------------------------------
# 3. Create ONE Condor Submission File
# ---------------------------------------------------------
sub_file_path = "submission_GENSIMRAW_" + args.process + ".sub"
with open(sub_file_path, "w") as sub_file:
    sub_file.write('executable            = ' + sh_script_path + ' \n')
    
    # Pass the variables to the bash script (Matches $1 and $2 above)
    sub_file.write('arguments             = $(input_file) $(ProcId) \n')
    
    # ---> THE FIX: Send standard output and error to the void so AFS doesn't crash
    sub_file.write('output                = ' + log_dir + '/hello.$(ProcId).out \n')
    sub_file.write('error                 = ' + log_dir + '/hello.$(ProcId).err \n')
    
    # ---> KEEP this on AFS. HTCondor needs it, and it's very small.
    sub_file.write('log                   = ' + log_dir + '/hello.$(ProcId).log \n')
    
    sub_file.write('+JobFlavour           = "tomorrow" \n')
    sub_file.write('+AccountingGroup      = "group_u_CMST3.all" \n\n')
    
    # The Magic Loop: Reads the text file line by line
    sub_file.write('queue input_file from ' + list_file_path + ' \n')

print(f"Successfully generated configuration for {len(list_f)} jobs.")
print(f"Run: condor_submit {sub_file_path}")


