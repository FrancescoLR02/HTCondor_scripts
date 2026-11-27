import os


#! For HSCP Data - reKBMTF
#input_dir = '/eos/cms/store/group/cmst3/group/slowmuons/AnalysisHSCP2025_Francesco/CRAB_DATA/L1ScoutingSelection/crab_ScoutingSelection_2025_395343_509/260705_074858/0005'
#output_dir = '/eos/user/f/flarover/DATA/AnalysisHSCP/reKBMTF/BeforeDupRemove/395343_509_5'
# input_dir="/eos/user/f/flarover/DATA/SmallAnalysis/reKBMTF"
# output_dir="/eos/user/f/flarover/DATA/SmallAnalysis/reSkim"
# exe_script = '/eos/user/f/flarover/HSCP_2025/HSCPanalysis/CMSSW_15_0_10/src/L1ScoutingAnalysisRDataFrame/NtupleAnalyzer/scripts/FinalSelection_SlowData.py'


mass = 6000
# # #! For HSCP Simulation - reKBMTF
input_dir = f"/eos/user/f/flarover/DATA/AnalysisHSCP/reKBMTF/SlowHSCP_Sim/KalmanFilterOut/HSCP_tauPrime_{mass}/"
output_dir = f'/eos/user/f/flarover/DATA/AnalysisHSCP/reKBMTF/SlowHSCP_Sim/Skimming/HSCP_tauPrime_{mass}'
exe_script = '/eos/user/f/flarover/HSCP_2025/HSCPanalysis/CMSSW_15_0_10/src/L1ScoutingAnalysisRDataFrame/NtupleAnalyzer/scripts/FinalSelection_SlowNoFilter.py'


# mass = 1000
# #! For HSCP Simulation - modKBMTF
# input_dir = f"/eos/user/f/flarover/DATA/AnalysisHSCP/modKBMTF/SlowHSCP_Sim/IterativeChain/HSCP_tauPrime_{mass}/"
# #output_dir = f'/eos/user/f/flarover/DATA/AnalysisHSCP/modKBMTF/SlowHSCP_Sim/SkimIterativeChain_comp/HSCP_tauPrime_{mass}'
# output_dir = f'/eos/user/f/flarover/test/HSCP_tauPrime_{mass}'
# exe_script = '/eos/user/f/flarover/HSCP_2025/HSCPanalysis/CMSSW_15_0_10/src/L1ScoutingAnalysisRDataFrame/NtupleAnalyzer/scripts/ModFinalSelection_SlowNoFilter.py'

##! For HSCP Data - modKBMTF
#input_dir = "/eos/cms/store/group/cmst3/group/slowmuons/AnalysisHSCP2025_Francesco/CRAB_DATA/L1ScoutingSelection/crab_modKF_ScoutingSelection_2025_398632_903/260723_150948/0007"
#output_dir = '/eos/user/f/flarover/DATA/AnalysisHSCP/modKBMTF/Zmumu/DY_Skimming/0007'
# exe_script = '/eos/user/f/flarover/HSCP_2025/HSCPanalysis/CMSSW_15_0_10/src/L1ScoutingAnalysisRDataFrame/NtupleAnalyzer/scripts/ModFinalSelection_SlowData.py'

# #! For DY 
# input_dir = "/eos/user/f/flarover/DATA/AnalysisHSCP/modKBMTF/Zmumu/KalmanFilterOut"
# output_dir = '/eos/user/f/flarover/DATA/AnalysisHSCP/modKBMTF/Zmumu/DY_Skimming_SIM'
# exe_script = '/eos/user/f/flarover/HSCP_2025/HSCPanalysis/CMSSW_15_0_10/src/L1ScoutingAnalysisRDataFrame/NtupleAnalyzer/scripts/FinalSelection_ZmumuKBMTF.py'



xrootd_prefix = "root://eosuser.cern.ch/"

os.makedirs("logs", exist_ok=True)
os.makedirs(output_dir, exist_ok=True)

#
# Create filelist
#
with open("filelist.txt", "w") as fl:

    for input_file in sorted(os.listdir(input_dir)):

        if not input_file.endswith(".root"):
            continue

        input_path = (
            f"{xrootd_prefix}"
            f"{os.path.join(input_dir, input_file)}"
        )

        output_path = (
            f"{xrootd_prefix}"
            f"{os.path.join(output_dir, input_file)}"
        )

        fl.write(f"{input_path} {output_path}\n")

#
# Single wrapper script
#
wrapper_script = "wrapper.sh"

with open(wrapper_script, "w") as wf:
    wf.write(f"""#!/bin/bash

set -x

INPUTFILE="$1"
OUTPUTFILE="$2"

echo "Input  : $INPUTFILE"
echo "Output : $OUTPUTFILE"

source /cvmfs/cms.cern.ch/cmsset_default.sh

cd /eos/user/f/flarover/HSCP_2025/HSCPanalysis/CMSSW_15_0_10/src

eval `scramv1 runtime -sh`

cd $_CONDOR_SCRATCH_DIR

python3 {exe_script} "$INPUTFILE" "$OUTPUTFILE"

EXITCODE=$?

echo "Exit code = $EXITCODE"

exit $EXITCODE
""")

os.chmod(wrapper_script, 0o755)

#
# Single submit file
#
submit_file = "submit_all.sub"

with open(submit_file, "w") as sf:
    sf.write(f"""
universe   = vanilla
executable = {wrapper_script}

arguments = "$(inFile) $(outFile)"

# output = logs/job_$(ClusterId)_$(ProcId).out
# error  = logs/job_$(ClusterId)_$(ProcId).err
# log    = logs/job_$(ClusterId).log

+JobFlavour = "longlunch"
+AccountingGroup = "group_u_CMST3.all"

queue inFile,outFile from filelist.txt
""")

print("Submitting jobs...")

os.system(f"condor_submit {submit_file}")