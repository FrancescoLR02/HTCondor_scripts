#!/usr/bin/env python3
import os
from pathlib import Path

# ---------------------------------------------------------------------
RESUME = False          # skip files whose final skim already exists

FOLDERS = ["SIM_0", "SIM_1", "SIM_2", "SIM_3", "SIM_4", "SIM_5"]


#PROD_CMSSW = "/eos/user/f/flarover/HSCP_2025/modKBMTF/CMSSW_15_0_10/src"
PROD_CMSSW = "/eos/user/f/flarover/HSCP_2025/modKBMTF/CMSSW_15_0_10/src"
PROD_CFG   = f"{PROD_CMSSW}/L1TriggerScouting/Utilities/python/kbmtFlatTableProducerSimulation_cfg.py"

ANA_CMSSW  = "/eos/user/f/flarover/HSCP_2025/HSCPanalysis/CMSSW_15_0_10/src"
ANA_SCRIPT = f"{ANA_CMSSW}/L1ScoutingAnalysisRDataFrame/NtupleAnalyzer/scripts/ModFinalSelection_ZmumuKBMTF.py"
#ANA_SCRIPT = f"{ANA_CMSSW}/L1ScoutingAnalysisRDataFrame/NtupleAnalyzer/scripts/FinalSelection_Zmumu.py"


IN_TPL = "/eos/cms/store/group/cmst3/group/slowmuons/AnalysisHSCP2025_Francesco/RECOUSER/Zmumu"
#NTUPLE_TPL = "/eos/user/f/flarover/DATA/AnalysisHSCP/modKBMTF/ZmumuMisalignment/MisalignmentNotApplied/"
SKIM_TPL   = "/eos/user/f/flarover/DATA/AnalysisHSCP/modKBMTF/ZmumuMisalignment/MisalignmentApplied/"
#SKIM_TPL   = "/eos/user/f/flarover/DATA/Drell-Yan/L1_Drell-Yan/Sim"

# NTUPLE_TPL = "/eos/user/f/flarover/test/Zmumu/KFO"
# SKIM_TPL   = "/eos/user/f/flarover/test/Zmumu/Skim"

XRD = "root://eosuser.cern.ch/"
WORKDIR = "condor_chain"
# ----------------------------------------------------------------------

os.makedirs(WORKDIR, exist_ok=True)
os.makedirs(f"{WORKDIR}/logs", exist_ok=True)

filelist = f"{WORKDIR}/filelist.txt"
njobs = 0

with open(filelist, "w") as fl:

    for folder in FOLDERS:

        input_dir  = f"{IN_TPL}/{folder}"
        #ntuple_dir = f"{NTUPLE_TPL}/{folder}"
        skim_dir   = f"{SKIM_TPL}/{folder}"

        #os.makedirs(ntuple_dir, exist_ok=True)
        os.makedirs(skim_dir,   exist_ok=True)

        for i, infile in enumerate(sorted(Path(input_dir).glob("*.root"))):

            local_name = f"file_{i}.root"

            if RESUME and os.path.exists(f"{skim_dir}/{local_name}"):
                continue

            fl.write(
                f"{XRD}{infile} "
                #f"{XRD}{ntuple_dir}/{local_name} "
                f"{XRD}{skim_dir}/{local_name} "
                f"{local_name}\n"
            )
            njobs += 1

#
# Wrapper: stage 1 + stage 2 in one job, each in its own subshell
#
wrapper = f"{WORKDIR}/wrapper.sh"

with open(wrapper, "w") as wf:
    wf.write(f"""#!/bin/bash

set -x

INPUT_XRD="$1"
SKIM_XRD="$2"
NAME="$3"

NTUPLE_LOCAL="ntuple_$NAME"
SKIM_LOCAL="skim_$NAME"

source /cvmfs/cms.cern.ch/cmsset_default.sh

cd $_CONDOR_SCRATCH_DIR || exit 90

# ---------------- stage 1 : modKBMTF emulator -> ntuple ----------------
(
    cd {PROD_CMSSW} || exit 91
    eval `scramv1 runtime -sh`
    cd $_CONDOR_SCRATCH_DIR || exit 91

    cmsRun {PROD_CFG} \\
        inputFiles="$INPUT_XRD" \\
        outputFile="$NTUPLE_LOCAL"
)
RC1=$?

if [ $RC1 -ne 0 ] || [ ! -f "$NTUPLE_LOCAL" ]; then
    echo "STAGE1 FAILED (rc=$RC1)"
    exit 101
fi

# ---------------- stage 2 : final selection -> skim --------------------
(
    cd {ANA_CMSSW} || exit 92
    eval `scramv1 runtime -sh`
    cd $_CONDOR_SCRATCH_DIR || exit 92

    python3 {ANA_SCRIPT} "$NTUPLE_LOCAL" "$SKIM_LOCAL"
)
RC2=$?

if [ $RC2 -ne 0 ] || [ ! -f "$SKIM_LOCAL" ]; then
    echo "STAGE2 FAILED (rc=$RC2)"
    rm -f "$NTUPLE_LOCAL"
    exit 102
fi

xrdcp -f "$SKIM_LOCAL" "$SKIM_XRD"
RCCP2=$?

rm -f "$NTUPLE_LOCAL" "$SKIM_LOCAL"

if [ $RCCP2 -ne 0 ]; then
    echo "STAGEOUT FAILED (skim=$RCCP2)"
    exit 103
fi

exit 0
""")

os.chmod(wrapper, 0o755)

#
# Submit file
#
submit = f"{WORKDIR}/submit.sub"

with open(submit, "w") as sf:
    sf.write(f"""
universe   = vanilla
executable = {wrapper}

arguments  = "$(inFile) $(skimOut) $(name)"

should_transfer_files = NO

#output = {WORKDIR}/logs/job_$(ClusterId)_$(ProcId).out
#error  = {WORKDIR}/logs/job_$(ClusterId)_$(ProcId).err
#log    = {WORKDIR}/logs/job_$(ClusterId).log

+JobFlavour      = "workday"
+AccountingGroup = "group_u_CMST3.all"

queue inFile,skimOut,name from {filelist}
""")

print(f"Submitting {njobs} chained jobs over {len(FOLDERS)} folders")
os.system(f"condor_submit {submit}")