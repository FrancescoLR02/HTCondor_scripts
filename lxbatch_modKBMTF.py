import os
from pathlib import Path


#input_dir = '/eos/user/f/flarover/DATA/RawLumiSections/'
input_dir = '/eos/cms/store/group/cmst3/group/slowmuons/AnalysisHSCP2025_Francesco/CRAB_DATA/L1ScoutingSelection/crab_DY_ScoutingSelection_2025_398632_903/260911_081702/0000'
output_dir = '/eos/user/f/flarover/DATA/Drell-Yan/L1_Drell-Yan/Data'
# exe_script = '/eos/user/f/flarover/HSCP_2025/reKBMTF/CMSSW_15_0_10/src/L1TriggerScouting/Utilities/python/SelectionStream2025/kbmtFlatTableProducerSelection_cfg.py'

#output_dir = '/eos/user/f/flarover/DATA/SmallAnalysis/modKBMTF'
#exe_script = '/eos/user/f/flarover/HSCP_2025/modKBMTF/CMSSW_15_0_10/src/L1TriggerScouting/Utilities/python/kbmtFlatTableProducerSlow_cfg.py'
exe_script = '/eos/user/f/flarover/HSCP_2025/HSCPanalysis/CMSSW_15_0_10/src/L1ScoutingAnalysisRDataFrame/NtupleAnalyzer/scripts/FinalSelection_Zmumu.py'


xrootd_prefix = "root://eosuser.cern.ch/"

os.makedirs(output_dir, exist_ok=True)

workdir = "condor_DY_data"
os.makedirs(f"{workdir}/logs", exist_ok=True)

#
# Build filelist
#
filelist = f"{workdir}/filelist.txt"

with open(filelist, "w") as fl:
    inputFiles = sorted(Path(input_dir).glob("*.root"))
    for i, infile in enumerate(inputFiles):
        input_xrd = f"{xrootd_prefix}{infile}"
        output_xrd = f"{xrootd_prefix}{output_dir}/file_{i}.root"
        local_name = f"file_{i}.root"
        fl.write(f"{input_xrd} {output_xrd} {local_name}\n")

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

+JobFlavour = "workday"
+AccountingGroup = "group_u_CMST3.all"

queue inFile,outFile,local from {filelist}
""")

print(f"Submitting {len(inputFiles)} jobs")
os.system(f"condor_submit {submit}")