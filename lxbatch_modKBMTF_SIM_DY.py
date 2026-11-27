import os
from pathlib import Path

exe_script = "/eos/user/f/flarover/HSCP_2025/modKBMTF/CMSSW_15_0_10/src/L1TriggerScouting/Utilities/python/kbmtFlatTableProducerSimulation_cfg.py"

input_dir = f"/eos/cms/store/group/cmst3/group/slowmuons/AnalysisHSCP2025_Francesco/RECOUSER/Zmumu"
output_dir = f"/eos/user/f/flarover/DATA/AnalysisHSCP/modKBMTF/Zmumu/KalmanFilterOut"

os.makedirs(output_dir, exist_ok=True)

workdir = f"condor_DY"
os.makedirs(workdir, exist_ok=True)
os.makedirs(f"{workdir}/logs", exist_ok=True)

#
# Build filelist
#
filelist = f"{workdir}/filelist.txt"

with open(filelist, "w") as fl:

    inputFiles = sorted(Path(input_dir).glob("*.root"))

    for i, infile in enumerate(inputFiles):

        input_xrd = (
            f"root://eosuser.cern.ch/"
            f"{infile}"
        )

        output_xrd = (
            f"root://eosuser.cern.ch/"
            f"{output_dir}/file_{i}.root"
        )

        local_name = f"file_{i}.root"

        fl.write(
            f"{input_xrd} {output_xrd} {local_name}\n"
        )

#
# Single wrapper
#
wrapper = f"{workdir}/wrapper.sh"

with open(wrapper, "w") as wf:
    wf.write(f"""#!/bin/bash

set -x

INPUTFILE="$1"
OUTPUTFILE="$2"
LOCALFILE="$3"

source /cvmfs/cms.cern.ch/cmsset_default.sh

cd /eos/user/f/flarover/HSCP_2025/modKBMTF/CMSSW_15_0_10/src

eval `scramv1 runtime -sh`

cd $_CONDOR_SCRATCH_DIR

cmsRun {exe_script} \\
inputFiles="$INPUTFILE" \\
outputFile="$LOCALFILE"

CMS_EXIT_CODE=$?

if [ $CMS_EXIT_CODE -eq 0 ]; then

xrdcp -f "$LOCALFILE" "$OUTPUTFILE"

XRDEXIT=$?

if [ $XRDEXIT -eq 0 ]; then
    rm -f "$LOCALFILE"
fi

fi

exit $CMS_EXIT_CODE
""")

os.chmod(wrapper, 0o755)

#
# Single submit file
#
submit = f"{workdir}/submit.sub"

with open(submit, "w") as sf:
    sf.write(f"""
universe = vanilla

executable = {wrapper}

arguments = "$(inFile) $(outFile) $(local)"

should_transfer_files = NO


output = {workdir}/logs/job_$(ClusterId)_$(ProcId).out
error  = {workdir}/logs/job_$(ClusterId)_$(ProcId).err
log    = {workdir}/logs/job_$(ClusterId).log

+JobFlavour = "longlunch"
+AccountingGroup = "group_u_CMST3.all"

queue inFile,outFile,local from {filelist}
""")

print(f"Submitting")

os.system(f"condor_submit {submit}")