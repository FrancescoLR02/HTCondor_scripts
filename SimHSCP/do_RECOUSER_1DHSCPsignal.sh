#!/bin/bash

#masses=("5000" "5500" "6000")
masses=("2500" "3000" "3500" "4000" "4500" "5000" "5500" "6000")


for mass in "${masses[@]}"; do
   mkdir -p /eos/cms/store/group/cmst3/group/slowmuons/AnalysisHSCP2025_Francesco/HSCPtauPrime_${mass}/RECOUSER_DT_SimHit
   mkdir -p submit_RECOUSER_HSCPtauPrime_${mass}
   python3 lxbatch_RECOUSER.py --input_d=/eos/cms/store/group/cmst3/group/slowmuons/AnalysisHSCP2025_Francesco/HSCPtauPrime_${mass}/GENSIMRAW --output_d=/eos/cms/store/group/cmst3/group/slowmuons/AnalysisHSCP2025_Francesco/HSCPtauPrime_${mass}/RECOUSER_DT_SimHit --process=HSCPtauPrime_${mass}
   sh mysubmitRECOUSER_HSCPtauPrime_${mass}.sh
done
