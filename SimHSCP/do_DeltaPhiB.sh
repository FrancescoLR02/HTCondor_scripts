#!/bin/bash

masses=("2500" "3000" "3500" "4000" "4500" "5000" "5500" "6000")

for mass in "${masses[@]}"; do 
   #mkdir -p /eos/cms/store/group/cmst3/group/slowmuons/AnalysisHSCP2025_Francesco/HSCPtauPrime_${mass}
   mkdir -p /eos/user/f/flarover/DATA/AnalysisHSCP/modKBMTF/DeltaPhiB/HSCPtauPrime_${mass}_RECOUSER_DT/
   mkdir -p submit_DeltaPhiB_HSCP_mtauprime${mass}
   python3 lxbatch_doDeltaPhiB.py --input_d=/eos/cms/store/group/cmst3/group/slowmuons/AnalysisHSCP2025_Francesco/HSCPtauPrime_${mass}/RECOUSER_DT_SimHit --output_d=/eos/user/f/flarover/DATA/AnalysisHSCP/modKBMTF/DeltaPhiB/HSCPtauPrime_${mass}_RECOUSER_DT/ --process=HSCPtauPrime_${mass}
   sh mysubmitdoDeltaPhiBHSCPtauPrime_${mass}.sh
done
