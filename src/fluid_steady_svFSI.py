from pathlib import Path
import re
import shutil
import subprocess
'''
parameters:
- 1: # of time steps
- 2: time step size
- 3: save increment
- 4: mesh directory
- 5: inlet value
- 6: outlet1 value
- 7: outlet2 value
- 8: result dir
- 9: sim result dir (optional, default: result_dir/sim_results)
'''

def _build_placeholder_map(user_settings: dict) -> dict:
    placeholder_map = {}
    for key, value in user_settings.items():
        placeholder_map[str(key)] = str(value)

    # 자주 쓰는 입력 키를 .inp 템플릿 플레이스홀더 이름으로 매핑
    placeholder_map["inlet_value"] = str(user_settings["Q_in"])
    placeholder_map["outlet1_value"] = str(user_settings["R_out1"])
    placeholder_map["outlet2_value"] = str(user_settings["R_out2"])
    placeholder_map["result_dir"] = str(user_settings["result_dir"])
    sim_result_dir = user_settings.get("sim_result_dir")
    if sim_result_dir is None:
        save_results_subdir = str(user_settings.get("save_results_subdir", "sim_results"))
        sim_result_dir = Path(user_settings["result_dir"]) / save_results_subdir
    # support both placeholders for compatibility with old/new templates
    placeholder_map["sim_result_dir"] = str(sim_result_dir)
    placeholder_map["save_results_dir"] = str(sim_result_dir)

    return placeholder_map

def _replace_placeholders(template_text: str, placeholder_map: dict) -> str:
    unresolved = set()

    def replacer(match: re.Match) -> str:
        key = match.group(1).strip()
        if key in placeholder_map:
            return placeholder_map[key]
        unresolved.add(key)
        return match.group(0)

    # 중괄호 블록(예: { Value: 0.04 })은 제외하고, 단순 키 형태만 치환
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

    required_keys = (
        "num_time_steps",
        "time_step_size",
        "save_increment",
        "mesh_dir",
        "Q_in",
        "R_out1",
        "R_out2",
        "result_dir",
    )
    missing = [k for k in required_keys if k not in user_settings]
    if missing:
        raise KeyError(f"필수 키가 없습니다: {missing}")

    project_root = Path(__file__).resolve().parent.parent
    template_path = Path(
        user_settings.get("template_inp", project_root / "inputs" / "templates" / "fluid_steady.inp")
    )
    result_dir = Path(user_settings.get("result_dir", "./test"))
    output_inp_name = user_settings.get("output_inp_name", "fluid_steady.inp")
    output_inp_path = result_dir / output_inp_name

    result_dir.mkdir(parents=True, exist_ok=True)
    shutil.copy2(template_path, output_inp_path)

    template_text = output_inp_path.read_text(encoding="utf-8")
    placeholder_map = _build_placeholder_map(user_settings)
    rendered_text = _replace_placeholders(template_text, placeholder_map)
    output_inp_path.write_text(rendered_text, encoding="utf-8")

    return str(output_inp_path)

def run_steady_simulation(svFSI_repo_DIR: Path, result_dir: Path, num_cores: int):
    '''
    # 1. go to the result_dir from the user_settings.
    # 2. run the steady simulation.
    # command = mpirun -n {num_cores} {svFSI_repo_DIR} {result_dir}/fluid_steady.inp
    # 3. move to the current dir if finisihed.
    '''

    result_dir = Path(result_dir).resolve()
    inp_path = result_dir / "fluid_steady.inp"

    if num_cores < 1:
        raise ValueError("num_cores는 1 이상의 정수여야 합니다.")
    if not result_dir.exists():
        raise FileNotFoundError(f"result_dir가 존재하지 않습니다: {result_dir}")
    if not inp_path.exists():
        raise FileNotFoundError(f"입력 파일이 없습니다: {inp_path}")
    if not svFSI_repo_DIR.exists():
        raise FileNotFoundError(f"svFSI 실행 파일이 없습니다: {svFSI_repo_DIR}")

    command = ["mpirun", "-n", str(num_cores), str(svFSI_repo_DIR), "fluid_steady.inp"]
    subprocess.run(command, check=True, cwd=result_dir)

    return
