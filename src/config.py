import os
from pathlib import Path

'''
Before starting the simulation, set the SVFSI_BIN environment variable.
export SVFSI_BIN=/my/custom/path/svFSI
and then, run python run.py
'''

# ── project settings ─────────────────────────────────────────────────────
PROJECT_ROOT = Path(__file__).resolve().parent.parent
SVFSI_BIN = Path(os.environ.get("SVFSI_BIN", "/opt/cvbml/repos/svFSI/build/svFSI-build/bin/svFSI"))
MESH_DIR = PROJECT_ROOT / "mesh"
TEMPLATES_DIR = PROJECT_ROOT / "inputs" / "templates"
OUTPUTS_DIR = PROJECT_ROOT / "outputs"
NPROC = 20 # number of cores for each simulation.
Parallel_process = True # parallel or sequential process for the fluid parts.

# ── case settings ─────────────────────────────────────────────────────
steady_fluid_systolic_settings = {
    "num_time_steps": 200,
    "time_step_size": 0.001,
    "save_increment": 100,
    "mesh_dir": str(MESH_DIR),
    "template_inp": TEMPLATES_DIR / "fluid_steady.inp",
    "Q_in": -187.02,   # cc/s
    "R_out1": 1710.9,  # dyn/cm^5
    "R_out2": 1710.9,
    "result_dir": OUTPUTS_DIR / "fluid_steady_systolic",
}

steady_fluid_avg_settings = {
    "num_time_steps": 200,
    "time_step_size": 0.001,
    "save_increment": 100,
    "mesh_dir": str(MESH_DIR),
    "template_inp": TEMPLATES_DIR / "fluid_steady.inp",
    "Q_in": -36.46,    # cc/s
    "R_out1": 7270.0,  # dyn/cm^5
    "R_out2": 7270.0,
    "result_dir": OUTPUTS_DIR / "fluid_steady_avg",
}

steady_solid_prestress_settings = {
    "num_time_steps": 1000,
    "time_step_size": 0.001,
    "save_increment": 200,
    "mesh_dir": str(MESH_DIR),
    "template_inp": TEMPLATES_DIR / "solid_steady.inp",
    "prestress": "t",
    "continue_sim": "0",
    "ilt_prestress_vtu_path": None,
    "wall_prestress_vtu_path": None,
    "prestress1_vtp": steady_fluid_avg_settings["result_dir"] / "prestress1.vtp",
    "prestress2_vtp": steady_fluid_avg_settings["result_dir"] / "prestress2.vtp",
    "prestress3_vtp": steady_fluid_avg_settings["result_dir"] / "prestress3.vtp",
    "result_dir": OUTPUTS_DIR / "solid_steady_prestress",
}

steady_solid_systolic_settings = {
    "num_time_steps": 1000,
    "time_step_size": 0.001,
    "save_increment": 200,
    "mesh_dir": str(MESH_DIR),
    "template_inp": TEMPLATES_DIR / "solid_steady.inp",
    "prestress": "f",
    "continue_sim": "0",
    "ilt_prestress_vtu_path": steady_solid_prestress_settings["result_dir"] / "result_ILT.vtu",
    "wall_prestress_vtu_path": steady_solid_prestress_settings["result_dir"] / "result_WALL.vtu",
    "prestress1_vtp": steady_fluid_systolic_settings["result_dir"] / "prestress1.vtp",
    "prestress2_vtp": steady_fluid_systolic_settings["result_dir"] / "prestress2.vtp",
    "prestress3_vtp": steady_fluid_systolic_settings["result_dir"] / "prestress3.vtp",
    "result_dir": OUTPUTS_DIR / "solid_steady_systolic",
}
