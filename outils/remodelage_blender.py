"""Remodelage propre de la maquette v5 dans Blender, pour l'impression 3D.

Utilisation (Blender 4.2+ ou 5.x) :
    blender -b -P outils/remodelage_blender.py -- modeles/planche_perso_mains_au_sol_v5_BASE.stl modeles/planche_v5_remodele.stl

Étapes :
  1. import du STL (unités : mm)
  2. remaillage voxel  -> un seul volume fermé, sans auto-intersections
  3. lissage correctif -> supprime l'aspect facetté low poly
  4. QuadriFlow        -> topologie propre en quads
  5. subdivision + shrinkwrap sur la surface lissée -> garde les détails (doigts, visage)
  6. vérification manifold et export STL + .blend
"""
import sys, bpy, bmesh

argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
SRC = argv[0] if len(argv) > 0 else "modeles/planche_perso_mains_au_sol_v5_BASE.stl"
DST = argv[1] if len(argv) > 1 else "modeles/planche_v5_remodele.stl"
VOXEL = 0.35        # mm : assez fin pour les doigts
QUADS = 12000       # nombre de faces visé par QuadriFlow

bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene
sc.unit_settings.system = 'METRIC'
sc.unit_settings.scale_length = 0.001
sc.unit_settings.length_unit = 'MILLIMETERS'

bpy.ops.wm.stl_import(filepath=SRC)
ref = bpy.context.selected_objects[0]
ref.name = "reference_v5"

def activer(o):
    bpy.ops.object.select_all(action='DESELECT')
    o.select_set(True)
    bpy.context.view_layer.objects.active = o

# --- 2. volume fermé ---------------------------------------------------------
activer(ref)
bpy.ops.object.duplicate()
vol = bpy.context.active_object
vol.name = "volume_lisse"
bpy.ops.object.mode_set(mode='EDIT')
bpy.ops.mesh.select_all(action='SELECT')
bpy.ops.mesh.remove_doubles(threshold=0.01)
bpy.ops.object.mode_set(mode='OBJECT')
vol.data.remesh_voxel_size = VOXEL
vol.data.use_remesh_fix_poles = True
vol.data.use_remesh_preserve_volume = True
bpy.ops.object.voxel_remesh()

# --- 3. lissage --------------------------------------------------------------
m = vol.modifiers.new("lissage", 'CORRECTIVE_SMOOTH')
m.factor, m.iterations, m.smooth_type = 0.5, 12, 'LENGTH_WEIGHTED'
m.use_only_smooth = True
bpy.ops.object.modifier_apply(modifier=m.name)

# --- 4. topologie quad -------------------------------------------------------
activer(vol)
bpy.ops.object.duplicate()
quad = bpy.context.active_object
quad.name = "planche_v5_remodele"
bpy.ops.object.quadriflow_remesh(target_faces=QUADS, use_preserve_sharp=False,
                                 use_preserve_boundary=False, use_mesh_symmetry=False,
                                 smooth_normals=True)

# --- 5. détails --------------------------------------------------------------
s = quad.modifiers.new("subdiv", 'SUBSURF'); s.levels = s.render_levels = 1
w = quad.modifiers.new("projection", 'SHRINKWRAP')
w.target, w.wrap_method, w.wrap_mode = vol, 'NEAREST_SURFACEPOINT', 'ON_SURFACE'
for mod in list(quad.modifiers):
    bpy.ops.object.modifier_apply(modifier=mod.name)
bpy.ops.object.shade_smooth()

# --- 6. contrôle et export ---------------------------------------------------
bm = bmesh.new(); bm.from_mesh(quad.data)
bords = sum(1 for e in bm.edges if not e.is_manifold)
print(f"[remodelage] faces={len(bm.faces)}  arêtes non-manifold={bords}  "
      f"volume={bm.calc_volume():.0f} mm3  dimensions={tuple(round(d,1) for d in quad.dimensions)} mm")
bm.free()

ref.hide_set(True); vol.hide_set(True)
activer(quad)
bpy.ops.wm.stl_export(filepath=DST, export_selected_objects=True, ascii_format=False)
bpy.ops.wm.save_as_mainfile(filepath=DST.rsplit(".", 1)[0] + ".blend")
print("[remodelage] écrit :", DST)
