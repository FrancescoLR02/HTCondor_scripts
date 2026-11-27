import os

# Define input and output directories
input_dir = '/eos/user/f/flarover/DATA/AnalysisHSCP/reKBMTF/BeforeDupRemove/395510_750_5'
output_dir = '/eos/user/f/flarover/DATA/AnalysisHSCP/reKBMTF/SplitDupRemove/395510_750_5/'
exe_script = '/eos/user/f/flarover/HSCP_2025/HSCPanalysis/CMSSW_15_0_10/src/L1ScoutingAnalysisRDataFrame/NtupleAnalyzer/scripts/RemoveDuplicate.exe'

xrootd_prefix = "root://eosuser.cern.ch/"

#eos_log_dir = "root://eosuser.cern.ch//eos/user/f/flarover/condorLogs/"

# Create logs directory
os.makedirs("logs", exist_ok=True)

# ---------------------------------------------------------
# 1. Create filelist.txt
# ---------------------------------------------------------
with open("filelist.txt", "w") as fl:
    for input_file in sorted(os.listdir(input_dir)):
        if not input_file.endswith(".root"):
            continue

        input_path = f"{xrootd_prefix}{os.path.join(input_dir, input_file)}"
        output_path = f"{xrootd_prefix}{os.path.join(output_dir, input_file)}"

        fl.write(f"{input_path} {output_path}\n")

# ---------------------------------------------------------
# 2. Create a single wrapper script
# ---------------------------------------------------------
wrapper_script = "wrapper.sh"

with open(wrapper_script, "w") as wf:
    wf.write(f"""#!/bin/bash

set -x

INPUTFILE="$1"
OUTPUTFILE="$2"

echo "Input  : $INPUTFILE"
echo "Output : $OUTPUTFILE"

echo "Setting up CMS environment from EOS..."
source /cvmfs/cms.cern.ch/cmsset_default.sh

cd /eos/user/f/flarover/HSCP_2025/HSCPanalysis/CMSSW_15_0_10/src
eval `scramv1 runtime -sh`
cd $_CONDOR_SCRATCH_DIR

echo "Running exe..."
{exe_script} "$INPUTFILE" temp.root
EXE_EXITCODE=$?

if [ $EXE_EXITCODE -ne 0 ]; then
    echo "Executable failed with exit code $EXE_EXITCODE"
    exit $EXE_EXITCODE
fi

echo "Transferring file back to EOS..."
xrdcp -f temp.root "$OUTPUTFILE"
XRDCP_EXITCODE=$?

# Clean up
rm temp.root

echo "Final Exit code = $XRDCP_EXITCODE"
exit $XRDCP_EXITCODE
""")

os.chmod(wrapper_script, 0o755)

# ---------------------------------------------------------
# 3. Create a single HTCondor submit file
# ---------------------------------------------------------
submit_file = "submit_all.sub"
# output = logs/job_$(ClusterId)_$(ProcId).out
# error  = logs/job_$(ClusterId)_$(ProcId).err
# log    = logs/job_$(ClusterId).log

with open(submit_file, "w") as sf:
    sf.write(f"""universe   = vanilla
executable = {wrapper_script}

arguments = "$(inFile) $(outFile)"


+JobFlavour = "espresso"
+AccountingGroup = "group_u_CMST3.all"

queue inFile,outFile from filelist.txt
""")

# ---------------------------------------------------------
# 4. Submit Jobs
# ---------------------------------------------------------
print("Submitting jobs...")
os.system(f"condor_submit {submit_file}")
print("All jobs successfully submitted from AFS!")