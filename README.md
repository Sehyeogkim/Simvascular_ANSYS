# Simvascular ANSYS - ERC 대동맥류 FSI 시뮬레이션

대동맥류(aneurysm) 유체-구조 연성(one way Fluid-Structure Interaction) 시뮬레이션 파이프라인입니다. 
SimVascular의 svFSI 솔버를 사용하여 혈류 해석 및 구조 해석을 수행합니다.

## 프로젝트 개요

- **유체 시뮬레이션**: lumen mesh에서 수축기(systolic) 및 평균(average) 압력 조건으로 혈류 해석
- **압력 매핑**: 유체 결과를 solid wall mesh (ilt_inner, wall_inner1/3)에 KDTree로 투영
- **고체 prestress 시뮬레이션**: ILT + wall mesh의 구조 해석 (prestress)
- **고체 systolic 시뮬레이션**: ILT + wall mesh의 구조 해석 (systolic w/ prestress results)

## 디렉토리 구조

```
Simvascular_ANSYS/
├── README.md
├── requirements.txt
├── .gitignore
├── run.py                           # 실행 진입점
├── src/                             # 소스 코드
│   ├── config.py                    # 설정 (경로, 시뮬레이션 파라미터)!!!! 이 파일을 수정하세요.
│   ├── main.py                      # 파이프라인 메인 로직
│   ├── fluid_steady_svFSI.py        # 유체 시뮬레이션 모듈
│   ├── solid_steady_svFSI.py        # 고체 시뮬레이션 모듈
│   └── extract_wall_vtp.py          # 유체→고체 압력 매핑
├── inputs/
│   └── templates/                   # svFSI 입력 템플릿
│       ├── fluid_steady.inp
│       └── solid_steady.inp
├── outputs/                         # 시뮬레이션 결과 (자동 생성)
│   ├── fluid_steady_avg/
│   ├── fluid_steady_systolic/
│   ├── solid_steady_prestress/
│   └── solid_steady_systolic/
└── mesh/                            # 입력 mesh 데이터
```

## 실행 순서
0. **Step 0**: config.py 파일을 수정하세요. - simulation settings.
1. **Step 1**: Steady fluid 시뮬레이션 (systolic & average) — 병렬 or 순차 실행
2. **Step 2**: 유체 시뮬레이션 결과에서 solid wall VTP 파일 추출 (Pressure 데이터)
3. **Step 3**: Solid steady prestress 시뮬레이션 (평균 압력 조건)
4. **Step 4**: Step 3 결과에서 prestress VTU 파일 추출
5. **Step 5**: Solid steady systolic 시뮬레이션 (prestress VTU 사용)

## 실행 방법

### 준비물

- Python 3.8+
- svFSI 솔버 빌드 결과물
- MPI 런타임 (mpirun)
- `mesh/` 디렉토리에 아래 구조의 mesh 파일

### 설치 및 실행

```bash
pip install -r requirements.txt
export SVFSI_BIN=/path/to/svFSI        # svFSI 실행 파일 경로
python run.py
```

## 설정 항목 (src/config.py)

| 항목 | 설명 | 기본값 |
|------|------|--------|
| `SVFSI_BIN` | svFSI 실행 파일 경로 (환경변수 `SVFSI_BIN`으로 오버라이드 가능) | `/opt/cvbml/repos/svFSI/build/svFSI-build/bin/svFSI` |
| `MESH_DIR` | mesh 파일 디렉토리 | `{프로젝트루트}/mesh` |
| `NPROC` | 시뮬레이션당 사용 코어 수 | 20 |
| `Parallel_process` | Fluid systolic/avg 병렬 실행 여부 | True |

## 필수 mesh 구조

mesh 디렉토리 구조 및 파일명은 아래와 **정확히** 일치해야 합니다:

```
mesh/
├── ilt-mesh-complete/
│   ├── mesh-surfaces/
│   │   ├── ilt_inner.vtp
│   │   └── ilt_outer.vtp
│   └── mesh-complete.mesh.vtu
├── lumen-mesh-complete/
│   ├── mesh-surfaces/
│   │   ├── lumen_outlet2.vtp
│   │   ├── lumen_wall1.vtp
│   │   ├── lumen_wall3.vtp
│   │   ├── lumen_wall2.vtp
│   │   ├── lumen_inlet.vtp
│   │   └── lumen_outlet.vtp
│   └── mesh-complete.mesh.vtu
└── wall-mesh-complete/
    ├── mesh-surfaces/
    │   ├── wall_outer_nonfixed.vtp
    │   ├── wall_outlet.vtp
    │   ├── wall_inner2.vtp
    │   ├── wall_inner1.vtp
    │   ├── wall_outer_fixed.vtp
    │   ├── wall_inlet.vtp
    │   ├── wall_outlet2.vtp
    │   └── wall_inner3.vtp
    └── mesh-complete.mesh.vtu
```

## 성공 기준

파이프라인이 정상적으로 완료되면 아래 파일들이 생성됩니다:

| 단계 | 생성 파일 | 위치 |
|------|-----------|------|
| Fluid (systolic) | `result_400.vtu`, `prestress1/2/3.vtp` | `outputs/fluid_steady_systolic/` |
| Fluid (average)  | `result_400.vtu`, `prestress1/2/3.vtp` | `outputs/fluid_steady_avg/` |
| Solid (prestress) | `result_1000.vtu`, `result_ILT.vtu`, `result_WALL.vtu` | `outputs/solid_steady_prestress/` |
| Solid (systolic)  | `result_1000.vtu` | `outputs/solid_steady_systolic/` |

## 외부 의존성

- **svFSI**: SimVascular 빌드 결과물
- **mpirun**: MPI 런타임 (MPI 기반 병렬 실행)
