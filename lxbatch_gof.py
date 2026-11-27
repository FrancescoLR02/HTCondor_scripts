import os
import sys

# --- CONFIGURATION ---
MASS = 3000 

# Base paths
# If os.environ picks up the wrong environment, you can hardcode the string here to force it.
cmssw_base = os.environ.get("CMSSW_BASE", "/eos/user/f/flarover/HSCP_2025/COMBINE/CMSSW_15_0_10")
cp_datacard = os.path.join(cmssw_base, "src/CombineHarvester/imprKBMTF_Datacard_fail")
output_gof_dir = os.path.join(cmssw_base, "src/CombineHarvester/imprKBMTF_Datacard/GoF")

# Name of the root file holding your shapes
input_shape_file = "hscp_kbmtf.input.root"

# --- PRE-FLIGHT CHECKS ---
print(f"Checking for files in: {cp_datacard}\n")

if not os.path.exists(os.path.join(cp_datacard, input_shape_file)):
    print(f"ERROR: Cannot find {input_shape_file} in {cp_datacard}")
    print("Are you in the correct CMSSW environment (HSCPanalysis vs COMBINE)?")
    sys.exit(1)

# Ensure required local directories exist
os.makedirs("logs", exist_ok=True)
os.makedirs("wrappers", exist_ok=True)
os.makedirs(output_gof_dir, exist_ok=True)

# HTCondor submit template
submit_template = """\
universe              = vanilla
executable            = {wrapper}
output                = logs/{job_name}.out
error                 = logs/{job_name}.err
log                   = logs/{job_name}.log
+JobFlavour           = "longlunch"
+AccountingGroup      = "group_u_CMST3.all"

# Tell Condor to transfer files back automatically
should_transfer_files = YES
when_to_transfer_output = ON_EXIT
transfer_output_files = {json_name}
output_destination    = root://eosuser.cern.ch/{output_gof_dir}/

queue
"""

print("Preparation complete. Submitting HTCondor jobs...\n")

# Iterate through the 14 categories
for cat in range(1, 22):
    job_name = f"gof_cat_{cat}"
    card_name = f"hscp_kbmtf_{cat}_13p6TeV_{MASS}.txt"
    json_name = f"{cat}_gof.json"
    
    # Check if the specific text card exists before creating the wrapper
    if not os.path.exists(os.path.join(cp_datacard, card_name)):
        print(f"  WARNING: {card_name} not found. Skipping category {cat}.")
        continue

    # 1. Create the Wrapper Script
    wrapper_script = f"wrappers/wrapper_{job_name}.sh"
    with open(wrapper_script, "w") as wf:
        wf.write(f"""#!/bin/bash
echo "Setting up CMS environment..."
source /cvmfs/cms.cern.ch/cmsset_default.sh

# Go to CMSSW to set up runtime
cd {cmssw_base}/src
eval `scramv1 runtime -sh`

# Move to the isolated worker node scratch space
cd $_CONDOR_SCRATCH_DIR

echo "Copying datacard AND shapes locally..."
# Pull directly from outputDatacard folder!
cp {cp_datacard}/{card_name} .
cp {cp_datacard}/{input_shape_file} .

# Append autoMCStats if missing
sed -i '/autoMCStats/d' {card_name}
echo "* autoMCStats 0.0" >> {card_name}


combine -M GoodnessOfFit {card_name} --algo=saturated -m {MASS} 
combine -M GoodnessOfFit {card_name} --algo=saturated -t 1500 -s -1 -m {MASS}

combineTool.py -M CollectGoodnessOfFit \\
    --input higgsCombineTest.GoodnessOfFit.mH{MASS}.root higgsCombineTest.GoodnessOfFit.mH{MASS}.*.root \\
    -o {json_name}

echo "Done category {cat}! Condor will now ship {json_name} back."
""")
    
    # Make wrapper executable
    os.chmod(wrapper_script, 0o755)

    # 2. Create the Condor submission description file
    submit_file = f"submit_{job_name}.sub"
    with open(submit_file, "w") as f:
        f.write(submit_template.format(
            wrapper=wrapper_script,
            job_name=job_name,
            json_name=json_name,
            output_gof_dir=output_gof_dir
        ))

    # 3. Submit to Condor
    os.system(f"condor_submit {submit_file}")

print("\nAll available Goodness-of-Fit jobs updated and re-submitted successfully!")