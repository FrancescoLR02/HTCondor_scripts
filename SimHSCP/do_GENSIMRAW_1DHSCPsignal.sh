#!/bin/bash

masses=("1000" "1500" "2000" "2500" "3000" "3500" "4000" "4500" "5000" "5500" "6000")

for mass in "${masses[@]}"; do
   
   mkdir -p /eos/cms/store/group/cmst3/group/slowmuons/AnalysisHSCP2025_Francesco/HSCPtauPrime_${mass}/GENSIMRAW
   python3 lxbatch_GENSIMRAW.py --input_d=/eos/cms/store/group/cmst3/group/slowmuons/AnalysisHSCP2025_Francesco/HSCPtauPrime_${mass}/GENSIM --output_d=/eos/cms/store/group/cmst3/group/slowmuons/AnalysisHSCP2025_Francesco/HSCPtauPrime_${mass}/GENSIMRAW --process=HSCPtauPrime_${mass}
   condor_submit submission_GENSIMRAW_HSCPtauPrime_${mass}.sub

done


