#!/bin/bash
set -e   # stop on first error

DIR=/eos/cms/store/group/cmst3/group/slowmuons/AnalysisHSCP2025_Francesco/RECOUSER/HSCPtauPrime_1000
IN=file:$DIR/RECOUSER_0.root #,file:$DIR/RECOUSER_1.root,file:$DIR/RECOUSER_2.root,file:$DIR/RECOUSER_3.root,file:$DIR/RECOUSER_4.root,file:$DIR/RECOUSER_5.root

source /cvmfs/cms.cern.ch/cmsset_default.sh

# --- modKBMTF emulation ---
# (
# cd /eos/user/f/flarover/HSCP_2025/modKBMTF/CMSSW_15_0_10/src/L1TriggerScouting/Utilities/python
# eval `scramv1 runtime -sh`
# cmsRun kbmtFlatTableProducerSimulation_cfg.py inputFiles=$IN outputFile=/eos/user/f/flarover/KO_test.root
# )

# --- reKBMTF emulation ---
(
cd /eos/user/f/flarover/HSCP_2025/modKBMTF/CMSSW_15_0_10/src/L1TriggerScouting/Utilities/python
eval `scramv1 runtime -sh`
cmsRun kbmtFlatTableProducerSimulation_cfg.py inputFiles=$IN outputFile=/eos/user/f/flarover/KO_test.root
)

# # --- skims: same script on both ---
cd /eos/user/f/flarover/HSCP_2025/HSCPanalysis/CMSSW_15_0_10/src/L1ScoutingAnalysisRDataFrame/NtupleAnalyzer/scripts
eval `scramv1 runtime -sh`

#python3 ModFinalSelection_SlowNoFilter.py /eos/user/f/flarover/KO_test.root    /eos/user/f/flarover/skimTest.root
python3 ModFinalSelection_SlowNoFilter.py /eos/user/f/flarover/KO_test.root /eos/user/f/flarover/skimTest.root