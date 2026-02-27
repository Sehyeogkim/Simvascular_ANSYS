'''
1. Extract the wall vtp file from the lumen vtu file.
   - pressure and traction data

2. Now map the fluid vtp to the solid wall vtp file, since they have a different nodID.

'''
# Header
import numpy as np
import vtk
from pathlib import Path

#----------------------------------------------------------------------
def getWallNodes(FileName):
    modelReader = vtk.vtkXMLPolyDataReader()
    modelReader.SetFileName(FileName)
    modelReader.Update()

    model = vtk.vtkPolyData()
    model = modelReader.GetOutput()

    model_npts = model.GetNumberOfPoints()
    model_ID = model.GetPointData().GetArray('GlobalNodeID')
    id_list = np.zeros((model_npts,1), dtype='int32')
    for i in range(0, model_npts):
        id_list[i] = int(model_ID.GetTuple1(i))
    return id_list
#----------------------------------------------------------------------

#----------------------------------------------------------------------
def loadVTU(fileName):

    print ("   Loading vtu file   <--- {:s}".format(fileName))
    vtuReader = vtk.vtkXMLUnstructuredGridReader()
    vtuReader.SetFileName(fileName)
    vtuReader.Update()

    vtuMesh = vtk.vtkUnstructuredGrid()
    vtuMesh = vtuReader.GetOutput()

    return vtuMesh
#----------------------------------------------------------------------

#----------------------------------------------------------------------
def getSurfaceData(msh, srf_ids, keyWord):
    msh_npts = msh.GetNumberOfPoints()
    msh_data = vtk.vtkDoubleArray()
    msh_data = msh.GetPointData().GetArray(keyWord)
    num_comp = msh_data.GetNumberOfComponents()

    srf_nno = np.size(srf_ids)
    if num_comp == 1:
        srf_data = np.zeros((srf_nno,))
    else:
        srf_data = np.zeros((srf_nno,num_comp))
    for ipt in range(0, srf_nno):
        h = msh_data.GetTuple(srf_ids[ipt]-1)
        if num_comp == 1:
            srf_data[ipt] = h[0]
        else:
            for j in range(0, num_comp):
                srf_data[ipt,j] = h[j]

    return srf_data
#----------------------------------------------------------------------

#----------------------------------------------------------------------
def writeSrfTraction(h, fout, fwall):
    modelReader = vtk.vtkXMLPolyDataReader()
    modelReader.SetFileName(fwall)
    modelReader.Update()

    model = vtk.vtkPolyData()
    model = modelReader.GetOutput()
    model_npts = modelReader.GetNumberOfPoints()

    vtkH = vtk.vtkDoubleArray()
    vtkH.SetNumberOfComponents(3)
    vtkH.Allocate(model_npts)
    vtkH.SetNumberOfTuples(model_npts)
    vtkH.SetName("Traction")
    for i in range(0, model_npts):
        vtkH.SetTuple3(i, h[i,0], h[i,1], h[i,2])

    model.GetPointData().AddArray(vtkH)
    modelWrite = vtk.vtkXMLPolyDataWriter()
    modelWrite.SetInputData(model)
    modelWrite.SetFileName(fout)
    modelWrite.Write()

    return
#----------------------------------------------------------------------

#----------------------------------------------------------------------
def writeSrfPressure(p, fout, fwall):
    modelReader = vtk.vtkXMLPolyDataReader()
    modelReader.SetFileName(fwall)
    modelReader.Update()

    model = vtk.vtkPolyData()
    model = modelReader.GetOutput()
    model_npts = modelReader.GetNumberOfPoints()

    vtkP = vtk.vtkDoubleArray()
    vtkP.SetNumberOfComponents(1)
    vtkP.Allocate(model_npts)
    vtkP.SetNumberOfTuples(model_npts)
    vtkP.SetName("Pressure")
    for i in range(0, model_npts):
        vtkP.SetTuple1(i, p[i])

    model.GetPointData().AddArray(vtkP)
    modelWrite = vtk.vtkXMLPolyDataWriter()
    modelWrite.SetInputData(model)
    modelWrite.SetFileName(fout)
    modelWrite.Write()

    return
#----------------------------------------------------------------------

#----------------------------------------------------------------------
import pyvista as pv
from scipy.spatial import cKDTree

#----------------------------------------------------------------------
def copy_point_data(solid_wall_path, fluid_wall_path, point_array_name, out_path="solid_mapped_data.vtp",
                    tol=1e-6):

    solid_wall_path = Path(solid_wall_path)
    fluid_wall_path = Path(fluid_wall_path)
    solid = pv.read(solid_wall_path)
    fluid = pv.read(fluid_wall_path)
    
    # Check if point_array_name exists in fluid data
    if point_array_name not in fluid.point_data:
        raise ValueError(f"Point array '{point_array_name}' not found in fluid mesh. Please check the point array name.")
    
    point_vals = fluid.point_data[point_array_name]
    point_vals = np.asarray(point_vals)

    # Basic checks
    if fluid.n_points == 0 or solid.n_points == 0:
        raise ValueError("One of the meshes has zero points.")
    if point_vals.shape[0] != fluid.n_points:
        raise ValueError(
            f"Point data length ({point_vals.shape[0]}) != fluid points ({fluid.n_points})."
        )

    # KDTree NN mapping: solid points → nearest fluid point
    tree = cKDTree(np.asarray(fluid.points))
    dist, idx = tree.query(np.asarray(solid.points), k=1)

    # Check 1: Verify all nodes are mapped one by one in terms of coordinate
    # Check if distances are within tolerance (one-to-one mapping)
    if np.any(dist > tol):
        n_bad = int((dist > tol).sum())
        dmax = float(dist.max())
        raise ValueError(
            f"{n_bad} / {solid.n_points} solid points have nearest fluid point farther "
            f"than tol={tol}. Max dist={dmax:.3e}. Consider increasing tol or verifying surfaces."
        )
    
    # Check for one-to-one mapping: verify coordinate-based mapping quality
    # Count how many solid points map to each fluid point
    unique_fluid_indices, counts = np.unique(idx, return_counts=True)
    duplicate_mappings = np.sum(counts > 1)
    
    if duplicate_mappings > 0:
        max_duplicates = int(counts.max())
        print(f"Info: {duplicate_mappings} fluid points are mapped by multiple solid points (max {max_duplicates} solid points per fluid point).")
        print(f"      This is acceptable if meshes have different resolutions.")
    
    # Verify that all solid points are mapped
    if len(idx) != solid.n_points:
        raise ValueError(f"Mapping failed: {len(idx)} mappings for {solid.n_points} solid points.")
    
    # Check if mapping covers all solid points (should always be true with k=1)
    print(f"Mapping verification: {solid.n_points} solid points → {len(unique_fluid_indices)} unique fluid points")
    
    # Check 2: Map the point_array_name data from fluid.vtp to solid.vtp
    # Handle both scalar (pressure) and vector (traction) data
    if point_vals.ndim == 1:
        # Scalar data (pressure)
        mapped_data = point_vals[idx]
        data_type = "scalar"
    elif point_vals.ndim == 2 and point_vals.shape[1] == 3:
        # Vector data (traction) - shape: (n_points, 3)
        mapped_data = point_vals[idx]
        data_type = "vector"
    else:
        raise ValueError(f"Unsupported data shape: {point_vals.shape}. Expected 1D (scalar) or 2D with 3 columns (vector).")

    # Attach to solid (PointData) using the original array name
    solid.point_data[point_array_name] = np.asarray(mapped_data, dtype=float)

    # Check 3: Save the solid.vtp as output_path
    solid.save(out_path)
    print(f"[OK] Wrote: {out_path}")
    print(f"  - Source array from fluid: {point_array_name} ({data_type} data)")
    if data_type == "scalar":
        print(f"  - Mapped {point_array_name} stats: min={mapped_data.min():.6g}, "
              f"max={mapped_data.max():.6g}, mean={mapped_data.mean():.6g}")
    else:
        magnitude = np.linalg.norm(mapped_data, axis=1)
        print(f"  - Mapped {point_array_name} stats (magnitude): min={magnitude.min():.6g}, "
              f"max={magnitude.max():.6g}, mean={magnitude.mean():.6g}")

    return str(out_path)




def extract_wall_pressure_from_fluid_vtu(
    fluid_vtu_path,
    wall_vtp_entries,
    point_array_name="Pressure",
    tol=1e-3,
):
    """
    Read a fluid VTU once, then KDTree-map *point_array_name* onto each
    solid wall VTP listed in *wall_vtp_entries*.

    Parameters
    ----------
    fluid_vtu_path : str | Path
        Fluid result VTU (volume mesh with Pressure etc.).
    wall_vtp_entries : list[dict]
        Each dict: {"wall_vtp_path": ..., "output_path": ...}
    point_array_name : str
        Point-data array to transfer (default "Pressure").
    tol : float
        Max allowed nearest-neighbour distance.

    Returns
    -------
    list[str]  – paths of the written output VTP files.
    """
    fluid_vtu_path = Path(fluid_vtu_path)
    if not fluid_vtu_path.exists():
        raise FileNotFoundError(f"Fluid VTU not found: {fluid_vtu_path}")

    print(f"\n[extract] Reading fluid VTU: {fluid_vtu_path}")
    fluid = pv.read(str(fluid_vtu_path))

    if point_array_name not in fluid.point_data:
        raise ValueError(
            f"'{point_array_name}' not in fluid VTU. "
            f"Available: {list(fluid.point_data.keys())}"
        )

    fluid_points = np.asarray(fluid.points)
    fluid_data   = np.asarray(fluid.point_data[point_array_name])
    tree = cKDTree(fluid_points)

    print(f"  Fluid VTU: {fluid.n_points} pts, "
          f"array '{point_array_name}' shape={fluid_data.shape}")

    results = []
    for entry in wall_vtp_entries:
        w_path = Path(entry["wall_vtp_path"])
        o_path = Path(entry["output_path"])

        if not w_path.exists():
            raise FileNotFoundError(f"Wall VTP not found: {w_path}")

        solid = pv.read(str(w_path))
        dist, idx = tree.query(np.asarray(solid.points), k=1)

        if np.any(dist > tol):
            n_bad = int((dist > tol).sum())
            raise ValueError(
                f"{n_bad}/{solid.n_points} points in {w_path.name} exceed "
                f"tol={tol} (max dist={float(dist.max()):.3e}). "
                "Increase tol or verify meshes."
            )

        mapped = fluid_data[idx]
        solid.point_data[point_array_name] = np.asarray(mapped, dtype=float)

        o_path.parent.mkdir(parents=True, exist_ok=True)
        solid.save(str(o_path))

        if mapped.ndim == 1:
            stats = (f"min={mapped.min():.6g}, max={mapped.max():.6g}, "
                     f"mean={mapped.mean():.6g}")
        else:
            mag = np.linalg.norm(mapped, axis=1)
            stats = (f"|mag| min={mag.min():.6g}, max={mag.max():.6g}, "
                     f"mean={mag.mean():.6g}")

        print(f"  {w_path.name} -> {o_path.name}  ({solid.n_points} pts, {stats})")
        results.append(str(o_path))

    print(f"[extract] Done – wrote {len(results)} file(s).\n")
    return results