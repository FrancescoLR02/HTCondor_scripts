#!/bin/bash

masses=("1000" "1500" "2000" "2500" "3000" "3500" "4000" "4500" "5000" "5500" "6000")
#masses=("6250")

for mass in "${masses[@]}"; do
   mkdir -p /eos/cms/store/group/cmst3/group/slowmuons/AnalysisHSCP2025_Francesco/GluinoBall_${mass}/RECOUSER
   mkdir -p submit_RECOUSER_GluinoBall_${mass}
   python3 lxbatch_RECOUSER.py --input_d=/eos/cms/store/group/cmst3/group/slowmuons/AnalysisHSCP2025_Francesco/GluinoBall_${mass}/GENSIMRAW --output_d=/eos/cms/store/group/cmst3/group/slowmuons/AnalysisHSCP2025_Francesco/GluinoBall_${mass}/RECOUSER --process=GluinoBall_${mass}
   sh mysubmitRECOUSER_GluinoBall_${mass}.sh
done
