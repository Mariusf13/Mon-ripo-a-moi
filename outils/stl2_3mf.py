"""Convertit un STL en 3MF (unité : mm), sommets fusionnés, compatible Bambu Studio / PrusaSlicer / Cura."""
import sys, zipfile, trimesh
src, dst, name = sys.argv[1], sys.argv[2], sys.argv[3]
m = trimesh.load(src, force='mesh')
m.merge_vertices()
assert m.is_watertight, 'maillage non étanche'
V, F = m.vertices, m.faces
verts = ''.join('<vertex x="%.4f" y="%.4f" z="%.4f"/>' % tuple(v) for v in V)
tris = ''.join('<triangle v1="%d" v2="%d" v3="%d"/>' % tuple(f) for f in F)
model = ('<?xml version="1.0" encoding="UTF-8"?>\n'
         '<model unit="millimeter" xml:lang="fr-FR" xmlns="http://schemas.microsoft.com/3dmanufacturing/core/2015/02">'
         '<metadata name="Title">%s</metadata><metadata name="Application">Atelier Planche</metadata>'
         '<resources><object id="1" name="%s" type="model"><mesh><vertices>%s</vertices><triangles>%s</triangles></mesh></object></resources>'
         '<build><item objectid="1"/></build></model>') % (name, name, verts, tris)
ct = ('<?xml version="1.0" encoding="UTF-8"?>\n<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">'
      '<Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>'
      '<Default Extension="model" ContentType="application/vnd.ms-package.3dmanufacturing-3dmodel+xml"/></Types>')
rels = ('<?xml version="1.0" encoding="UTF-8"?>\n<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
        '<Relationship Target="/3D/3dmodel.model" Id="rel0" Type="http://schemas.microsoft.com/3dmanufacturing/2013/01/3dmodel"/></Relationships>')
with zipfile.ZipFile(dst, 'w', zipfile.ZIP_DEFLATED) as z:
    z.writestr('[Content_Types].xml', ct)
    z.writestr('_rels/.rels', rels)
    z.writestr('3D/3dmodel.model', model)
print('ok', len(V), 'sommets', len(F), 'triangles', 'bornes', m.bounds.round(2).tolist())
