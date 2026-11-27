#!/usr/bin/env python3
import os
from pathlib import Path

# ----------------------------------------------------------------------
# modKBMTF DATA : stage1 = FinalSelection skim, stage2 = duplicate removal
# One Condor job per input file, both stages chained in the same job.
# ----------------------------------------------------------------------

RESUME    = False    # skip files whose final (dup-removed) output already exists
KEEP_SKIM = False    # also stage out the intermediate skim (pre dup removal)

ANA_CMSSW  = "/eos/user/f/flarover/HSCP_2025/HSCPanalysis/CMSSW_15_0_10/src"
ANA_SCRIPT = f"{ANA_CMSSW}/L1ScoutingAnalysisRDataFrame/NtupleAnalyzer/scripts/ModFinalSelection_SlowData.py"
#ANA_SCRIPT = f"{ANA_CMSSW}/L1ScoutingAnalysisRDataFrame/NtupleAnalyzer/scripts/FinalSelection_SlowData.py"
#ANA_SCRIPT = f"{ANA_CMSSW}/L1ScoutingAnalysisRDataFrame/NtupleAnalyzer/scripts/ModFinalSelection_ZmumuKBMTF.py"
#ANA_SCRIPT = f"{ANA_CMSSW}/L1ScoutingAnalysisRDataFrame/NtupleAnalyzer/scripts/FinalSelection_Zmumu.py"
#ANA_SCRIPT = f"{ANA_CMSSW}/L1ScoutingAnalysisRDataFrame/NtupleAnalyzer/scripts/ObservablesDistribution.py"


DUP_EXE = f"{ANA_CMSSW}/L1ScoutingAnalysisRDataFrame/NtupleAnalyzer/scripts/RemoveDuplicate.exe"
#DUP_EXE = ""   # no duplicate removal: the skim becomes the final output

I_LIST = [0, 1, 2, 3, 4]


INPUT_TPL = "/eos/cms/store/group/cmst3/group/slowmuons/AnalysisHSCP2025_Francesco/CRAB_DATA/L1ScoutingSelection/crab_modKBMTF_MissAlign_ScoutingSelection_2025_395343_445/261101_162454/000{i}"
#INPUT_TPL = "/eos/cms/store/group/cmst3/group/slowmuons/AnalysisHSCP2025_Francesco/CRAB_DATA/L1ScoutingSelection/crab_modKBMTF_ScoutingSelection_2025_398632_903/260902_143257/000{i}"
#SKIM_TPL  = "/eos/user/f/flarover/DATA/AnalysisHSCP/modKBMTF/eLossBeforeDupRemove/398369_517_{i}"

#FINAL_TPL = "/eos/user/f/flarover/DATA/AnalysisHSCP/modKBMTF/SKIM_398632_903/SKIM"
FINAL_TPL = "/eos/user/f/flarover/DATA/AnalysisHSCP/modKBMTF/DATA_misalignment/395343_445_{i}/"

XRD     = "root://eosuser.cern.ch/"
WORKDIR = "condor_chain_data"
FLAVOUR = "espresso"
# ----------------------------------------------------------------------

os.makedirs(WORKDIR, exist_ok=True)
os.makedirs(f"{WORKDIR}/logs", exist_ok=True)

filelist = f"{WORKDIR}/filelist.txt"
njobs = 0

with open(filelist, "w") as fl:

    for i in I_LIST:

        input_dir = INPUT_TPL.format(i=i)
        final_dir = FINAL_TPL.format(i=i)
        os.makedirs(final_dir, exist_ok=True)
        if KEEP_SKIM:
            skim_dir = SKIM_TPL.format(i=i)
            os.makedirs(skim_dir, exist_ok=True)

        for infile in sorted(Path(input_dir).glob("*.root")):

            name = infile.name

            if RESUME and os.path.exists(f"{final_dir}/{name}"):
                continue

            skim_out = f"{XRD}{skim_dir}/{name}" if KEEP_SKIM else "NONE"

            fl.write(
                f"{XRD}{infile} "
                f"{skim_out} "
                f"{XRD}{final_dir}/{name} "
                f"{name}\n"
            )
            njobs += 1

#
# Wrapper : stage 1 + stage 2 in one job (same CMSSW release, env sourced once)
#
wrapper = f"{WORKDIR}/wrapper.sh"

with open(wrapper, "w") as wf:
    wf.write(f"""#!/bin/bash

set -x

INPUT_XRD="$1"
SKIM_XRD="$2"
FINAL_XRD="$3"
NAME="$4"

SKIM_LOCAL="skim_$NAME"
FINAL_LOCAL="clean_$NAME"

source /cvmfs/cms.cern.ch/cmsset_default.sh

cd {ANA_CMSSW} || exit 91
eval `scramv1 runtime -sh`

cd $_CONDOR_SCRATCH_DIR || exit 90

# ---------------- stage 1 : final selection -> skim --------------------
python3 {ANA_SCRIPT} "$INPUT_XRD" "$SKIM_LOCAL"
RC1=$?

if [ $RC1 -ne 0 ] || [ ! -f "$SKIM_LOCAL" ]; then
    echo "STAGE1 FAILED (rc=$RC1)"
    exit 101
fi

# keep the intermediate skim on EOS (optional)
RCCP1=0
if [ "$SKIM_XRD" != "NONE" ]; then
    xrdcp -f "$SKIM_LOCAL" "$SKIM_XRD"
    RCCP1=$?
fi

# ---------------- stage 2 : duplicate removal -> final -----------------
# ---------------- stage 2 : duplicate removal -> final -----------------
DUP_EXE="{DUP_EXE or ''}"

if [ -n "$DUP_EXE" ]; then
    "$DUP_EXE" "$SKIM_LOCAL" "$FINAL_LOCAL"
    RC2=$?
    if [ $RC2 -ne 0 ] || [ ! -f "$FINAL_LOCAL" ]; then
        echo "STAGE2 FAILED (rc=$RC2)"
        rm -f "$SKIM_LOCAL"
        exit 102
    fi
else
    echo "No DUP_EXE given, skipping duplicate removal"
    mv "$SKIM_LOCAL" "$FINAL_LOCAL"
fi

xrdcp -f "$FINAL_LOCAL" "$FINAL_XRD"
RCCP2=$?

rm -f "$SKIM_LOCAL" "$FINAL_LOCAL"

if [ $RCCP1 -ne 0 ] || [ $RCCP2 -ne 0 ]; then
    echo "STAGEOUT FAILED (skim=$RCCP1 final=$RCCP2)"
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

arguments  = "$(inFile) $(skimOut) $(finalOut) $(name)"

should_transfer_files = NO

# output = {WORKDIR}/logs/job_$(ClusterId)_$(ProcId).out
# error  = {WORKDIR}/logs/job_$(ClusterId)_$(ProcId).err
# log    = {WORKDIR}/logs/job_$(ClusterId).log

+JobFlavour      = "{FLAVOUR}"
+AccountingGroup = "group_u_CMST3.all"

queue inFile,skimOut,finalOut,name from {filelist}
""")

if njobs == 0:
    print("Nothing to do (all outputs already present, or empty input dir)")
else:
    print(f"Submitting {njobs} chained jobs from {len(I_LIST)} folders: {I_LIST}")
    os.system(f"condor_submit {submit}")