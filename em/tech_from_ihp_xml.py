"""Turn an IHP / gds2palace stackup XML (the 'nosub' style: plain Zmin/Zmax) into the small tech JSON
that em_solve.py reads.  python tech_from_ihp_xml.py SG13G2_nosub.xml Metal1 sg13g2.json"""
import sys, json
import xml.etree.ElementTree as ET
src, ground, dst = sys.argv[1:4]
r = ET.parse(src).getroot()
mat = {m.get('Name'): m.attrib for m in r.iter('Material')}
off = float(next(r.iter('Substrate')).get('Offset'))
metals = {l.get('Name'): dict(zmin=float(l.get('Zmin')), zmax=float(l.get('Zmax')),
                              sigma=float(mat[l.get('Material')]['Conductivity']))
          for l in r.iter('Layer') if l.get('Type') == 'conductor'}
z, diel = -off, []
for d in reversed(list(r.iter('Dielectric'))):      # the file lists the stack from the top down
    t = float(d.get('Thickness')); m = mat[d.get('Material')]
    diel.append(dict(name=d.get('Name'), zmin=round(z, 6), zmax=round(z + t, 6), eps=float(m['Permittivity']),
                     tand=float(m.get('DielectricLossTangent', 0))))
    z += t
json.dump(dict(source=src.split('/')[-1], ground=ground, metals=metals, dielectrics=diel), open(dst, 'w'), indent=1)
