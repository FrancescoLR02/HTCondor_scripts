#!/usr/bin/env python3
import os
from pathlib import Path


#input_dir = '/eos/user/f/flarover/DATA/AnalysisHSCP/modKBMTF/DATA_misalignment/398652_903_7'
#output_dir = '/eos/user/f/flarover/DATA/AnalysisHSCP/modKBMTF/DATA_misalignment/DiagnosticHistograms/398632_903'
input_dir = '/eos/user/f/flarover/DATA/AnalysisHSCP/modKBMTF/HaddSkim'
output_dir = '/eos/user/f/flarover/DATA/AnalysisHSCP/modKBMTF/Classification'

#exe_script = '/eos/user/f/flarover/HSCP_2025/HSCPanalysis/CMSSW_15_0_10/src/L1ScoutingAnalysisRDataFrame/NtupleAnalyzer/scripts/ModSlowAnalysis_classification.exe'
exe_script = '/eos/user/f/flarover/HSCP_2025/HSCPanalysis/CMSSW_15_0_10/src/L1ScoutingAnalysisRDataFrame/NtupleAnalyzer/scripts/ModSlowAnalysis_classification.exe'

CMSSW_SRC = '/eos/user/f/flarover/HSCP_2025/HSCPanalysis/CMSSW_15_0_10/src'

xrootd_prefix = "root://eosuser.cern.ch/"

os.makedirs("logs", exist_ok=True)
os.makedirs(output_dir, exist_ok=True)

# ---------------------------------------------------------
# 1. Build the file list from the input folder
# ---------------------------------------------------------
filelist = "filelist.txt"
njobs = 0
skipped = []

with open(filelist, "w") as fl:

    for infile in sorted(Path(input_dir).glob("*.root")):

        name = infile.name
        #print(name)

        fl.write(
            f"{xrootd_prefix}{infile} "
            f"{xrootd_prefix}{output_dir}/{name} "
            f"{infile.stem}\n"
        )
        njobs += 1

if skipped:
    print("Excluded from the submission:")
    for s in skipped:
        print(f"   {s}")

# ---------------------------------------------------------
# 2. Single wrapper script
# ---------------------------------------------------------
wrapper_script = "wrapper.sh"

with open(wrapper_script, "w") as wf:
    wf.write(f"""#!/bin/bash

set -x

INPUTFILE="$1"
OUTPUTFILE="$2"

echo "Setting up CMS environment from EOS..."
source /cvmfs/cms.cern.ch/cmsset_default.sh

cd {CMSSW_SRC}
eval `scramv1 runtime -sh`
cd $_CONDOR_SCRATCH_DIR

echo "Running analysis..."
{exe_script} "$INPUTFILE" temp.root data_obs
EXE_EXITCODE=$?

if [ $EXE_EXITCODE -ne 0 ] || [ ! -f temp.root ]; then
    echo "Executable failed with exit code $EXE_EXITCODE"
    exit $EXE_EXITCODE
fi

echo "Transferring file back to EOS..."
xrdcp -f temp.root "$OUTPUTFILE"
XRDCP_EXITCODE=$?

rm -f temp.root

echo "Final Exit code = $XRDCP_EXITCODE"
exit $XRDCP_EXITCODE
""")

os.chmod(wrapper_script, 0o755)

# ---------------------------------------------------------
# 3. Single submit file
# ---------------------------------------------------------
submit_file = "submit_all.sub"

with open(submit_file, "w") as sf:
    sf.write(f"""universe   = vanilla
executable = {wrapper_script}

arguments = "$(inFile) $(outFile)"

# output = logs/$(name).out
# error  = logs/$(name).err
# log    = logs/$(name).log

+JobFlavour = "workday"
+AccountingGroup = "group_u_CMST3.all"

queue inFile,outFile,name from {filelist}
""")

# ---------------------------------------------------------
# 4. Submit
# ---------------------------------------------------------
if njobs == 0:
    print("Nothing to do (all outputs already present, or empty input dir)")
else:
    print(f"\nSubmitting {njobs} jobs from {input_dir}")
    os.system(f"condor_submit {submit_file}")