from pathlib import Path
import re
import shutil
import subprocess
import pyvista
'''
parameters:
- num_time_steps: # of time steps
- time_step_size: time step size
- save_increment: increment for saving VTK / restart files
- mesh_dir: mesh directory (ilt-mesh-complete, wall-mesh-complete)
- prestress: "t" or "f"
- prestress1_vtp: path to prestress1.vtp (wall_inner1 pressure)
- prestress2_vtp: path to prestress2.vtp (ilt_inner pressure)
- prestress3_vtp: path to prestress3.vtp (wall_inner3 pressure)
- continue_sim: "0" or "1" (continue previous simulation)
- result_dir: result directory
'''



def split_solid_vtu(total_vtu_file: str, save_dir: Path,
                    id_array: str = "Mesh_ID",
                    domain_ids: list[int] = None,
                    labels: list[str] = None):
    '''Split VTU file by domain ID using specified cell-data array.'''

    domain_ids = domain_ids or [1, 2]
    labels = labels or ["ILT", "WALL"]

    if len(domain_ids) != len(labels):
        raise ValueError("domain_ids and labels must have same length")

    mesh = pyvista.read(total_vtu_file)

    if id_array not in mesh.cell_data:
        raise KeyError(f'Cell-data array "{id_array}" not found')

    for domain_id, label in zip(domain_ids, labels):
        mask = mesh.cell_data[id_array] == domain_id
        extracted = mesh.extract_cells(mask)
        output_path = save_dir / f"result_{label}.vtu"

        extracted.save(str(output_path))
        print(f"Saved {output_path}")

def _build_placeholder_map(user_settings: dict) -> dict:
    placeholder_map = {}
    for key, value in user_settings.items():
        if value is None:
            placeholder_map[str(key)] = ""
        else:
            placeholder_map[str(key)] = str(value)

    sim_result_dir = user_settings.get("sim_result_dir")
    if sim_result_dir is None:
        save_results_subdir = str(user_settings.get("save_results_subdir", "sim_results"))
        sim_result_dir = Path(user_settings["result_dir"]) / save_results_subdir

    # support both legacy and current template placeholders
    placeholder_map["sim_result_dir"] = str(sim_result_dir)
    placeholder_map["save_results_dir"] = str(sim_result_dir)

    return placeholder_map

def _comment_optional_prestress_lines(rendered_text: str, user_settings: dict) -> str:
    ilt_is_none = user_settings.get("ilt_prestress_vtu_path") is None
    wall_is_none = user_settings.get("wall_prestress_vtu_path") is None

    lines = rendered_text.splitlines()
    updated_lines = []
    mesh_scope = None
    mesh_scope_depth = 0

    for line in lines:
        stripped = line.strip()

        if mesh_scope is None:
            if stripped.startswith("Add mesh: ilt"):
                mesh_scope = "ilt"
                mesh_scope_depth = line.count("{") - line.count("}")
            elif stripped.startswith("Add mesh: wall"):
                mesh_scope = "wall"
                mesh_scope_depth = line.count("{") - line.count("}")
        else:
            should_comment = (
                (mesh_scope == "ilt" and ilt_is_none)
                or (mesh_scope == "wall" and wall_is_none)
            )
            is_prestress_line = (
                stripped.startswith("Prestress file path:")
                or stripped.startswith("Initial displacements file path:")
            )
            if should_comment and is_prestress_line and not stripped.startswith("#"):
                indent = line[: len(line) - len(line.lstrip())]
                line = f"{indent}# {stripped}"

            mesh_scope_depth += line.count("{") - line.count("}")
            if mesh_scope_depth <= 0:
                mesh_scope = None
                mesh_scope_depth = 0

        updated_lines.append(line)

    return "\n".join(updated_lines) + "\n"

def _replace_placeholders(template_text: str, placeholder_map: dict) -> str:
    unresolved = set()

    def replacer(match: re.Match) -> str:
        key = match.group(1).strip()
        if key in placeholder_map:
            return placeholder_map[key]
        unresolved.add(key)
        return match.group(0)

    rendered = re.sub(r"\{([A-Za-z0-9_ ][A-Za-z0-9_ \-]*)\}", replacer, template_text)

    if unresolved:
        unresolved_list = ", ".join(sorted(unresolved))
        raise ValueError(
            f"치환되지 않은 플레이스홀더가 있습니다: {unresolved_list}. "
            "user_settings에 해당 키를 추가해 주세요."
        )

    return rendered

def revise_inp_file(user_settings: dict):
    """
    1) result_dir 생성
    2) 템플릿 .inp 파일 복사
    3) 플레이스홀더를 user_settings 값으로 치환
    """

    settings = dict(user_settings)
    settings.setdefault("ilt_prestress_vtu_path", None)
    settings.setdefault("wall_prestress_vtu_path", None)

    if "sim_result_dir" not in settings and "result_dir" in settings:
        save_results_subdir = str(settings.get("save_results_subdir", "sim_results"))
        settings["sim_result_dir"] = Path(settings["result_dir"]) / save_results_subdir

    required_keys = (
        "num_time_steps",
        "time_step_size",
        "save_increment",
        "mesh_dir",
        "prestress",
        "prestress1_vtp",
        "prestress2_vtp",
        "prestress3_vtp",
        "continue_sim",
        "result_dir",
    )
    missing = [k for k in required_keys if k not in settings]
    if missing:
        raise KeyError(f"필수 키가 없습니다: {missing}")

    project_root = Path(__file__).resolve().parent.parent
    template_path = Path(
        settings.get("template_inp", project_root / "inputs" / "templates" / "solid_steady.inp")
    )
    result_dir = Path(settings["result_dir"])
    output_inp_name = settings.get("output_inp_name", "solid_steady.inp")
    output_inp_path = result_dir / output_inp_name

    result_dir.mkdir(parents=True, exist_ok=True)
    shutil.copy2(template_path, output_inp_path)

    template_text = output_inp_path.read_text(encoding="utf-8")
    placeholder_map = _build_placeholder_map(settings)
    rendered_text = _replace_placeholders(template_text, placeholder_map)
    rendered_text = _comment_optional_prestress_lines(rendered_text, settings)
    output_inp_path.write_text(rendered_text, encoding="utf-8")

    return str(output_inp_path)

def run_steady_simulation(svFSI_bin: Path, result_dir: Path, num_cores: int):
    '''
    1. result_dir로 이동
    2. solid steady simulation 실행
    command = mpirun -n {num_cores} {svFSI_bin} solid_steady.inp
    '''

    result_dir = Path(result_dir).resolve()
    inp_path = result_dir / "solid_steady.inp"

    if num_cores < 1:
        raise ValueError("num_cores는 1 이상의 정수여야 합니다.")
    if not result_dir.exists():
        raise FileNotFoundError(f"result_dir가 존재하지 않습니다: {result_dir}")
    if not inp_path.exists():
        raise FileNotFoundError(f"입력 파일이 없습니다: {inp_path}")
    if not svFSI_bin.exists():
        raise FileNotFoundError(f"svFSI 실행 파일이 없습니다: {svFSI_bin}")

    command = ["mpirun", "-n", str(num_cores), str(svFSI_bin), "solid_steady.inp"]
    subprocess.run(command, check=True, cwd=result_dir)

    return
