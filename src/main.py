from concurrent.futures import ThreadPoolExecutor

from config import *
from fluid_steady_svFSI import revise_inp_file as fluid_revise_inp_file, run_steady_simulation as fluid_run_steady_simulation
from solid_steady_svFSI import revise_inp_file as solid_revise_inp_file, run_steady_simulation as solid_run_steady_simulation, split_solid_vtu as solid_split_vtu
from extract_wall_vtp import extract_wall_pressure_from_fluid_vtu

# ── sub-functions ───────────────────────────────────────────────────

#Fluid steady
def fluid_steady_systolic(nproc: int):
    fluid_revise_inp_file(steady_fluid_systolic_settings)
    fluid_run_steady_simulation(SVFSI_BIN, steady_fluid_systolic_settings["result_dir"], nproc)

def fluid_steady_average(nproc: int):
    fluid_revise_inp_file(steady_fluid_avg_settings)
    fluid_run_steady_simulation(SVFSI_BIN, steady_fluid_avg_settings["result_dir"], nproc)

#Solid steady
def solid_steady_prestress(nproc: int):
    solid_revise_inp_file(steady_solid_prestress_settings)
    solid_run_steady_simulation(SVFSI_BIN, steady_solid_prestress_settings["result_dir"], nproc)
    sim_results_subdir = steady_solid_prestress_settings.get("save_results_subdir", "sim_results")
    solid_split_vtu(steady_solid_prestress_settings["result_dir"] / sim_results_subdir / f"result_{steady_solid_prestress_settings['num_time_steps']}.vtu",
                    steady_solid_prestress_settings["result_dir"],
                    id_array="Mesh_ID",
                    domain_ids=[1, 2], labels=["ILT", "WALL"])

def solid_steady_systolic(nproc: int):
    solid_revise_inp_file(steady_solid_systolic_settings)
    solid_run_steady_simulation(SVFSI_BIN, steady_solid_systolic_settings["result_dir"], nproc)

# wall mapping
def map_fluid_pressure_to_solid_walls(settings):
    """Fluid VTU → 3 solid wall VTP (prestress1/2/3.vtp)"""
    sim_results_subdir = settings.get("save_results_subdir", "sim_results")
    fluid_vtu = (
        settings["result_dir"] / sim_results_subdir
        / f"result_{settings['num_time_steps']}.vtu"
    )
    wall_vtp_entries = [
        {
            "wall_vtp_path": MESH_DIR / "ilt-mesh-complete"  / "mesh-surfaces" / "ilt_inner.vtp",
            "output_path":   settings["result_dir"] / "prestress2.vtp",
        },
        {
            "wall_vtp_path": MESH_DIR / "wall-mesh-complete" / "mesh-surfaces" / "wall_inner1.vtp",
            "output_path":   settings["result_dir"] / "prestress1.vtp",
        },
        {
            "wall_vtp_path": MESH_DIR / "wall-mesh-complete" / "mesh-surfaces" / "wall_inner3.vtp",
            "output_path":   settings["result_dir"] / "prestress3.vtp",
        },
    ]
    extract_wall_pressure_from_fluid_vtu(
        fluid_vtu_path=fluid_vtu,
        wall_vtp_entries=wall_vtp_entries,
        point_array_name="Pressure",
        tol=1e-3,
    )




# ── main ────────────────────────────────────────────────────────────
def main():

<<<<<<< HEAD
    # # ── Step 1: Steady fluid (systolic & average) — PARALLEL ─────
    # if Parallel_process:
    #     with ThreadPoolExecutor(max_workers=2) as pool:
    #         fut_systolic = pool.submit(fluid_steady_systolic, NPROC)
    #         fut_average  = pool.submit(fluid_steady_average,  NPROC)
    #         fut_systolic.result()
    #         fut_average.result()
    # else:
    #     fluid_steady_systolic(NPROC)
    #     fluid_steady_average(NPROC)

    # # ── Step 2: Map fluid pressure → solid wall VTPs ─────────────
    # map_fluid_pressure_to_solid_walls(steady_fluid_avg_settings)
    # map_fluid_pressure_to_solid_walls(steady_fluid_systolic_settings)

    # # ── Step 3: Solid steady – prestress (average pressure) ──────
    # solid_steady_prestress(NPROC)
=======
    # ── Step 1: Steady fluid (systolic & average) — PARALLEL ─────
    if Parallel_process:
        with ThreadPoolExecutor(max_workers=2) as pool:
            fut_systolic = pool.submit(fluid_steady_systolic, NPROC)
            fut_average  = pool.submit(fluid_steady_average,  NPROC)
            fut_systolic.result()
            fut_average.result()
    else:
        fluid_steady_systolic(NPROC)
        fluid_steady_average(NPROC)

    # ── Step 2: Map fluid pressure → solid wall VTPs ─────────────
    map_fluid_pressure_to_solid_walls(steady_fluid_avg_settings)
    map_fluid_pressure_to_solid_walls(steady_fluid_systolic_settings)

    # ── Step 3: Solid steady – prestress (average pressure) ──────
    solid_steady_prestress(NPROC)
>>>>>>> 92d57f1a244ce6df521b37030590b79be52ff124

    # # ── Step 4: Solid steady – systolic ──────────────────────────
    solid_steady_systolic(NPROC)


if __name__ == "__main__":
    main()
