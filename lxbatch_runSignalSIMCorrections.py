#!/usr/bin/env python3
import os

# ---------------------------------------------------------------------
MASSES = [1000, 1500, 2000, 2500, 3000, 3500, 4000, 4500, 5000, 5500, 6000]
RESUME = False          # skip jobs whose output already exists

ANA_CMSSW = "/eos/user/f/flarover/HSCP_2025/HSCPanalysis/CMSSW_15_0_10/src"  
EXE       = f"{ANA_CMSSW}/L1ScoutingAnalysisRDataFrame/NtupleAnalyzer/scripts/SignalSIMCorrections.exe"

MOD_IN = "/eos/user/f/flarover/DATA/AnalysisHSCP/modKBMTF/SlowHSCP_Sim/Skim_SimEmulator"
RE_IN  = "/eos/user/f/flarover/DATA/AnalysisHSCP/reKBMTF/SlowHSCP_Sim/Gluino_Skimming"
OUTDIR = "/eos/user/f/flarover/DATA/AnalysisHSCP/modKBMTF/MissalignmentKF/Gluino_Signal"

# (version passed to the .exe, input dir, output prefix)
VERSIONS = [
    #("an_2025", MOD_IN, "HSCP"),
    ("an_2024", RE_IN,  "reHSCP"),
]

XRD = "root://eosuser.cern.ch/"
WORKDIR = "condor_signal"
# ----------------------------------------------------------------------

if not os.path.exists(EXE):
    raise SystemExit(f"Cannot find {EXE}")

os.makedirs(WORKDIR, exist_ok=True)
os.makedirs(f"{WORKDIR}/logs", exist_ok=True)
os.makedirs(OUTDIR, exist_ok=True)

filelist = f"{WORKDIR}/filelist.txt"
njobs = 0

with open(filelist, "w") as fl:
    for mass in MASSES:
        for version, indir, prefix in VERSIONS:

            #infile  = f"{indir}/HSCP_tauPrime_{mass}.root"
            infile  = f"{indir}/GluinoSignal_{mass}.root"
            outfile = f"{OUTDIR}/{prefix}_{mass}.root"

            if not os.path.exists(infile):
                print(f"  missing input, skipped: {infile}")
                continue
            if RESUME and os.path.exists(outfile):
                continue

            fl.write(f"{XRD}{infile} {XRD}{outfile} HSCP{mass} {version}\n")
            njobs += 1

#
# Wrapper: run the .exe in the scratch dir, then copy the output to EOS
#
wrapper = f"{WORKDIR}/wrapper.sh"

with open(wrapper, "w") as wf:
    wf.write(f"""#!/bin/bash

set -x

INPUT_XRD="$1"
OUTPUT_XRD="$2"
NAME="$3"
VERSION="$4"

OUT_LOCAL="out_${{NAME}}_${{VERSION}}.root"

source /cvmfs/cms.cern.ch/cmsset_default.sh

cd {ANA_CMSSW} || exit 91
eval `scramv1 runtime -sh`
cd $_CONDOR_SCRATCH_DIR || exit 90

{EXE} "$INPUT_XRD" "$OUT_LOCAL" "$NAME" "$VERSION"
RC=$?

if [ $RC -ne 0 ] || [ ! -f "$OUT_LOCAL" ]; then
    echo "JOB FAILED (rc=$RC)"
    exit 101
fi

xrdcp -f "$OUT_LOCAL" "$OUTPUT_XRD"
RCCP=$?
rm -f "$OUT_LOCAL"

if [ $RCCP -ne 0 ]; then
    echo "STAGEOUT FAILED (rc=$RCCP)"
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

arguments  = "$(inFile) $(outFile) $(name) $(version)"

should_transfer_files = NO

#output = {WORKDIR}/logs/job_$(ClusterId)_$(ProcId).out
#error  = {WORKDIR}/logs/job_$(ClusterId)_$(ProcId).err
#log    = {WORKDIR}/logs/job_$(ClusterId).log

+JobFlavour      = "espresso"
+AccountingGroup = "group_u_CMST3.all"

queue inFile,outFile,name,version from {filelist}
""")

print(f"Submitting {njobs} jobs over {len(MASSES)} mass points")
os.system(f"condor_submit {submit}")