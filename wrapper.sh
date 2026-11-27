#!/bin/bash

set -x

INPUTFILE="$1"
OUTPUTFILE="$2"

echo "Setting up CMS environment from EOS..."
source /cvmfs/cms.cern.ch/cmsset_default.sh

cd /eos/user/f/flarover/HSCP_2025/HSCPanalysis/CMSSW_15_0_10/src
eval `scramv1 runtime -sh`
cd $_CONDOR_SCRATCH_DIR

echo "Running analysis..."
/eos/user/f/flarover/HSCP_2025/HSCPanalysis/CMSSW_15_0_10/src/L1ScoutingAnalysisRDataFrame/NtupleAnalyzer/scripts/ModSlowAnalysis_classification.exe "$INPUTFILE" temp.root data_obs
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
